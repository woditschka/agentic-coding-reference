"""Render the page that shows a trial beside the team."""

from collections import Counter
from collections.abc import Mapping
from pathlib import Path

import bench_paths
from json_values import finite, json_list, json_table
from page_text import (
    ABSENT,
    SECONDS_PER_MINUTE,
    UNRECORDED,
    code_cell,
    scrub,
    table_row,
    table_rule,
)
from run_page import RunFolder
from run_records import (
    ARM_TITLES,
    DEV_LABEL_PREFIX,
    TEAM_SIDE,
    TOOL_CLAUDE,
    TOOL_TITLES,
    Run,
    version_key,
)
from tools_page import (
    BuiltRun,
    building_runs,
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
from trial import Trial
from trial_figure import render_setups
from trial_overview import Setup, overview_lines, setups_of
from trial_registry import TRIALS

TRIAL_NOUN = "side"
# What every trial's page says of its form, after the trial's own opening.
TRIAL_PAGE_FORM = (
    "Every figure is derived from a run folder. How to read a version, its tables"
    " and its folds is stated in"
    " [`TOOLS.md`](TOOLS.md#reading-a-version); a side stands here where a tool"
    " stands there. Only team runs on the same tool, root model, version, fixture commit and task"
    " as a trial run are shown. Team runs from another invocation are among them; each"
    " run's folder carries its date. The first section holds every model and"
    " shape against the rule stated under its table. That reads these runs and gives no"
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
    """Render a trial's page: its runs beside the team's on the same version and base, or None without one."""
    trial = TRIALS[name]
    builds = _trial_builds([r for r in every if r.trial == name])
    if not builds:
        return None
    lines = [f"# Trial: {ARM_TITLES[trial.word]} beside the Team", ""]
    for paragraph in (*trial.intro, TRIAL_PAGE_FORM):
        lines += [paragraph, ""]
    newest = _newest_setups(name, every)
    figure = trial_figure_path(name).name if _drawing(newest) else None
    lines += [f"## Models and shapes on {scrub(builds[0][1][0].version)}", ""]
    lines += overview_lines(newest, figure)
    for index, (heading, own) in enumerate(builds):
        runs = [
            BuiltRun(
                r,
                patch_changes((patches or {}).get(r.folder, "")),
                (spent or {}).get(r.folder, {}),
                TEAM_SIDE if r.trial is None else trial.word,
            )
            for r in (*_team_beside(own, every), *own)
        ]
        lines += _trial_version_lines(trial, heading, runs, detail=index == 0)
    return "\n".join(lines).rstrip("\n") + "\n"


def _newest_setups(name: str, every: list[Run]) -> list[Setup]:
    """Return the setups of the newest version with a run of the trial: each model's newest build and the team beside it."""
    builds = _trial_builds([r for r in every if r.trial == name])
    version = builds[0][1][0].version
    # The builds stand newest first, and an older one is another harness. A run
    # that broke before the install names no build and replaces none.
    latest: dict[tuple[str, str], list[Run]] = {}
    for _heading, own in sorted(builds, key=lambda b: not b[1][0].trial_build):
        if own[0].version == version:
            latest.setdefault((own[0].tool, own[0].model_requested), own)
    word = TRIALS[name].word
    return setups_of(
        (side, r)
        for own in latest.values()
        for side, runs in ((TEAM_SIDE, _team_beside(own, every)), (word, own))
        for r in runs
    )


def _drawing(setups: list[Setup]) -> str | None:
    """Draw the figure of one version's setups; a dev version has none, since git never holds its runs."""
    version = setups[0].runs[0].version
    if version.startswith(DEV_LABEL_PREFIX):
        return None
    return render_setups(setups, scrub(version))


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
    """Render the page of each trial with a tagged run, and its local page while a dev run of it exists."""
    # A committed row would link folders git never holds, as on the trend.
    tagged = [r for r in every if not r.version.startswith(DEV_LABEL_PREFIX)]
    pages: dict[Path, str | None] = {}
    for name in TRIALS:
        if any(r.trial == name for r in tagged):
            pages[trial_figure_path(name)] = _drawing(_newest_setups(name, tagged))
        pages[trial_page_path(name)] = render_trial(name, tagged, patches, spent)
        if any(
            r.trial == name and r.version.startswith(DEV_LABEL_PREFIX) for r in every
        ):
            pages[trial_page_path(name, dev=True)] = render_trial(
                name, every, patches, spent
            )
    return {path: text for path, text in pages.items() if text is not None}


def trial_page_path(name: str, *, dev: bool = False) -> Path:
    """Return where a trial's page lives, beside the trend; the dev one is ignored by git."""
    return (
        bench_paths.TREND.parent
        / f"TRIAL-{TRIALS[name].word}{'-dev' if dev else ''}.md"
    )


def trial_figure_path(name: str) -> Path:
    """Return where the figure of a trial's page lives, beside the page."""
    return trial_page_path(name).with_suffix(".svg")


def optional_pages() -> tuple[Path, ...]:
    """Return the pages that exist only while a run backs them."""
    trials = (
        trial_page_path(name, dev=dev) for name in TRIALS for dev in (False, True)
    )
    figures = (trial_figure_path(name) for name in TRIALS)
    return (bench_paths.TREND_DEV, bench_paths.TOOLS_PAGE, *trials, *figures)
