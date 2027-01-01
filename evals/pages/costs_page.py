"""Render the page that adds up what the evals and the development used, at list price."""

import re
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import NamedTuple

from records import bench_paths
from records.development_costs import FAMILIES, DevelopmentCosts, family_of
from records.run_records import DEV_LABEL_PREFIX, TOOL_TITLES, Run, version_key

from pages.costs_figure import MonthCosts, render_costs, render_development
from pages.page_text import ABSENT, code_cell, count_of, scrub, table_row, table_rule

SECONDS_PER_HOUR = 3600
_A_MONTH = re.compile(r"[0-9]{4}-(0[1-9]|1[0-2])-")
MONTHS_PER_YEAR = 12


class Spend(NamedTuple):
    """What a group of runs used: the runs themselves, their grading, and their time."""

    runs: int
    work: float
    grading: float
    hours: float

    @property
    def total(self) -> float:
        """Return the runs and their grading together."""
        return self.work + self.grading


def _work(r: Run) -> float | None:
    """Return a run's tokens at list price, or its tool's own figure where no count was kept."""
    return r.accounted_cost if r.accounted_cost is not None else r.cost


def spend_of(runs: Sequence[Run]) -> Spend:
    """Add up what the runs used; a run without a figure adds nothing."""
    return Spend(
        len(runs),
        sum(_work(r) or 0.0 for r in runs),
        sum(r.judge_cost or 0.0 for r in runs),
        sum(r.wall or 0.0 for r in runs) / SECONDS_PER_HOUR,
    )


def _month(r: Run) -> str:
    """Return the year and month a run started in."""
    return str(r.started)[:7]


def _count_of_month(month: str) -> int:
    """Return a month's place in a running count."""
    return int(month[:4]) * MONTHS_PER_YEAR + int(month[5:7]) - 1


def _name_of_month(count: int) -> str:
    """Return the year and month at a place in the running count."""
    return f"{count // MONTHS_PER_YEAR}-{count % MONTHS_PER_YEAR + 1:02d}"


def _months(first: str, last: str) -> list[str]:
    """Return every month from the first to the last, one without a run included."""
    counts = range(_count_of_month(first), _count_of_month(last) + 1)
    return [_name_of_month(count) for count in counts]


def _models(runs: Sequence[Run]) -> list[tuple[str, str]]:
    """Return each tool's root models, in the order the harness versions ran on them."""
    seen = dict.fromkeys(
        (r.tool, r.model_requested)
        for r in sorted(runs, key=lambda r: version_key(r.version))
    )
    return sorted(seen, key=lambda key: list(TOOL_TITLES).index(key[0]))


def _money(value: float) -> str:
    """Render an amount in whole dollars."""
    return f"${value:,.0f}"


def _share(part: float, whole: float) -> str:
    """Render a part of the whole in percent, a trace as less than one."""
    share = f"{part / whole:.0%}" if whole else ABSENT
    return "<1%" if share == "0%" and part else share


def _spend_cells(spend: Spend) -> list[str]:
    """Render a group's runs, time and amounts."""
    return [
        str(spend.runs),
        f"{spend.hours:.0f} h",
        _money(spend.work),
        _money(spend.grading),
        f"**{_money(spend.total)}**",
    ]


SPEND_HEAD = ("Runs", "Run time", "Work", "Grading", "Total")


def _table(head: Sequence[str], rows: Sequence[Sequence[str]]) -> list[str]:
    """Render a table and the empty line after it."""
    return [table_row(head), table_rule(len(head)), *map(table_row, rows), ""]


def _grouped(
    runs: Sequence[Run], group: Callable[[Run], object]
) -> Callable[[object], Spend]:
    """Return how to read one group's spend."""
    return lambda key: spend_of([r for r in runs if group(r) == key])


def _usage_cells(count: int, hours: str, amount: float) -> list[str]:
    """Render a count, its time, its amount and the amount for each."""
    each = f"${amount / count:.2f}" if amount else ABSENT
    return [str(count), hours, f"**{_money(amount)}**", each]


def _model_rows(runs: Sequence[Run]) -> list[list[str]]:
    """Render what the work on each root model used, then what each grading model used."""
    spend = _grouped(runs, lambda r: (r.tool, r.model_requested))
    rows = []
    for tool, model in _models(runs):
        own = spend((tool, model))
        cells = _usage_cells(own.runs, f"{own.hours:.0f} h", own.work)
        rows.append([TOOL_TITLES[tool], code_cell(model), *cells])
    graded = [r for r in runs if r.judge_cost]
    for judge in sorted({r.judge_model or "" for r in graded}):
        prices = [r.judge_cost or 0.0 for r in graded if (r.judge_model or "") == judge]
        cells = _usage_cells(len(prices), ABSENT, sum(prices))
        rows.append(["Grading, runs of every tool", code_cell(judge or None), *cells])
    return rows


def _month_rows(runs: Sequence[Run], months: Sequence[str]) -> list[list[str]]:
    """Render what each month used, and the sum up to it."""
    spend = _grouped(runs, _month)
    rows, so_far = [], 0.0
    for month in months:
        own = spend(month)
        so_far += own.total
        rows.append([month, *_spend_cells(own), _money(so_far)])
    return rows


def _version_rows(runs: Sequence[Run]) -> list[list[str]]:
    """Render what each harness version used, the newest first."""
    spend = _grouped(runs, lambda r: r.version)
    versions = sorted({r.version for r in runs}, key=version_key, reverse=True)
    return [[scrub(v), *_spend_cells(spend(v))] for v in versions]


def _by_month(runs: Sequence[Run], months: Sequence[str]) -> list[MonthCosts]:
    """Return each month's total per root model, for the figure, from the empty month before the first run."""
    spend = _grouped(runs, lambda r: (_month(r), r.tool, r.model_requested))
    graded = _grouped(runs, _month)
    models = _models(runs)
    return [
        MonthCosts(
            month,
            {key: spend((month, *key)).work for key in models},
            graded(month).grading,
        )
        for month in (_name_of_month(_count_of_month(months[0]) - 1), *months)
    ]


def _development_models(costs: DevelopmentCosts) -> dict[str, float]:
    """Return each model's sum: by family, and in a family by first use."""
    sums: dict[str, float] = {}
    for amounts in costs.values():
        for model in sorted(amounts):
            sums[model] = sums.get(model, 0.0) + amounts[model]
    order = sorted(sums, key=lambda model: FAMILIES.index(family_of(model)))
    return {model: sums[model] for model in order}


def _development_section(costs: DevelopmentCosts, figure: str) -> list[str]:
    """Render what developing the harness used, as a figure and a line per model."""
    models = _development_models(costs)
    total = sum(models.values())
    rows = [
        [model, f"**{_money(amount)}**", _share(amount, total)]
        for model, amount in models.items()
    ]
    return [
        "## Developing the harness",
        "",
        f"The sessions that developed the harness used **{_money(total)}** at list price"
        f" from {min(costs)} to {max(costs)}, without the evals. The maintainer records"
        " the amounts in [`costs-development.toml`](costs-development.toml).",
        "",
        f"![List price of developing the harness per month and model, and the sum so far]({figure})",
        "",
        *_table(["Model", "List price", "Share"], rows),
    ]


def _together(evals: float, costs: DevelopmentCosts) -> list[str]:
    """Render the evals and the development beside each other, with their sum."""
    development = sum(_development_models(costs).values())
    every = evals + development
    rows = [
        [name, f"**{_money(amount)}**", _share(amount, every)]
        for name, amount in (
            ("[Developing the harness](#developing-the-harness)", development),
            ("[Evals](#the-evals)", evals),
            ("Together", every),
        )
    ]
    return _table(["Part", "List price", "Share"], rows)


def _development_part(evals: float, costs: DevelopmentCosts, figure: str) -> list[str]:
    """Render the overview and the development, or nothing without a record."""
    if not costs:
        return []
    return [*_together(evals, costs), *_development_section(costs, figure)]


def _render_page(
    runs: Sequence[Run],
    months: Sequence[str],
    undated: int,
    development: DevelopmentCosts,
) -> str:
    """Render the page over the runs."""
    every = spend_of(runs)
    unknown = sum(_work(r) is None for r in runs)
    _, figure, development_figure = (path.name for path in costs_paths())
    lines = [
        "# What the Development and the Evals Cost",
        "",
        "**Nothing was billed at this price.** All of it ran on subscriptions. The"
        " figures state what the same tokens cost at the providers' API list prices.",
        "",
        *_development_part(every.total, development, development_figure),
        "## The evals",
        "",
        f"The {count_of(every.runs, 'recorded run')} since {months[0]} used"
        f" **{_money(every.total)}** of model usage at list price:"
        f" {_money(every.work)} for the work and {_money(every.grading)} for grading it."
        f" They ran for {every.hours:.0f} hours.",
        "",
        "### Over time",
        "",
        f"![List price of the recorded runs per month and model with their grading, and the sum so far]({figure})",
        "",
        *_table(["Month", *SPEND_HEAD, "Sum so far"], _month_rows(runs, months)),
        "### Per model",
        "",
        *_table(
            ["Used for", "Model", "Runs", "Run time", "List price", "Per run"],
            _model_rows(runs),
        ),
        "- **Used for:** the tool whose runs did the work, or the grading. Claude grades the"
        " runs of every tool, so the grading has a row of its own.",
        "- **Model:** the root session's model. A run's other agents can use further models,"
        " and the row counts their usage too. In the grading row it is the model that"
        " grades.",
        "- **Runs:** the grading row counts the graded runs. They are among the runs of the"
        " rows above, not further ones. The refusal task is not graded, and a"
        " few other runs have no grading.",
        "- **Run time:** how long the runs took. The grading's time is not recorded.",
        "- **List price:** the rows add up to the sum at the top of this part, apart"
        " from rounding.",
        "- **Per run:** the list price divided by the runs. It does not compare the models,"
        " because each row holds other tasks, harness versions and shapes."
        " [`TOOLS.md`](TOOLS.md) compares them on the same tasks.",
        "",
        "### Per harness version",
        "",
        *_table(["Version", *SPEND_HEAD], _version_rows(runs)),
        "### What the sum leaves out",
        "",
        "- **Evals of unreleased versions:** these runs are not committed, so neither"
        " part of the page counts them.",
        "- **Replaced work:** runs that were deleted, and a grading that a later one"
        " replaced.",
        f"- **Unrecorded usage:** {count_of(unknown, 'run')} without a figure, counted as"
        " zero. The sum is therefore a lower bound.",
        *(
            [f"- **No start date:** {count_of(undated, 'run')} no month can hold."]
            if undated
            else []
        ),
    ]
    return "\n".join(lines) + "\n"


def costs_paths() -> tuple[Path, Path, Path]:
    """Return where the page and its two figures live, beside the trend."""
    results = bench_paths.TREND.parent
    return (
        results / "COSTS.md",
        results / "costs.svg",
        results / "costs-development.svg",
    )


def _development_figure(costs: DevelopmentCosts) -> str:
    """Draw the record from the empty month before its first one."""
    first = _name_of_month(_count_of_month(min(costs)) - 1)
    months = [(month, costs.get(month, {})) for month in _months(first, max(costs))]
    return render_development(months, _development_models(costs))


def costs_views(
    every: Sequence[Run], development: DevelopmentCosts | None = None
) -> dict[Path, str]:
    """Render the page over every tagged run, trials included, or nothing without one."""
    tagged = [r for r in every if not r.version.startswith(DEV_LABEL_PREFIX)]
    runs = [r for r in tagged if _A_MONTH.match(str(r.started))]
    if not runs:
        return {}
    months = _months(min(map(_month, runs)), max(map(_month, runs)))
    page, figure, development_figure = costs_paths()
    views = {
        page: _render_page(runs, months, len(tagged) - len(runs), development or {}),
        figure: render_costs(_by_month(runs, months)),
    }
    if development:
        views[development_figure] = _development_figure(development)
    return views
