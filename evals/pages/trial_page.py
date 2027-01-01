"""Render the page that shows a trial beside the team."""

from collections import Counter
from collections.abc import Mapping
from pathlib import Path
from typing import NamedTuple

from records import bench_paths
from records.json_values import finite, json_list, json_table
from records.run_records import (
    ARM_TITLES,
    DEV_LABEL_PREFIX,
    TEAM_SIDE,
    TOOL_CLAUDE,
    TOOL_TITLES,
    Run,
    version_key,
)
from trials.trial import Trial
from trials.trial_registry import TRIALS

from pages.page_text import (
    ABSENT,
    SECONDS_PER_MINUTE,
    UNRECORDED,
    code_cell,
    scrub,
    table_row,
    table_rule,
)
from pages.run_page import RunFolder
from pages.tools_page import (
    BuiltRun,
    below_the_results,
    building_runs,
    figure_lines,
    glance_bullets,
    glance_cells,
    judge_lines_by_tool,
    patch_changes,
    principles_lines,
    runs_by_tool,
    shared_tasks,
    task_mean,
    tool_conditions,
    tools_task_lines,
)
from pages.tools_views import recorded_tools_views
from pages.trial_figure import (
    can_be_drawn,
    render_findings,
    render_overall,
    render_quality,
    render_shapes,
    render_tasks,
)
from pages.trial_overview import (
    Setup,
    against_team,
    difference_cell,
    overview_lines,
    setups_of,
    state_lines,
)
from pages.version_trend import (
    TREND_HEADING,
    VersionSetups,
    render_version_trend,
    trend_notes,
    trend_rows,
    trend_table,
)

TRIAL_NOUN = "side"
# What every trial's page says of its form, after the trial's own opening.
TRIAL_PAGE_FORM = (
    "Every figure is derived from a run folder. [`COSTS.md`](COSTS.md) adds up what the"
    " runs used. How to read a version, its tables"
    " and its folds is stated in"
    " [`TOOLS.md`](TOOLS.md#reading-a-version); a side stands here where a tool"
    " stands there. Only team runs on the same tool, root model, version, fixture commit and task"
    " as a trial run are shown. Team runs from another invocation are among them; each"
    " run's folder carries its date. Each version sets every model and"
    " shape against one stated rule. That reads these runs and gives no"
    " verdict on which shape to use: the choice stays the owner's."
)
MONEY_HEADING = "### Where the money went"
# The part of the work an agent does, by its name. What no entry names, a
# coordinator or an agent a session started by itself, is counted as other.
STAGE_MAIN = "Main session"
STAGE_REQUIREMENTS = "Requirements"
STAGE_DESIGN = "Design"
STAGE_BUILD = "Build"
STAGE_REVIEW = "Review"
STAGE_GRADING = "Change grading"
STAGE_OTHER = "Other agents"
STAGES = (
    STAGE_MAIN,
    STAGE_REQUIREMENTS,
    STAGE_DESIGN,
    STAGE_BUILD,
    STAGE_REVIEW,
    STAGE_GRADING,
    STAGE_OTHER,
)
_AGENT_STAGES = {
    "(parent)": STAGE_MAIN,
    "product-requirements-expert": STAGE_REQUIREMENTS,
    "system-design-expert": STAGE_DESIGN,
    "feature-implementer": STAGE_BUILD,
    "feature-implementer-routine": STAGE_BUILD,
    "review-planner": STAGE_REVIEW,
    "change-grader": STAGE_GRADING,
}


def agent_stage(agent_type: str) -> str:
    """Return the part of the work an agent does, read from its name without the plugin's prefix."""
    name = agent_type.rsplit(":", 1)[-1]
    if name.endswith("-reviewer"):
        return STAGE_REVIEW
    return _AGENT_STAGES.get(name, STAGE_OTHER)


def stage_costs(costs: Mapping[str, object] | None) -> dict[str, float]:
    """Sum a cost record per part of the work; empty when the record splits nothing."""
    spent: dict[str, float] = {}
    for agent in json_list((costs or {}).get("per_agent")):
        if not isinstance(agent, dict):
            continue
        cost = finite(json_table(agent, "totals").get("cost"))
        stage = agent_stage(str(agent.get("agent_type")))
        spent[stage] = spent.get(stage, 0.0) + (cost or 0.0)
    return spent


def recorded_stage_costs(
    folders: Mapping[Path, RunFolder],
) -> dict[str, dict[str, float]]:
    """Return each loaded folder's cost per part of the work, keyed as a run names its folder."""
    return {
        out_dir.relative_to(bench_paths.RUNS_DIR.parent).as_posix(): spent
        for out_dir, folder in folders.items()
        if (spent := stage_costs(folder.costs))
    }


def _ungraded_rows(
    spent: Mapping[str, Mapping[str, float]],
    totals: Mapping[str, float],
    counted: Mapping[str, list[list[BuiltRun]]],
) -> list[str]:
    """Return each side's cost and time without the change grader, where a side has one."""
    if not any(parts[STAGE_GRADING] for parts in spent.values()):
        return []
    costs = [
        f"${total - spent[side][STAGE_GRADING]:.2f}" for side, total in totals.items()
    ]
    minutes = [
        task_mean(
            [
                [
                    wall / SECONDS_PER_MINUTE
                    for b in reps
                    if (wall := b.run.delivery_wall) is not None
                ]
                for reps in tasks
            ]
        )
        for tasks in counted.values()
    ]
    return [
        table_row(["Total without change grading", *costs]),
        table_row(
            [
                "Time without change grading",
                *(ABSENT if m is None else f"{m:.1f} min" for m in minutes),
            ]
        ),
    ]


def _money_lines(by_side: Mapping[str, list[BuiltRun]], note: str) -> list[str]:
    """Render the cost per part of the work and side, or nothing unless every counted run splits its cost."""
    building = runs_by_tool(building_runs(b for reps in by_side.values() for b in reps))
    shared = shared_tasks(building)
    counted = {
        side: [[b for b in reps if b.run.task == task] for task in shared]
        for side, reps in building.items()
    }
    runs = [b for tasks in counted.values() for reps in tasks for b in reps]
    if not runs or not all(b.stage_costs for b in runs):
        return []
    spent = {
        side: {
            stage: task_mean(
                [[b.stage_costs.get(stage, 0.0) for b in reps] for reps in tasks]
            )
            or 0.0
            for stage in STAGES
        }
        for side, tasks in counted.items()
    }
    totals = {side: sum(parts.values()) for side, parts in spent.items()}

    def cell(side: str, stage: str) -> str:
        cost = spent[side][stage]
        return f"${cost:.2f} ({cost / totals[side]:.0%})" if cost else ABSENT

    rows = [
        table_row([stage, *(cell(side, stage) for side in spent)])
        for stage in STAGES
        if any(parts[stage] for parts in spent.values())
    ]
    return [
        MONEY_HEADING,
        "",
        table_row(["Part", *(ARM_TITLES[side] for side in spent)]),
        table_rule(1 + len(spent)),
        *rows,
        table_row(["**Total**", *(f"**${total:.2f}**" for total in totals.values())]),
        *_ungraded_rows(spent, totals, counted),
        "",
        "- **Basis:** the runs and list prices of **Cost** above, per run.",
        f"- {note}",
        "",
    ]


def _trial_version_lines(
    trial: Trial, heading: str, runs: list[BuiltRun], *, detail: bool
) -> list[str]:
    """Render one build of a trial on one version: its sides, the overview, the money, the judge, a section per task."""
    by_side = runs_by_tool(runs)
    building = runs_by_tool(building_runs(runs))
    shared = shared_tasks(building)
    lines = [f"## {heading}", ""]
    lines += [
        tool_conditions(side, [b.run for b in reps]) for side, reps in by_side.items()
    ]
    lines += [
        f"- **Not as planned in {code_cell(b.run.task)} r{b.run.rep}:**"
        f" {'; '.join(trial.misses.get(key, scrub(key)) for key in b.run.trial_misses)}"
        for b in runs
        if b.run.trial_misses
    ]
    if any(b.run.misstated_entry for b in runs):
        lines.append(
            "- **Wrong in the run records:** some manifests of this trial state under"
            " `prep` that the bench's routing sentences opened the first message. They"
            " did not. A trial's message opens with one sentence that names the rules"
            " file, then states the task. The records stay as they were written."
        )
    if any(b.run.tool != TOOL_CLAUDE for b in runs):
        lines.append(
            "- **Not read on this tool:** whether the reviewer worked independently of"
            " the agent that built the change."
        )
    lines += [
        "",
        "### At a glance",
        "",
        table_row(["Side", "Models", "Time", "Cost"]),
        table_rule(4),
        *(
            table_row(glance_cells(side, building.get(side, []), shared))
            for side in by_side
        ),
        "",
        *glance_bullets(by_side, building, shared, TRIAL_NOUN),
        "",
        *_money_lines(by_side, trial.money_note),
        *judge_lines_by_tool(by_side, TRIAL_NOUN),
    ]
    for task in sorted({b.run.task for b in runs}):
        lines += tools_task_lines(
            [b for b in runs if b.run.task == task], detail=detail, noun=TRIAL_NOUN
        )
    return lines + principles_lines(runs, TRIAL_NOUN)


def render_trial(
    name: str,
    every: list[Run],
    patches: Mapping[str, str] | None = None,
    spent: Mapping[str, Mapping[str, float]] | None = None,
) -> str | None:
    """Render every version of a trial on one page, its runs beside the team's on the same base, or None without one."""
    versions = _trial_versions(name, every)
    if not versions:
        return None
    setups = _version_setups(name, every, versions[0])
    lines = [
        *_opening(name),
        *_setups_lines(setups, None),
        *_build_lines(name, every, Recorded(patches or {}, spent or {}), versions[0]),
    ]
    return _page(lines)


def _page(lines: list[str]) -> str:
    """Join a page's lines, closed by one newline."""
    return "\n".join(lines).rstrip("\n") + "\n"


def _opening(name: str) -> list[str]:
    """Render a trial's title, its own opening and what every trial's page says of its form."""
    trial = TRIALS[name]
    lines = [f"# Trial: {ARM_TITLES[trial.word]} beside the Team", ""]
    for paragraph in (*trial.intro, TRIAL_PAGE_FORM):
        lines += [paragraph, ""]
    return lines


def _setups_lines(setups: list[Setup], figures: tuple[str, ...] | None) -> list[str]:
    """Render one version's models and shapes against the stated rule."""
    version = scrub(setups[0].runs[0].version)
    heading = f"## Models and shapes on {version}"
    return [heading, "", *overview_lines(setups, figures)]


class Recorded(NamedTuple):
    """What a page shows of the runs beyond their results, by run folder."""

    patches: Mapping[str, str]
    spent: Mapping[str, Mapping[str, float]]


def _build_lines(
    name: str, every: list[Run], recorded: Recorded, detailed: str | None
) -> list[str]:
    """Render each build of a trial beside the team, the newest version first, with the diffs of one version."""
    trial = TRIALS[name]
    lines: list[str] = []
    for heading, own in _trial_builds([r for r in every if r.trial == name]):
        runs = [
            BuiltRun(
                r,
                patch_changes(recorded.patches.get(r.folder, "")),
                recorded.spent.get(r.folder, {}),
                TEAM_SIDE if r.trial is None else trial.word,
            )
            for r in (*_team_beside(own, every), *own)
        ]
        detail = own[0].version == detailed
        lines += _trial_version_lines(trial, heading, runs, detail=detail)
    return lines


def _trial_versions(name: str, every: list[Run]) -> list[str]:
    """Return every version with a run of the trial, newest first."""
    return sorted(
        {r.version for r in every if r.trial == name}, key=version_key, reverse=True
    )


def _version_setups(name: str, every: list[Run], version: str) -> list[Setup]:
    """Return one version's setups: each model's newest build of the trial and the team beside it."""
    builds = _trial_builds(
        [r for r in every if r.trial == name and r.version == version]
    )
    # The builds stand newest first, and an older one is another harness. A run
    # that broke before the install names no build and replaces none.
    latest: dict[tuple[str, str], list[Run]] = {}
    for _heading, own in sorted(builds, key=lambda b: not b[1][0].trial_build):
        latest.setdefault((own[0].tool, own[0].model_requested), own)
    word = TRIALS[name].word
    return setups_of(
        (side, r)
        for own in latest.values()
        for side, runs in ((TEAM_SIDE, _team_beside(own, every)), (word, own))
        for r in runs
    )


def _against_lines(setups: VersionSetups) -> list[str]:
    """Render how far the trial lies from the team in each version, the newest first."""
    head = ["Version", "Against the team", "Score", "Cost", "Time"]
    return [
        table_row(head),
        table_rule(len(head)),
        *(
            table_row(
                [
                    scrub(v),
                    f"{TOOL_TITLES[c.other.tool]}, {code_cell(c.other.model)}",
                    *map(difference_cell, (c.score, c.cost, c.minutes)),
                ]
            )
            for v, own in setups.items()
            for c in against_team(own)
        ),
        "",
        "- **Against the team:** in each version over the building tasks both shapes have"
        " run there, with the 95 percent range under it. Two versions moved apart only"
        " where their ranges do.",
    ]


def _trend_lines(name: str, setups: VersionSetups, figure: str | None) -> list[str]:
    """Render the section that sets a trial's versions beside each other and links their reports."""
    lines = [TREND_HEADING, ""]
    if figure:
        words = "Score, cost and time of every tool and shape over the versions"
        lines = figure_lines(TREND_HEADING, words, figure)
    return [
        *lines,
        "Each version links to its full report: every task, what each side built, and the"
        " diffs.",
        "",
        *trend_table(setups, {v: _link(trial_report_path(name, v)) for v in setups}),
        *_against_lines(setups),
        *trend_notes(setups),
    ]


def _report(name: str, runs: list[Run], recorded: Recorded) -> dict[Path, str]:
    """Render the full report of one version of a trial, with its figures and a page of diffs per tool."""
    (version,) = _trial_versions(name, runs)
    setups = _version_setups(name, runs, version)
    paths, drawn = trial_figure_paths(name, version), _drawings(setups)
    page, report = trial_page_path(name).name, trial_report_path(name, version)
    title = (
        f"# Trial: {ARM_TITLES[TRIALS[name].word]} beside the Team on {scrub(version)}"
    )
    used = {r.tool for r in runs if r.trial == name}
    # One page with every tool's diffs outgrows what a browser shows at once.
    diffs = {t: trial_diffs_path(name, version, t) for t in TOOL_TITLES if t in used}
    links = ", ".join(f"[{TOOL_TITLES[t]}]({path.name})" for t, path in diffs.items())
    lines = [
        title,
        "",
        f"The full report of one version. The other versions and the trial itself:"
        f" [`{page}`](../{page}). How to read the tables:"
        f" [`TOOLS.md`](../TOOLS.md#reading-a-version). The diffs per tool: {links}.",
        "",
        *_setups_lines(setups, tuple(p.name for p in paths) if drawn else None),
        *_build_lines(name, runs, recorded, None),
    ]
    views = {report: below_the_results(_page(lines))}
    for tool, path in diffs.items():
        lines = [
            f"{title}: Diffs on {TOOL_TITLES[tool]}",
            "",
            f"Every task on one tool, with the diffs of each side's first run. The"
            f" version on every tool: [`{report.name}`]({report.name}).",
            "",
            *_build_lines(name, [r for r in runs if r.tool == tool], recorded, version),
        ]
        views[path] = below_the_results(_page(lines))
    return views | dict(zip(paths, drawn or (), strict=False))


def _entry_views(name: str, setups: VersionSetups) -> dict[Path, str]:
    """Render a trial's entry page: its versions beside each other, and the newest one in short."""
    newest = next(iter(setups))
    own = list(setups[newest])
    views: dict[Path, str] = {}
    rows = trend_rows(setups) if len(setups) > 1 else []
    if rows:
        title = f"Team and {ARM_TITLES[TRIALS[name].word].lower()} over the versions"
        views[_trend_path(name)] = render_version_trend(title, rows)
    overall, by_shape, *_rest = map(_link, trial_figure_paths(name, newest))
    lines = [
        *_opening(name),
        *_trend_lines(name, setups, _link(_trend_path(name)) if rows else None),
        f"## Models and shapes on {scrub(newest)}",
        "",
        *state_lines(
            own,
            (overall, by_shape) if _drawings(own) else None,
            _link(trial_report_path(name, newest)),
        ),
    ]
    return views | {trial_page_path(name): _page(lines)}


def _drawings(setups: list[Setup]) -> tuple[str, ...] | None:
    """Draw the five figures of one version's setups; a dev version has none, since git never holds its runs."""
    version = scrub(setups[0].runs[0].version)
    if version.startswith(DEV_LABEL_PREFIX) or not can_be_drawn(setups):
        return None
    return (
        render_overall(setups, version),
        render_shapes(setups, version),
        render_quality(setups, version),
        render_findings(setups, version),
        render_tasks(setups, version),
    )


def _trial_builds(runs: list[Run]) -> list[tuple[str, list[Run]]]:
    """Group a trial's runs by version, tool, root model and build, the newest version first, each group under its heading."""
    # Two builds of a trial are two harnesses, so no average holds both, and
    # none holds two models.
    builds: dict[tuple[str, str, str, str], list[Run]] = {}
    for r in sorted(runs, key=lambda r: r.started, reverse=True):
        key = (r.version, r.tool, r.model_requested, r.trial_build)
        builds.setdefault(key, []).append(r)
    models = Counter((v, t) for v, t, _m in {key[:3] for key in builds})
    drafts = Counter(key[:3] for key in builds)
    tools = list(TOOL_TITLES)
    ordered = sorted(builds, key=lambda key: tools.index(key[1]))
    ordered.sort(key=lambda key: version_key(key[0]), reverse=True)

    def heading(version: str, tool: str, model: str, build: str) -> str:
        parts = [
            scrub(version) + ("" if tool == TOOL_CLAUDE else f" on {TOOL_TITLES[tool]}")
        ]
        if models[version, tool] > 1:
            parts.append(scrub(model))
        if drafts[version, tool, model] > 1:
            parts.append(f"trial build {scrub(build or UNRECORDED)}")
        return ", ".join(parts)

    return [(heading(*key), builds[key]) for key in ordered]


def _team_beside(own: list[Run], every: list[Run]) -> list[Run]:
    """Return the team's runs that share a trial's tool, root model, version, base commit and task: no other is a comparison."""

    def cell(r: Run) -> tuple[str, ...]:
        return (r.tool, r.model_requested, r.version, r.epoch, r.task)

    cells = {cell(r) for r in own}
    return [r for r in every if r.trial is None and cell(r) in cells]


def trial_views(
    every: list[Run],
    patches: Mapping[str, str] | None = None,
    spent: Mapping[str, Mapping[str, float]] | None = None,
) -> dict[Path, str]:
    """Render each trial's entry page and a report per tagged version, and its local page while a dev run of it exists."""
    # A committed row would link folders git never holds, as on the trend.
    tagged = [r for r in every if not r.version.startswith(DEV_LABEL_PREFIX)]
    pages: dict[Path, str] = {}
    for name in TRIALS:
        # The label names a file, so only a version number has a page.
        versions = [v for v in _trial_versions(name, tagged) if version_key(v)[0] == 0]
        if versions:
            pages |= _entry_views(
                name, {v: _version_setups(name, tagged, v) for v in versions}
            )
        for v in versions:
            runs = [r for r in tagged if r.version == v]
            pages |= _report(name, runs, Recorded(patches or {}, spent or {}))
        if any(
            r.trial == name and r.version.startswith(DEV_LABEL_PREFIX) for r in every
        ):
            local = render_trial(name, every, patches, spent)
            if local is not None:
                pages[trial_page_path(name, dev=True)] = local
    return pages


def trial_page_path(name: str, *, dev: bool = False) -> Path:
    """Return where a trial's page lives, beside the trend; the dev one is ignored by git."""
    return (
        bench_paths.TREND.parent
        / f"TRIAL-{TRIALS[name].word}{'-dev' if dev else ''}.md"
    )


def _folder() -> Path:
    """Return the folder that holds the reports and every figure of the trials."""
    return bench_paths.TREND.parent / "trials"


def _link(path: Path) -> str:
    """Return how a trial's page links a file of the folder."""
    return path.relative_to(bench_paths.TREND.parent).as_posix()


def _trend_path(name: str) -> Path:
    """Return where the figure over a trial's versions lives."""
    return _folder() / f"{TRIALS[name].word}-trend.svg"


def trial_report_path(name: str, version: str) -> Path:
    """Return where the full report of one version of a trial lives."""
    return _folder() / f"{TRIALS[name].word}-{version}.md"


def trial_diffs_path(name: str, version: str, tool: str) -> Path:
    """Return where the diffs of one version of a trial on one tool live."""
    return _folder() / f"{TRIALS[name].word}-{version}-{tool}.md"


def trial_figure_paths(name: str, version: str) -> tuple[Path, ...]:
    """Return where the five figures of one version of a trial live, in the page's order."""
    report = trial_report_path(name, version)
    drawn = ("overall", "shapes", "quality", "findings", "tasks")
    return tuple(
        report.with_name(f"{TRIALS[name].word}-{version}-{figure}.svg")
        for figure in drawn
    )


def optional_pages() -> tuple[Path, ...]:
    """Return the pages that exist only while a run backs them."""
    trials = (
        trial_page_path(name, dev=dev) for name in TRIALS for dev in (False, True)
    )
    recorded = (p for p in sorted(_folder().glob("*")) if p.suffix in (".md", ".svg"))
    return (bench_paths.TREND_DEV, *recorded_tools_views(), *trials, *recorded)
