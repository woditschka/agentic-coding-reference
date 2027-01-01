"""Draw what the evals and the development used per month and model, and the sum so far."""

import itertools
from collections.abc import Mapping, Sequence
from typing import NamedTuple

from records.development_costs import FAMILIES, family_of
from records.run_records import TOOL_TITLES

from pages.page_text import scrub
from pages.trial_figure import (
    AMOUNT,
    GRID,
    INK,
    LEAST_WIDTH,
    MODEL_COLORS,
    SMALL,
    SURFACE,
    figure_head,
    figure_line,
    figure_page,
    figure_text,
    round_ticks,
)

ROWS_LEFT = 20.0
PLOT_LEFT, PLOT_END = 62.0, 640.0
LEGEND_LEFT = 668.0
MONTHS_FLOOR, SUM_FLOOR, PANEL_HEIGHT = 300.0, 520.0, 190.0
SUM_HEIGHT = 130.0
WIDEST_BAR = 64.0
LEAST_WITH_GAP = 4.0
MOST_STEPS = 6
# The lightest shade of a tool's color, as its share of white.
LIGHTEST = 0.72
# The grading stands apart from every tool: one model does it for all.
GRADING_COLOR = "#a9a9a9"
# Opus keeps the color Claude Code has among the evals; no family takes another tool's.
FAMILY_COLORS = dict(
    zip(FAMILIES, ("#6a4ce2", MODEL_COLORS[0], "#f2a600", "#ee7fac"), strict=True)
)

Model = tuple[str, str]


class MonthCosts(NamedTuple):
    """One month's list price: the work per tool and root model, and the grading."""

    month: str
    costs: Mapping[Model, float]
    grading: float

    @property
    def total(self) -> float:
        """Return the work and its grading together."""
        return sum(self.costs.values()) + self.grading


class Layer(NamedTuple):
    """One stacked part of every bar: its color, its name and a note on it."""

    color: str
    name: str
    note: str


class Bar(NamedTuple):
    """One month's bar: an amount per layer, from the bottom up."""

    month: str
    amounts: Sequence[float]


def _tint(color: str, white: float) -> str:
    """Mix a color with a share of white."""
    parts = (int(color[i : i + 2], 16) for i in (1, 3, 5))
    return "#" + "".join(f"{round(p + (255 - p) * white):02x}" for p in parts)


def _shades(color: str, count: int) -> list[str]:
    """Return a shade per model of one color, oldest first, the newest the full one."""
    steps = max(1, count - 1)
    return [_tint(color, LIGHTEST * older / steps) for older in reversed(range(count))]


def _legend(layers: Sequence[Layer]) -> list[str]:
    """Name every layer beside the bars, in the order they are stacked from the top."""
    body, y = [], 92.0
    for color, name, note in reversed(layers):
        body.append(
            f'<rect x="{LEGEND_LEFT:.1f}" y="{y - 10:.1f}" width="12" height="12"'
            f' rx="2" fill="{color}"/>'
        )
        body.append(figure_text(LEGEND_LEFT + 18, y, scrub(name), f' fill="{INK}"'))
        body.append(figure_text(LEGEND_LEFT + 18, y + 13, note, SMALL))
        y += 30
    return body


def _axis(ticks: Sequence[float], floor: float, height: float) -> list[str]:
    """Draw a guiding line across the panel at each amount, and name it on the left."""
    body = []
    for tick in ticks:
        y = floor - height * tick / ticks[-1]
        body.append(figure_line((PLOT_LEFT, y), (PLOT_END, y), f'"{GRID}"'))
        look = f' text-anchor="end"{SMALL}'
        body.append(figure_text(PLOT_LEFT - 8, y + 4, f"${tick:,.0f}", look))
    return body


def _render_months(
    title: str, how_to_read: str, layers: Sequence[Layer], bars: Sequence[Bar]
) -> str:
    """Draw a stacked bar per month, and below it the sum up to each month."""
    body = [*figure_head(title, how_to_read), *_legend(layers)]
    totals = [sum(bar.amounts) for bar in bars]
    sums = list(itertools.accumulate(totals))
    step = (PLOT_END - PLOT_LEFT) / len(bars)
    width = min(WIDEST_BAR, step * 0.6)
    bold = f' fill="{INK}" font-weight="600"'
    body.append(figure_text(ROWS_LEFT, 78, "Per month", bold))
    body.append(figure_text(ROWS_LEFT, SUM_FLOOR - SUM_HEIGHT - 30, "Sum so far", bold))
    upper, lower = (
        round_ticks(amount or 1.0, MOST_STEPS) for amount in (max(totals), sums[-1])
    )
    body += _axis(upper, MONTHS_FLOOR, PANEL_HEIGHT)
    body += _axis(lower, SUM_FLOOR, SUM_HEIGHT)
    spots = []
    for i, (bar, total) in enumerate(zip(bars, totals, strict=True)):
        x, top = PLOT_LEFT + step * (i + 0.5), MONTHS_FLOOR
        for layer, amount in zip(layers, bar.amounts, strict=True):
            height = PANEL_HEIGHT * amount / upper[-1]
            if not height:
                continue
            top -= height
            # A gap would cover a piece this thin.
            gap = f' stroke="{SURFACE}"' if height > LEAST_WITH_GAP else ""
            body.append(
                f'<rect x="{x - width / 2:.1f}" y="{top:.1f}" width="{width:.1f}"'
                f' height="{height:.1f}" fill="{layer.color}"{gap}/>'
            )
        if total:
            body.append(figure_text(x, top - 7, f"${total:,.0f}", AMOUNT))
        spots.append((x, SUM_FLOOR - SUM_HEIGHT * sums[i] / lower[-1]))
        for floor in (MONTHS_FLOOR, SUM_FLOOR):
            look = f' text-anchor="middle"{SMALL}'
            body.append(figure_text(x, floor + 15, scrub(bar.month), look))
    body += [
        figure_line(a, b, f'"{INK}" stroke-width="2"')
        for a, b in itertools.pairwise(spots)
    ]
    for (x, y), total in zip(spots, sums, strict=True):
        body.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{INK}"'
            f' stroke="{SURFACE}" stroke-width="1.5"/>'
        )
        body.append(figure_text(x, y - 10, f"${total:,.0f}", AMOUNT))
    return figure_page(title, LEAST_WIDTH, SUM_FLOOR + 28, body)


def render_costs(months: Sequence[MonthCosts]) -> str:
    """Draw what the recorded runs and their grading used."""
    used = [key for key in months[0].costs if any(m.costs[key] for m in months)]
    colors = dict(zip(TOOL_TITLES, itertools.cycle(MODEL_COLORS), strict=False))
    models, layers = [], []
    for tool in TOOL_TITLES:
        own = [key for key in used if key[0] == tool]
        models += own
        layers += [
            Layer(shade, model, TOOL_TITLES[tool])
            for shade, (_, model) in zip(
                _shades(colors[tool], len(own)), own, strict=True
            )
        ]
    layers.append(Layer(GRADING_COLOR, "grading", "by Claude, for every tool"))
    return _render_months(
        "What the evals cost at list price",
        "The work per root model and the grading, per month. Every run was made on a"
        " subscription, so none was billed at this price.",
        layers,
        [Bar(m.month, [*(m.costs[key] for key in models), m.grading]) for m in months],
    )


def render_development(
    months: Sequence[tuple[str, Mapping[str, float]]], models: Mapping[str, float]
) -> str:
    """Draw what developing the harness used, each family in shades of one color."""
    layers, stacked = [], []
    # The families that cost the most stand at the bottom, on the common line.
    for family in FAMILIES:
        own = [model for model in models if family_of(model) == family]
        stacked += own
        layers += [
            Layer(shade, model, f"${models[model]:,.0f}")
            for shade, model in zip(
                _shades(FAMILY_COLORS[family], len(own)), own, strict=True
            )
        ]
    return _render_months(
        "What developing the harness cost at list price",
        "Per month and model, without the evals. All of it ran on a subscription, so"
        " none was billed at this price.",
        layers,
        [Bar(month, [m.get(model, 0.0) for model in stacked]) for month, m in months],
    )
