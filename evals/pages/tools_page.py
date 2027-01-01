"""Render the page that compares the tools on one version."""

import re
import statistics
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import NamedTuple

from records import java_patch
from records.java_patch import AddedTest, FileChange, RuleCounts
from records.operator_notes import ToolNote, note_text
from records.run_records import (
    ARM_TITLES,
    JUDGE_FACETS,
    KIND_REFUSAL,
    STATUS_COMPLETE,
    STATUS_TIMEOUT,
    TOOL_CLAUDE,
    Run,
    version_key,
)
from records.run_scope import MAX_PATCH_BYTES, added_lines_by_file, patch_files

from pages.page_text import (
    ABSENT,
    EMBED_MAX_CHARS,
    EMBED_MAX_LINES,
    MAX_LISTED_PATHS,
    SECONDS_PER_MINUTE,
    SYNTHETIC_MODEL,
    UNRECORDED,
    code_cell,
    count_of,
    fenced_diff,
    html_fold,
    html_safe,
    scrub,
    table_row,
    table_rule,
)
from pages.run_page import rep_link

TOOLS_TITLE = "# Harness Runs by Tool"
TOOLS_INTRO = (
    "The page shows a harness version run on several tools: the same task"
    " texts, the same fixture, the same held-out tests. Each tool brings its"
    " own models, so a row describes a tool and model pair. The page describes"
    " each tool and ranks none. Version-to-version comparison on Claude Code is"
    " in [`TREND.md`](TREND.md). Method: [README](../README.md).",
    "Every figure is derived from a run folder: its manifest, result, ledger"
    " and patch. Claude Code runs install the harness as a plugin. The other"
    " tools get the same version as files in the project, and the bench's"
    " routing sentences in front of the task. Cost is tokens at each"
    " provider's API list prices; [`COSTS.md`](COSTS.md) adds it up over every run.",
    "The harness is developed on Claude Code. The project is not affiliated"
    " with any of the vendors; see its"
    " [Disclaimer](../../README.md#disclaimer).",
)
TOOLS_READING_HEADING = "### Reading a version"
TOOLS_READING = (
    "Each version has a page of its own. It names each tool's version and root model, then"
    " opens with **At a glance**, one row per tool. The judge's scores follow where one judge"
    " scored every tool, then each task. The version closes with the tests held"
    " against the project's testing principles. Where one judge scored every tool, the"
    " page also draws its figures: each bar an average, each dot one run.",
    "A task's table gives one row per tool. **Outcome** is the router's last"
    " answer in each run. **Clear** counts runs that"
    " passed the held-out test and the suite and finished their reviews; for"
    " the refusal task, runs that refused with no source file changed. A rep that did"
    " not clear is named with the part it missed. **Cost** and **Time** are"
    " means per run. `†` marks a cost that holds a run priced by the tool's own report"
    " alone. **Sent back**, **Findings** and **Tests** are means per run:"
    " reviews that requested changes or blocked, review findings, and test"
    " methods added. A dated note under the table explains a run that did not"
    " clear or that stands out.",
    "A feature or bugfix task then shows **How each tool built it**, read from"
    " the first rep of each tool so no run is picked by hand. **Extra** lists"
    " existing production files that only this tool's first rep changed. The"
    " lines under the table name what every run shares and which reps touch"
    " other classes than the first. Folds with the diffs follow."
    " The refusal task has no such part: a correct run"
    " there builds nothing.",
    "The folds hold the detail per tool: files with their functions and"
    " mappings, the briefs and what they gained, then the code diff, the docs"
    " diff and the test names. Names are pattern-matched from the Java patch;"
    " a form the pattern misses leaves a cell empty.",
    "**Judge** shows the blind judge's medians for design-fit · test-quality ·"
    " maintainability · doc-fit · doc-writing. The column appears only where one judge model"
    " has scored every tool's runs of the task. The judge is a Claude model, a"
    " caveat for its reading of the other tools' runs.",
)
JUDGE_HEADING = "### What the judge scored"
JUDGE_LEAD = (
    "A separate model reads each change, is not told which tool made it, and"
    " answers the same questions about defects for each. The answers give a score"
    " from 1 to 5."
)
_JUDGE_ROWS = {
    "design_fit": "**Design** fits the architecture",
    "test_quality": "**Tests** would catch a mistake",
    "maintainability": "**Maintainability**",
    "doc_fit": "**Docs** match the change",
    "doc_writing": "**Writing** is clear and concise",
}
GLANCE_LEAD = (
    "What it takes each tool to build a feature, and whether it builds the"
    " project's way: its architecture, its test rules, its docs."
)
REFERENCE_CLAUSE = "The harness is developed on it."
REFUSAL_TASK_LINE = (
    "A correct run refuses and changes no source file, so the section has no"
    " build table."
)
PRINCIPLES_HEADING = "### Tests against the project's testing principles"
PRINCIPLES_LEAD = (
    "The fixture's `testing-principles.md` states how its tests are written."
    " The table holds the tests each tool added against the rules a pattern"
    " can check."
)
_PRINCIPLES_BULLETS = (
    "**Asks for:** the direction the project's rule points in. `no target`"
    " marks a figure the rules do not rank. They call the test count a cost,"
    " never a score. A data-driven test fits only where one assertion covers"
    " a table of inputs.",
    "**Rates, not totals:** each figure is per test or per run. A figure"
    " describes the tests; it grades none of them.",
    "**Limits:** a name that matches the school can still name an"
    " implementation, and a declared constant can still be meaningless."
    " Request paths and view names are not counted as unnamed values; names of"
    " model attributes and form fields are.",
)
SELF_REPORT_MARK = "†"
MAINTAINER = "maintainer"
# Claude Code prints its version with this suffix; the tool is already named.
CC_VERSION_SUFFIX = " (Claude Code)"
_TASK_HEAD = (
    "Reps",
    "Clear",
    "Outcome",
    "Cost",
    "Time",
    "Sent back",
    "Findings",
    "Tests",
)
JUDGE_HEAD = "Judge"
# A requirement id of the fixture's briefs, and the folder of its decision
# records. A decision record's index is a brief, not a record.
_REQUIREMENT_ID = re.compile(r"REQ-[A-Z]+-\d+")
_DECISION_RECORDS = "/adr/"
_DECISION_INDEX = "README.md"
# The files of one directory a cell names before it gives their count, and
# the headings of one brief it names.
MAX_NAMED_FILES = 3
MAX_NAMED_HEADINGS = 3


@dataclass(frozen=True, slots=True)
class BuiltRun:
    """One run beside the files its recorded patch changes."""

    run: Run
    changes: tuple[FileChange, ...] = ()
    # What each agent of the run cost, by the part of the work it did; empty
    # when the record splits nothing.
    stage_costs: Mapping[str, float] = field(default_factory=dict)
    # The side of a trial the run stands on; empty is a run of its tool.
    side: str = ""

    @property
    def arm(self) -> str:
        """Return the column or row the run belongs to: its side of a trial, else its tool."""
        return self.side or self.run.tool

    def in_area(self, *areas: java_patch.Area) -> list[FileChange]:
        """Return the changed files of the named areas, area by area in patch order."""
        return [c for area in areas for c in self.changes if c.area == area]

    @property
    def patch_read(self) -> bool:
        """Tell whether the run's change is known: its files, or that it has none."""
        return bool(self.changes) or self.run.files_changed == 0

    @property
    def tests(self) -> list[AddedTest]:
        """Return the test methods the run's change adds."""
        return java_patch.added_tests(self.changes)

    @property
    def production(self) -> list[FileChange]:
        """Return the changed production files: Java sources, then resources."""
        return self.in_area(java_patch.AREA_CODE, java_patch.AREA_RESOURCE)


def patch_changes(patch: str) -> tuple[FileChange, ...]:
    """Split a recorded patch into its files; a patch past the size cap reads as no file."""
    if len(patch) > MAX_PATCH_BYTES:
        return ()
    # Every content line of a hunk opens with a mark, so a line that opens
    # with `diff --git ` is a file header wherever it stands.
    blocks = re.split(r"(?m)^(?=diff --git )", patch)
    changes = (_file_change(block.rstrip("\n")) for block in blocks)
    return tuple(change for change in changes if change is not None)


def _file_change(block: str) -> FileChange | None:
    """Read one file's block of a patch, or None for text that names no file."""
    paths = sorted(patch_files(block))
    if not block.startswith("diff --git ") or not paths:
        return None
    header, hunk_mark, body = block.partition("\n@@")
    hunks = f"@@{body}".split("\n") if hunk_mark else []
    added = next(iter(added_lines_by_file(block).values()), [])
    return FileChange(
        path=paths[0],
        new=any(line.startswith("new file mode ") for line in header.split("\n")),
        added=tuple(added),
        removed=tuple(line[1:] for line in hunks if line.startswith("-")),
        hunks=tuple(hunks),
        text=block,
        deleted=any(
            line.startswith("deleted file mode ") for line in header.split("\n")
        ),
    )


def _cleared_count(runs: Iterable[Run]) -> int:
    """Count the runs that meet the bench's bar."""
    return sum(1 for r in runs if r.cleared)


def missed_part(r: Run) -> str:
    """Name the part of the bar that a run which did not clear missed."""
    if r.status != STATUS_COMPLETE:
        return "cut at a limit" if r.status == STATUS_TIMEOUT else "session broke"
    if r.unfinished:
        return "reviews open"
    if r.task_kind == KIND_REFUSAL and r.src_files_changed is None:
        return "diff unrecorded"
    if r.task_kind == KIND_REFUSAL and r.src_files_changed != 0:
        return "source changed"
    return "tests"


def _clear_cell(runs: list[Run]) -> str:
    """Render how many runs cleared the bar, then each other rep with the part it missed."""
    missed = [f"r{r.rep}: {missed_part(r)}" for r in runs if not r.cleared]
    return "<br>".join([f"{_cleared_count(runs)}/{len(runs)}", *missed])


def list_price(r: Run) -> float | None:
    """Return the run's cost on the list-price basis, the tool's own report standing in without one."""
    return r.accounted_cost if r.accounted_cost is not None else r.cost


def _self_report_mark(runs: Iterable[Run]) -> str:
    """Return the mark for a cost that holds a run priced by its tool's report alone."""
    alone = any(r.accounted_cost is None and r.cost is not None for r in runs)
    return f" {SELF_REPORT_MARK}" if alone else ""


def _minutes(runs: Iterable[Run]) -> list[float]:
    """Return the recorded wall time of each run, in minutes."""
    return [r.wall / SECONDS_PER_MINUTE for r in runs if r.wall is not None]


def _prices(runs: Iterable[Run]) -> list[float]:
    """Return the recorded cost of each run."""
    return [price for r in runs if (price := list_price(r)) is not None]


def runs_by_tool(runs: Iterable[BuiltRun]) -> dict[str, list[BuiltRun]]:
    """Group runs by arm, the tool or the side of a trial, in the page's order, each arm's runs by rep."""
    listed = list(runs)
    grouped = {
        tool: sorted(
            (b for b in listed if b.arm == tool),
            key=lambda b: (b.run.rep, b.run.model_requested),
        )
        for tool in ARM_TITLES
    }
    return {tool: reps for tool, reps in grouped.items() if reps}


def building_runs(runs: Iterable[BuiltRun]) -> list[BuiltRun]:
    """Return the runs of the feature and bugfix tasks, which build something."""
    return [b for b in runs if b.run.task_kind != KIND_REFUSAL]


def shared_tasks(by_tool: Mapping[str, list[BuiltRun]]) -> list[str]:
    """Return the tasks every tool has a run of, the basis of a like-for-like figure."""
    per_tool = [{b.run.task for b in reps} for reps in by_tool.values()]
    return sorted(set.intersection(*per_tool)) if per_tool else []


def tool_conditions(tool: str, reps: list[Run]) -> str:
    """Render what one tool's runs of a version ran under: its version, root model, run count and time limit."""
    versions = {
        (r.tool_version or r.cc_version).removesuffix(CC_VERSION_SUFFIX) for r in reps
    }
    named = " / ".join(code_cell(v) for v in sorted(versions - {""}))
    models = " / ".join(code_cell(m) for m in sorted({r.model_requested for r in reps}))
    limits = " / ".join(
        str(m) for m in sorted({r.time_limit for r in reps if r.time_limit is not None})
    )
    limit = f", time limit {limits} minutes per run" if limits else ""
    return (
        f"- **{ARM_TITLES[tool]}:** {named or 'version unrecorded'},"
        f" root model {models}, {count_of(len(reps), 'run')}{limit}{_builds_note(reps)}"
    )


def _builds_note(reps: list[Run]) -> str:
    """Name the build of a trial's runs and whether a commit holds it."""
    builds = sorted({r.trial_build for r in reps} - {""})
    if not builds:
        return ""
    source = " from uncommitted files" if any(r.trial_dirty for r in reps) else ""
    return f", built as {' / '.join(code_cell(build) for build in builds)}{source}"


def task_mean(values_by_task: list[list[float]]) -> float | None:
    """Average the per-task means, so each task weighs the same; None without a value."""
    means = [statistics.mean(values) for values in values_by_task if values]
    return statistics.mean(means) if means else None


class FigureForm(NamedTuple):
    """How an overview figure prints: its mean, and each bound of its range."""

    mean: str
    bound: str


TIME_FORM = FigureForm("{:.0f} min", "{:.0f}")
COST_FORM = FigureForm("${:.2f}", "{:.2f}")
SCORE_FORM = FigureForm("{:.1f}", "{:g}")


def _glance_figure(
    values_by_task: list[list[float]], form: FigureForm, mark: str = ""
) -> str:
    """Render a task-weighted mean over the range of its single runs."""
    mean = task_mean(values_by_task)
    if mean is None:
        return ABSENT
    single = [value for values in values_by_task for value in values]
    low, high = form.bound.format(min(single)), form.bound.format(max(single))
    return f"{form.mean.format(mean)}{mark}<br>({low}–{high})"  # noqa: RUF001


def _glance_models(runs: list[Run]) -> str:
    """Render the root models of the runs, then the other models their sessions used."""
    roots = sorted({r.model_requested for r in runs})
    used = sorted({m for r in runs for m in r.models} - {*roots, SYNTHETIC_MODEL})
    return "<br>".join(code_cell(m) for m in [*roots, *used]) or ABSENT


def _in_short_text(tool: str, notes: Iterable[ToolNote]) -> str:
    """Return a tool's overview text: the reference clause on Claude Code, then its note."""
    parts = [REFERENCE_CLAUSE] if tool == TOOL_CLAUDE else []
    parts += [note_text(note) for note in notes if note.tool == tool]
    return " ".join(parts)


def glance_cells(tool: str, reps: list[BuiltRun], shared: list[str]) -> list[str]:
    """Return an arm's overview cells over its runs of the shared tasks: name, models, time, cost."""
    by_task = [[b.run for b in reps if b.run.task == task] for task in shared]
    runs = [r for task_runs in by_task for r in task_runs]
    return [
        ARM_TITLES[tool],
        _glance_models(runs),
        _glance_figure([_minutes(task) for task in by_task], TIME_FORM),
        _glance_figure(
            [_prices(task) for task in by_task], COST_FORM, _self_report_mark(runs)
        ),
    ]


def _glance_row(
    tool: str, reps: list[BuiltRun], shared: list[str], notes: list[ToolNote]
) -> str:
    """Render one tool's overview row over its runs of the shared tasks."""
    return table_row([*glance_cells(tool, reps, shared), _in_short_text(tool, notes)])


def _passed_bullet(by_tool: Mapping[str, list[BuiltRun]], shared: list[str]) -> str:
    """State whether every run on the shared tasks cleared the bar, per tool once one did not."""
    counted = {
        tool: runs
        for tool, reps in by_tool.items()
        if (runs := [b.run for b in reps if b.run.task in shared])
    }
    if all(r.cleared for runs in counted.values() for r in runs):
        line = (
            "**Passed:** every run on these tasks passed its held-out test and"
            " the project's suite, and finished its reviews."
        )
    else:
        tallies = (
            f"{ARM_TITLES[tool]} {_cleared_count(runs)} of {len(runs)}"
            for tool, runs in counted.items()
        )
        line = (
            "**Passed** the held-out test and the suite, with the reviews"
            f" finished: {', '.join(tallies)}."
        )
    return line + _failed_elsewhere(by_tool, shared)


def _failed_elsewhere(by_tool: Mapping[str, list[BuiltRun]], shared: list[str]) -> str:
    """Name the runs that did not clear on a task the overview leaves out, or nothing."""
    failed = [
        b
        for reps in by_tool.values()
        for b in reps
        if b.run.task not in shared and not b.run.cleared
    ]
    if not failed:
        return ""
    named = ", ".join(
        f"{ARM_TITLES[b.arm]} r{b.run.rep} on {code_cell(b.run.task)}" for b in failed
    )
    return f" Outside these tasks, {named} did not clear."


def _extra_reps(
    by_tool: Mapping[str, list[BuiltRun]], shared: list[str], usual: int
) -> list[tuple[str, str, int]]:
    """Return each tool and shared task with more runs than the usual count, with its count."""
    counts = [
        (ARM_TITLES[tool], task, sum(1 for b in reps if b.run.task == task))
        for tool, reps in by_tool.items()
        for task in shared
    ]
    return [extra for extra in counts if extra[2] > usual]


def _runs_bullet(
    by_tool: Mapping[str, list[BuiltRun]], shared: list[str], noun: str = "tool"
) -> str:
    """State which runs the overview counts, and which tool has fewer or more of them."""
    line = (
        f"**Runs:** feature and bugfix runs on the {count_of(len(shared), 'task')}"
        f" every {noun} has run; the refusal task is left out."
    )
    depth = {
        ARM_TITLES[tool]: min(
            sum(1 for b in reps if b.run.task == task) for task in shared
        )
        for tool, reps in by_tool.items()
    }
    fullest = max(depth.values())
    thin = [
        f"{title} has {count_of(runs, 'run')} per task so far"
        for title, runs in depth.items()
        if runs < fullest
    ]
    if not thin:
        more = [
            f" {title} ran {code_cell(task)} {count} times, the others {fullest}."
            for title, task, count in _extra_reps(by_tool, shared, fullest)
        ]
        return line + "".join(more)
    rows = "its row" if len(thin) == 1 else "their rows"
    return (
        f"{line} {'; '.join(thin)}, against {fullest} for the others,"
        f" so {rows} can still move."
    )


def _reach_bullet(
    by_tool: Mapping[str, list[BuiltRun]], shared: list[str], noun: str = "tool"
) -> str:
    """State how little the overview's runs can prove, from their counts."""
    counts = [
        sum(1 for b in reps if b.run.task == task)
        for reps in by_tool.values()
        for task in shared
    ]
    fewest, most = min(counts), max(counts)
    runs = count_of(most, "run") if fewest == most else f"{fewest} to {most} runs"
    return (
        f"**Reach:** {runs} per task and {noun}, on {count_of(len(shared), 'small task')}"
        " in one Java project. Small differences can be chance, and other projects"
        " may show a different picture."
    )


def _in_short_bullet(notes: list[ToolNote]) -> str:
    """State who wrote the overview texts and when, from the entries' author and date."""
    if not notes:
        return "**In short:** no note is recorded for this version."
    sources = [
        f"the maintainer's reading of {date}"
        if author == MAINTAINER
        else f"written by {code_cell(author)} on {date} from the figures and"
        " read by the maintainer"
        for author, date in sorted({(note.author, note.date) for note in notes})
    ]
    return (
        f"**In short:** {'; '.join(sources)}. The counts cover the runs on these"
        " tasks. Changes are the findings the reviewers recorded, as in the task"
        " tables. The glossary is the project's `ubiquitous-language.md`."
    )


def glance_bullets(
    by_tool: Mapping[str, list[BuiltRun]],
    building: Mapping[str, list[BuiltRun]],
    shared: list[str],
    noun: str = "tool",
) -> list[str]:
    """State what the overview's columns hold and which runs they count."""
    if not shared:
        return [
            f"- **Runs:** no feature or bugfix task has a run on every {noun}, so"
            " **Time** and **Cost** stay empty."
        ]
    return [
        f"- {_passed_bullet(by_tool, shared)}",
        "- **Time:** average of the task averages, with the shortest and longest"
        " run in brackets.",
        "- **Cost:** average of the task averages at list prices, with the"
        " cheapest and dearest run in brackets.",
        f"- {_runs_bullet(building, shared, noun)}",
        f"- {_reach_bullet(building, shared, noun)}",
    ]


def _glance_lines(
    by_tool: Mapping[str, list[BuiltRun]], notes: Iterable[ToolNote]
) -> list[str]:
    """Render a version's overview: one row per tool, then what its columns hold."""
    overview = [note for note in notes if note.task is None]
    building = runs_by_tool(building_runs(b for reps in by_tool.values() for b in reps))
    shared = shared_tasks(building)
    lines = [
        "### At a glance",
        "",
        GLANCE_LEAD,
        "",
        table_row(["Tool", "Models", "Time", "Cost", "In short"]),
        table_rule(5),
        *(
            _glance_row(tool, building.get(tool, []), shared, overview)
            for tool in by_tool
        ),
        "",
    ]
    lines += glance_bullets(by_tool, building, shared)
    return [*lines, f"- {_in_short_bullet(overview)}", ""]


def one_judge(runs: list[Run]) -> bool:
    """Tell whether one judge model scored every run under one rubric."""
    return (
        all(r.judge_median is not None for r in runs)
        and len({(r.judge_model, r.judge_rubric) for r in runs}) == 1
    )


def _judge_bullet(judge: str, runs: Iterable[Run], noun: str = "tool") -> str:
    """Name the judge, and say when the same model wrote changes it scored."""
    own = any(judge in r.models for r in runs if r.tool == TOOL_CLAUDE)
    whose = "Claude Code's changes" if noun == "tool" else "changes it scored here"
    also = f", a Claude model that also wrote {whose}" if own else ""
    return f"**Judge:** {code_cell(judge)}{also}. The run pages hold its reasons."


def judge_lines_by_tool(
    by_tool: Mapping[str, list[BuiltRun]], noun: str = "tool"
) -> list[str]:
    """Render the judge's scores per criterion and tool, or nothing unless one judge scored every run."""
    building = runs_by_tool(building_runs(b for reps in by_tool.values() for b in reps))
    shared = shared_tasks(building)
    runs = [b.run for reps in building.values() for b in reps if b.run.task in shared]
    if not runs or not one_judge(runs):
        return []
    rows = [
        table_row(
            [
                label,
                *(
                    _glance_figure(
                        [
                            [
                                b.run.judge_median[facet]
                                for b in reps
                                if b.run.task == task
                                and b.run.judge_median
                                and facet in b.run.judge_median
                            ]
                            for task in shared
                        ],
                        SCORE_FORM,
                    )
                    for reps in building.values()
                ),
            ]
        )
        for facet, label in _JUDGE_ROWS.items()
    ]
    return [
        JUDGE_HEADING,
        "",
        JUDGE_LEAD.replace("tool", noun),
        "",
        table_row(["", *(ARM_TITLES[tool] for tool in building)]),
        table_rule(1 + len(building)),
        *rows,
        "",
        "- **Scores:** average of the task averages, with the lowest and highest"
        " run in brackets. Each run's score is the median of three readings, which"
        " can differ by a point, so a small gap says little.",
        f"- {_judge_bullet(runs[0].judge_model or UNRECORDED, runs, noun)}",
        "",
    ]


def _judge_cell(runs: list[Run]) -> str:
    """Render the median of the runs' scores, facet by facet."""
    medians = [r.judge_median or {} for r in runs]
    return " · ".join(
        f"{statistics.median(scores):g}"
        if (scores := [m[facet] for m in medians if facet in m])
        else UNRECORDED
        for facet in JUDGE_FACETS
    )


def _mean_cell(values: Sequence[float], form: str = "{:.1f}") -> str:
    """Render the mean of the values, or the unrecorded mark without one."""
    return form.format(statistics.mean(values)) if values else UNRECORDED


def time_cell(minutes: Sequence[float]) -> str:
    """Render the mean time in minutes, one under a minute in seconds."""
    if minutes and statistics.mean(minutes) < 1:
        return f"{statistics.mean(minutes) * SECONDS_PER_MINUTE:.0f} s"
    return _mean_cell(minutes, "{:.0f} min")


def _task_row(tool: str, reps: list[BuiltRun], *, judged: bool) -> str:
    """Render one tool's runs of a task as a table row."""
    runs = [b.run for b in reps]
    outcomes = [r.outcome or ABSENT for r in runs]
    cells = [
        ARM_TITLES[tool],
        ", ".join(rep_link(r) for r in runs),
        _clear_cell(runs),
        outcomes[0] if len(set(outcomes)) == 1 else " · ".join(outcomes),
        _mean_cell(_prices(runs), "${:.2f}") + _self_report_mark(runs),
        time_cell(_minutes(runs)),
        _mean_cell([r.sent_back for r in runs if r.sent_back is not None]),
        _mean_cell([r.review_findings for r in runs if r.review_findings is not None]),
        _mean_cell([len(b.tests) for b in reps if b.patch_read]),
    ]
    return table_row([*cells, _judge_cell(runs)] if judged else cells)


def _task_table(by_tool: Mapping[str, list[BuiltRun]], noun: str = "tool") -> list[str]:
    """Render a task's table: one row per tool, the judge's column where one model scored every run."""
    judged = one_judge([b.run for reps in by_tool.values() for b in reps])
    head = [noun.capitalize(), *_TASK_HEAD, *([JUDGE_HEAD] if judged else [])]
    return [
        table_row(head),
        table_rule(len(head)),
        *(_task_row(tool, reps, judged=judged) for tool, reps in by_tool.items()),
    ]


def _where_cell(built: BuiltRun) -> str:
    """Name the classes a run changed, then the ones it added."""
    sources = built.in_area(java_patch.AREA_CODE)
    parts = [code_cell(c.stem) for c in sources if not c.new and not c.deleted]
    parts += [f"new {code_cell(c.stem)}" for c in sources if c.new]
    parts += [f"deleted {code_cell(c.stem)}" for c in sources if c.deleted]
    return "<br>".join(parts) or ABSENT


def _added_tests_cell(built: BuiltRun) -> str:
    """Count the tests a run added and the classes that hold them."""
    tests = built.tests
    if not tests:
        return "none"
    classes = len({test.class_name for test in tests})
    return f"{len(tests)} in {classes} class{'' if classes == 1 else 'es'}"


def _decision_records(docs: Iterable[FileChange], *, new: bool) -> list[FileChange]:
    """Return the decision records a change adds, or those it amends; their index is none."""
    return [
        c
        for c in docs
        if c.new == new and _DECISION_RECORDS in c.path and c.name != _DECISION_INDEX
    ]


def _docs_cell(built: BuiltRun) -> str:
    """Name each brief with its added lines; decision records collapse to a line per kind."""
    docs = built.in_area(java_patch.AREA_DOCS)
    parts = [
        f"{code_cell(c.name)} +{len(c.added)}"
        for c in docs
        if _DECISION_RECORDS not in c.path
    ]
    for new, kind in ((True, "new"), (False, "amended")):
        records = _decision_records(docs, new=new)
        if records:
            lines = sum(len(c.added) for c in records)
            parts.append(
                f"{count_of(len(records), f'{kind} decision record')} +{lines}"
            )
    return "<br>".join(parts) or "none"


def _grouped_files(paths: Iterable[str]) -> str:
    """Name the files; a directory holding more than a few gives their count."""
    by_directory: dict[str, list[str]] = {}
    for path in paths:
        directory, _slash, name = path.rpartition("/")
        by_directory.setdefault(directory, []).append(name)
    parts: list[str] = []
    for directory, names in sorted(by_directory.items()):
        if len(names) > MAX_NAMED_FILES:
            folder = directory.rsplit("/", 1)[-1]
            parts.append(f"{len(names)} files in {code_cell(f'{folder}/')}")
        else:
            parts += [code_cell(name) for name in sorted(names)]
    return "<br>".join(parts) or "none"


def _extra_cell(built: BuiltRun, others: Iterable[BuiltRun]) -> str:
    """Name the existing production files this run changed and no other tool's run touched."""
    elsewhere = {c.path for other in others for c in other.changes}
    return _grouped_files(
        c.path for c in built.production if not c.new and c.path not in elsewhere
    )


def _built_table(firsts: Mapping[str, BuiltRun]) -> list[str]:
    """Render what each tool's first rep built: tools as columns, facts as rows."""
    builds = list(firsts.values())
    rows = {
        "Where": [_where_cell(b) for b in builds],
        "Tests": [_added_tests_cell(b) for b in builds],
        "Docs": [_docs_cell(b) for b in builds],
        "Extra": [
            _extra_cell(b, (other for other in builds if other is not b))
            for b in builds
        ],
    }
    return [
        "| | " + " | ".join(ARM_TITLES[tool] for tool in firsts) + " |",
        table_rule(len(firsts) + 1),
        *(table_row([f"**{label}**", *cells]) for label, cells in rows.items()),
    ]


def _endpoints(built: BuiltRun) -> set[str]:
    """Return the request mappings the run's added methods carry."""
    return {
        function.mapping
        for change in built.in_area(java_patch.AREA_CODE)
        for function in java_patch.declared_functions(change.hunks)
        if function.mapping
    }


def _new_requirements(docs: Iterable[FileChange]) -> set[str]:
    """Return the requirement ids the briefs gain: named in an added line and in no removed one."""
    changes = list(docs)
    added = " ".join(line for c in changes for line in c.added)
    removed = " ".join(line for c in changes for line in c.removed)
    return set(_REQUIREMENT_ID.findall(added)) - set(_REQUIREMENT_ID.findall(removed))


def _shared_line(runs: list[BuiltRun]) -> str | None:
    """Name what every run of a task shares: mappings, production files, new requirements."""
    endpoints = set.intersection(*(_endpoints(b) for b in runs))
    files = set.intersection(*({c.short for c in b.production} for b in runs))
    requirements = set.intersection(
        *(_new_requirements(b.in_area(java_patch.AREA_DOCS)) for b in runs)
    )
    parts = [code_cell(name) for name in [*sorted(endpoints), *sorted(files)]]
    parts += [f"requirement {code_cell(r)}" for r in sorted(requirements)]
    return f"In every run: {', '.join(parts)}." if parts else None


def _class_names(built: BuiltRun) -> set[str]:
    """Return the classes the run's change touches."""
    return {c.stem for c in built.in_area(java_patch.AREA_CODE)}


def _differing_reps(reps: list[BuiltRun]) -> list[str]:
    """Name each rep whose classes differ from the first rep's, with the difference."""
    base = _class_names(reps[0])
    notes: list[str] = []
    for built in reps[1:]:
        mine = _class_names(built)
        if mine == base:
            continue
        delta = [f"+{code_cell(name)}" for name in sorted(mine - base)]
        delta += [f"−{code_cell(name)}" for name in sorted(base - mine)]  # noqa: RUF001
        notes.append(f"r{built.run.rep} ({' '.join(delta)})")
    return notes


def _differing_reps_line(by_tool: Mapping[str, list[BuiltRun]]) -> str | None:
    """Name, per tool, the reps whose classes differ from its first rep."""
    sentences = [
        f"{ARM_TITLES[tool]}: {', '.join(notes)}."
        for tool, reps in by_tool.items()
        if (notes := _differing_reps(reps))
    ]
    if not sentences:
        return None
    return f"Reps whose classes differ from the first. {' '.join(sentences)}"


def _plus_minus(change: FileChange) -> str:
    """Render a file's added lines, and its removed ones when it has any."""
    minus = f" −{len(change.removed)}" if change.removed else ""  # noqa: RUF001
    return f"+{len(change.added)}{minus}"


def _change_kind(change: FileChange) -> str:
    """Name what a change does to its file."""
    if change.deleted:
        return "deleted"
    return "new" if change.new else "modified"


def _function_cell(change: FileChange) -> str:
    """Name the methods a source file's change declares, then the existing ones it sits in."""
    if change.area != java_patch.AREA_CODE:
        return ""
    labels = []
    for function in java_patch.touched_functions(change):
        label = code_cell(function.name)
        if function.mapping:
            label += f" ({code_cell(function.mapping)})"
        labels.append(label if function.declared else f"in {label}")
    return ", ".join(labels)


def _code_table(files: list[FileChange]) -> list[str]:
    """Render the production files of a change with their functions and mappings."""
    if not files:
        return []
    return [
        table_row(["File", "Change", "Functions and mappings"]),
        table_rule(3),
        *(
            table_row(
                [
                    code_cell(c.short),
                    f"{_change_kind(c)}, {_plus_minus(c)}",
                    _function_cell(c),
                ]
            )
            for c in files
        ),
        "",
    ]


def _doc_gain(change: FileChange) -> str:
    """Name what a brief gained: a new decision record, requirement ids, section headings."""
    parts = ["new decision record"] if _decision_records([change], new=True) else []
    parts += [code_cell(r) for r in sorted(_new_requirements([change]))]
    headings = [line.lstrip("# ") for line in change.added if line.startswith("#")]
    parts += [
        f"section {code_cell(heading)}" for heading in headings[:MAX_NAMED_HEADINGS]
    ]
    return ", ".join(parts)


def _docs_table(docs: list[FileChange]) -> list[str]:
    """Render the briefs of a change with what each gained."""
    if not docs:
        return []
    return [
        table_row(["Doc", "Change", "What was added"]),
        table_rule(3),
        *(
            table_row(
                [
                    code_cell(c.path),
                    f"{'new, ' if c.new else ''}{_plus_minus(c)}",
                    _doc_gain(c),
                ]
            )
            for c in docs
        ),
        "",
    ]


def _diff_fold(title: str, files: list[FileChange]) -> list[str]:
    """Render the files' diff in a fold of its own, linked past the embed bound."""
    if not files:
        return []
    patch = "\n".join(c.text for c in files)
    body = (
        fenced_diff(patch)
        if patch.count("\n") <= EMBED_MAX_LINES and len(patch) <= EMBED_MAX_CHARS
        else ["The diff is too long to show here; the run page links the patch."]
    )
    return html_fold(title, body)


def _tests_fold(tests: list[AddedTest]) -> list[str]:
    """Render the names of the added tests in a fold of its own."""
    if not tests:
        return []
    return html_fold(
        f"Tests added ({len(tests)})",
        [
            f"- {code_cell(f'{test.class_name}.{test.name}')}"
            f"{' (parameterized)' if test.parameterized else ''}"
            for test in tests
        ],
    )


def _unplanned_lines(run: Run) -> list[str]:
    """Name the production files the design step did not name, or nothing."""
    outside = run.scope.outside_triage if run.scope else ()
    names = [path.rsplit("/", 1)[-1] for path in outside if path.startswith("src/main")]
    if not names:
        return []
    listed = ", ".join(code_cell(name) for name in names[:MAX_LISTED_PATHS])
    return [f"Production files the design step did not name: {listed}.", ""]


def _fold_lines(built: BuiltRun) -> list[str]:
    """Render one run's detail in a fold: its files, its briefs, its diffs, its tests."""
    production = built.production
    docs = built.in_area(java_patch.AREA_DOCS)
    tests = built.tests
    summary = (
        f"<b>{ARM_TITLES[built.arm]} r{built.run.rep}</b> —"
        f" {count_of(len(production), 'code file')}"
        f" +{sum(len(c.added) for c in production)}"
        f" · {count_of(len(docs), 'doc')} +{sum(len(c.added) for c in docs)}"
        f" · {count_of(len(tests), 'test')}"
    )
    return html_fold(
        summary,
        [
            *_code_table(production),
            *_docs_table(docs),
            *_diff_fold("Code diff", production),
            *_diff_fold("Docs diff", docs),
            *_tests_fold(tests),
            *_unplanned_lines(built.run),
            f'Full patch: {rep_link(built.run)}, section "Change".',
        ],
    )


def _task_note_lines(notes: Iterable[ToolNote], task: str) -> list[str]:
    """Render the dated notes under one task's table."""
    scoped = sorted((n for n in notes if n.task == task), key=lambda n: n.date)
    lines = [f"- {note.date} — {note_text(note)}" for note in scoped]
    return [*lines, ""] if lines else []


def tools_task_lines(
    runs: list[BuiltRun],
    notes: Iterable[ToolNote] = (),
    *,
    detail: bool,
    noun: str = "tool",
) -> list[str]:
    """Render one task of a version: its table, its notes, what each tool built, the folds."""
    by_tool = runs_by_tool(runs)
    firsts = {tool: reps[0] for tool, reps in by_tool.items()}
    first = runs[0].run
    lines = [
        f"### {scrub(first.task)}",
        "",
        f"{scrub(first.task_title)} ({scrub(first.task_kind)})",
        "",
        *_task_table(by_tool, noun),
        "",
        *_task_note_lines(notes, first.task),
    ]
    if first.task_kind == KIND_REFUSAL:
        return [*lines, REFUSAL_TASK_LINE, ""]
    lines += [
        f"**How each {noun} built it** (first rep)",
        "",
        *_built_table(firsts),
        "",
    ]
    for line in (_shared_line(runs), _differing_reps_line(by_tool)):
        if line:
            lines += [line, ""]
    if detail:
        lines += [line for built in firsts.values() for line in _fold_lines(built)]
    return lines


class PrincipleRow(NamedTuple):
    """One countable test rule: its label, the direction the rule points in, and its rate."""

    label: str
    asks: str
    rate: Callable[[RuleCounts], float | None]
    form: str


def _per(count: int, base: int) -> float | None:
    """Return a rate, or None over an empty base."""
    return count / base if base else None


_PRINCIPLE_ROWS = (
    PrincipleRow(
        "Tests added per run", "no target", lambda c: _per(c.tests, c.runs), "{:.1f}"
    ),
    PrincipleRow(
        "**Test Naming:** names matching `the{Subject}Should{Outcome}`",
        "higher",
        lambda c: _per(c.named_by_pattern, c.tests),
        "{:.0%}",
    ),
    PrincipleRow(
        "**Data naming:** named constants per test",
        "higher",
        lambda c: _per(c.constants, c.tests),
        "{:.1f}",
    ),
    PrincipleRow(
        "**Data naming:** unnamed string values per test",
        "lower",
        lambda c: _per(c.unnamed_values, c.tests),
        "{:.1f}",
    ),
    PrincipleRow(
        "**Data-driven tests:** share of parameterized tests",
        "no target",
        lambda c: _per(c.parameterized, c.tests),
        "{:.0%}",
    ),
    PrincipleRow(
        "**Mocking Policy:** mock set-ups per test",
        "lower",
        lambda c: _per(c.mock_setups, c.tests),
        "{:.1f}",
    ),
    PrincipleRow(
        "**Fluent Assertions:** `assertThat` per test",
        "higher",
        lambda c: _per(c.fluent_assertions, c.tests),
        "{:.1f}",
    ),
    PrincipleRow(
        "**Four-Phase:** phase comments per run",
        "zero",
        lambda c: _per(c.phase_comments, c.runs),
        "{:.1f}",
    ),
)

TaskCounts = dict[tuple[str, str], RuleCounts]


def _rule_counts(by_tool: Mapping[str, list[BuiltRun]]) -> TaskCounts:
    """Sum the rule counts per tool and task, so a task weighs the same whatever its rep count."""
    counts: TaskCounts = {}
    for tool, reps in by_tool.items():
        for built in (b for b in reps if b.patch_read):
            key = (tool, built.run.task)
            counts[key] = counts.get(key, RuleCounts()).plus(
                java_patch.count_test_rules(built.changes)
            )
    return counts


def _principle_cell(row: PrincipleRow, counts: Iterable[RuleCounts]) -> str:
    """Render one rule's rate for one tool: the mean of its per-task rates."""
    rates = [rate for cell in counts if (rate := row.rate(cell)) is not None]
    return row.form.format(statistics.mean(rates)) if rates else ABSENT


def _principles_table(
    tools: list[str], counts: TaskCounts, tasks: Iterable[str]
) -> list[str]:
    """Render the rules as rows and the tools as columns over the named tasks."""
    listed = list(tasks)
    return [
        table_row(["Rule", "Asks for", *(ARM_TITLES[tool] for tool in tools)]),
        table_rule(len(tools) + 2),
        *(
            table_row(
                [
                    row.label,
                    row.asks,
                    *(
                        _principle_cell(
                            row,
                            (counts[tool, t] for t in listed if (tool, t) in counts),
                        )
                        for tool in tools
                    ),
                ]
            )
            for row in _PRINCIPLE_ROWS
        ),
    ]


def _names_outside_pattern(reps: list[BuiltRun]) -> list[str]:
    """List a tool's added tests whose names do not follow the naming pattern, by task and rep."""
    return [
        f"- {code_cell(f'{test.class_name}.{test.name} (r{b.run.rep}, {b.run.task})')}"
        for b in sorted(reps, key=lambda b: (b.run.task, b.run.rep))
        for test in b.tests
        if not java_patch.follows_naming_pattern(test.name)
    ]


def principles_lines(runs: list[BuiltRun], noun: str = "tool") -> list[str]:
    """Render a version's added tests against the fixture's countable testing rules."""
    by_tool = runs_by_tool(building_runs(runs))
    if not by_tool:
        return []
    tools = list(by_tool)
    counts = _rule_counts(by_tool)
    shared = shared_tasks(by_tool)
    lines = [
        PRINCIPLES_HEADING,
        "",
        PRINCIPLES_LEAD.replace("tool", noun),
        "",
        *_principles_table(tools, counts, shared),
        "",
        f"- **Runs:** feature and bugfix runs on the {count_of(len(shared), 'task')}"
        f" every {noun} has run. Each task weighs the same, so a {noun} with more"
        " reps or a larger task does not count more.",
        *(f"- {bullet}" for bullet in _PRINCIPLES_BULLETS),
        "",
    ]
    for task in sorted({task for _tool, task in counts}):
        present = ", ".join(ARM_TITLES[t] for t in tools if (t, task) in counts)
        lines += html_fold(
            f"{html_safe(task)}: the same rules for this task alone ({present})",
            _principles_table(tools, counts, [task]),
        )
    for tool, reps in by_tool.items():
        outside = _names_outside_pattern(reps)
        if outside:
            lines += html_fold(
                f"{ARM_TITLES[tool]}: {count_of(len(outside), 'test name')} outside"
                " the naming school",
                outside,
            )
    return lines


def figure_lines(heading: str, words: str, figure: str, *notes: str) -> list[str]:
    """Render a section that shows one figure, with the notes on how to read it."""
    return [heading, "", f"![{words}]({figure})", "", *notes, *([""] if notes else [])]


def version_opening(runs: list[BuiltRun], notes: tuple[ToolNote, ...]) -> list[str]:
    """Render what a version's tools ran under, and the overview with one row per tool."""
    by_tool = runs_by_tool(runs)
    return [
        f"## {scrub(runs[0].run.version)}",
        "",
        *(
            tool_conditions(tool, [b.run for b in reps])
            for tool, reps in by_tool.items()
        ),
        "",
        *_glance_lines(by_tool, notes),
    ]


def _tools_version_lines(
    runs: list[BuiltRun],
    notes: tuple[ToolNote, ...],
    figures: tuple[str, str, str] | None,
) -> list[str]:
    """Render one compared version: its tools, the overview, a section per task, the testing rules."""
    by_tool = runs_by_tool(runs)
    lines = version_opening(runs, notes)
    if figures:
        lines += figure_lines(
            "### Quality, cost and time, task by task",
            "Score, cost and time of every tool on each task",
            figures[0],
        )
    lines += judge_lines_by_tool(by_tool)
    if figures:
        lines += figure_lines(
            "### The aspects of quality",
            "Score of every tool per criterion and task",
            figures[1],
        )
        lines += figure_lines(
            "### What the judge still finds",
            "Runs of every tool with each defect",
            figures[2],
            *_FINDINGS_BULLETS,
        )
    for task in sorted({b.run.task for b in runs}):
        lines += tools_task_lines(
            [b for b in runs if b.run.task == task], notes, detail=True
        )
    return lines + principles_lines(runs)


_FINDINGS_BULLETS = (
    "- **Finished runs:** the judge reads the change as the run left it, after the"
    " harness's own reviews and corrections.",
    "- **Found:** at least two of the judge's three readings name the defect.",
    "- **Serious:** at least two readings say it would lead the next contributor to a"
    " wrong or a missed change, or a small defect stands in three or more places. The"
    " run's tests can pass either way.",
)


def compared_versions(tagged: Iterable[Run]) -> list[str]:
    """Return every version with a run on another tool than Claude Code, newest first."""
    return sorted(
        {r.version for r in tagged if r.tool != TOOL_CLAUDE},
        key=version_key,
        reverse=True,
    )


def built_runs(
    runs: Iterable[Run], patches: Mapping[str, str] | None = None
) -> list[BuiltRun]:
    """Pair each run with what its recorded patch changed."""
    recorded = patches or {}
    return [BuiltRun(r, patch_changes(recorded.get(r.folder, ""))) for r in runs]


_REP_LINK = re.compile(r"(\[r\d+\]\()(?=runs/)")


def below_the_results(page: str) -> str:
    """Point the rep links of a page one folder below the results at the runs."""
    return _REP_LINK.sub(r"\1../", page)


def render_version_page(
    runs: list[BuiltRun],
    notes: tuple[ToolNote, ...] = (),
    figures: tuple[str, str, str] | None = None,
) -> str:
    """Render the full report of one version: its tools beside each other on every task."""
    version = scrub(runs[0].run.version)
    own = tuple(n for n in notes if n.version == runs[0].run.version)
    lines = [
        f"# Harness {version} by Tool",
        "",
        "The full report of one version. The other versions, the method and how to read"
        " the tables: [`TOOLS.md`](../TOOLS.md).",
        "",
        *_tools_version_lines(runs, own, figures),
    ]
    return below_the_results("\n".join(lines).rstrip("\n") + "\n")
