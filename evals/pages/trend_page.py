"""Render the trend page and its data from the runs of the harness."""

import json
import math
import statistics
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from records import bench_paths
from records.escalations import (
    ESCALATION_CONFIRMED_REPS,
    ambiguous_versions,
    escalation_section,
    has_comparable_pair,
    pin_note,
    provisional_cells,
    settled_moves_check,
    settled_moves_section,
    spend_bound,
    unit_cost,
)
from records.ledger_facts import GRADE_ORDER
from records.operator_notes import (
    Note,
    ToolNote,
    note_text,
    validate_notes,
    validate_tool_notes,
)
from records.run_records import (
    BAR_1_LAST_DAY,
    BAR_FINISHED_PIPELINE,
    COST_GAP_MARK,
    DEV_LABEL_PREFIX,
    JUDGE_FACETS,
    KIND_REFUSAL,
    RECOST_MAX_GAP,
    Run,
    claude_runs,
    version_key,
)
from records.run_scope import ScopeFacts
from records.spend_noise import noise_bullet

from pages.page_text import (
    BRANCH_SAFE,
    DOT_SEGMENT,
    LINK_SAFE,
    MAX_LISTED_PATHS,
    REPO_SLUG,
    SYNTHETIC_MODEL,
    html_safe,
    models_label,
    scrub,
)
from pages.run_page import rep_link
from pages.tools_views import tools_views

DEV_NOTE = (
    "Local pre-release comparison: the dev rows beside the tagged series."
    " Never committed — `dev-*` run folders and this file are gitignored,"
    " and the battery fails if one is ever tracked. `TREND.md` carries the"
    " tagged series only."
)

INTRO = (
    "The bench measures harness versions, not models: each row installs one"
    " version in a fresh SUT clone, runs the pipeline on every task prompt, and"
    " grades the result. Status, oracle and suite are machine-verified — a"
    " held-out oracle plus the project's full test suite; a refusal task"
    " grades by its recorded diff and the suite. Bar 2 adds a finished"
    " pipeline, read from the run's ledger, which can only withhold a pass."
    " Method, quality bar, and measurement tiers:"
    " [README](../README.md)."
)

# One table per task, versions newest first, each concern its own column.
TREND_INTRO = (
    "One table per task, its description under the heading and its frozen"
    " prompt under `../tasks/`. Each row is one measured cell — a version"
    " and its reps, newest version first — so the trend reads straight"
    " down; a version without a row is unmeasured. Spend and wall are"
    " delivery figures: the change grader's share nets out proportionally,"
    " and only when the ledger's `grader-verdict` record backs it — a run"
    " without both stays whole-run. Reps links each rep's run page; the"
    " per-rep figures behind a row — each rep's bar verdict, spend, and"
    " delivery wall — sit in the Recorded runs table at the page foot."
)

_TREND_BULLETS = (
    "- Bar reads `cleared/reps`: how many reps cleared the bar — complete,"
    " held-out oracle all-pass, suite green, pipeline finished. The first"
    " three are machine-verified. The last reads the run's ledger and can"
    " only withhold a pass. A refusal task's section states its own inverted"
    " bar.",
    f"- Runs recorded up to {BAR_1_LAST_DAY} read under bar 1, which cleared a"
    " run without requiring a finished pipeline. Runs after that date read"
    " under bar 2 (Bar versions, below), and each rep's link carries its"
    " date. `(unfinished)` names a bar-2 rep the finished-pipeline condition"
    " refuses.",
    "- Outcome, in a refusal section only, names each rep's fate in Reps"
    " order: `refused` is the inverted bar's pass, `refused*` one without"
    " the advisory consultation record, `implemented` means the diff"
    " touched `src/`; otherwise the terminal status.",
    "- Ckpt fills only when a rep missed a checkpoint: each rep's"
    " checkpoints hit over its ladder, in Reps order (README § Checkpoints)"
    " — context only, never part of the bar. Each figure links the rep's"
    " ladder on its run page.",
    "- Cost/pass is the row's whole agent spend over its clearing reps — a"
    " rep below the bar is charged in, contributing nothing. Without a"
    " clearing rep there is no unit cost (`—`).",
    "- Waste is the below-bar reps' spend: the share of the row's spend"
    " that bought no pass.",
    "- Wall is the median delivery wall of the clearing reps — the grader's"
    " serial hop excluded. Without a clearing rep it medians the wasted"
    " reps.",
    "- Δ is the cost-per-pass move against the row below, the previous"
    " measured version. `(model)` marks a move across a change of the"
    " requested root pin — it carries the model condition as well as the"
    " version's, and the note rule never lists the pair; the Sweep spend"
    " Models column names each row's models. A `!` marks a settled"
    " same-pin move past 30% with no explaining note (Settled moves without"
    " a note, below).",
    "- `(bound)` in the Δ cell marks a move computed from a lower-bound"
    " figure (`>=`); the true move may differ either way.",
    "- `(base)` in the Δ cell marks a move between rows whose reps ran on"
    " different SUT bases: it carries the SUT's drift beside the"
    " version's (README § Epochs).",
    "- `(bar)` in the Δ cell marks a move between rows whose reps read under"
    " different bar versions: it carries the bar change beside the"
    " version's.",
    f"- `{COST_GAP_MARK}` after a rep marks two cost sources apart by more than"
    f" {RECOST_MAX_GAP:.0%}: the tool's self-report and the transcript"
    " accounting. The cell keeps the self-report; the run page states both.",
    "- Burn is the median spend per delivery minute over the clearing reps"
    " ($/min): cost of a clearing rep ≈ wall × burn, so a flat burn means"  # noqa: RUF001
    " the cost moved with the pipeline's length, not its price. A refusal"
    " row shows a dash: it delivers no change, so it has no delivery"
    " minute.",
    "- `>=` marks a lower bound: a rep's spend went unrecorded.",
)

# The `~` bullet renders only on a page that can carry an Escalation check
# for it to point at; it joins the trend bullets last.
_PROVISIONAL_BULLET = (
    "- `~` prefixes a provisional figure: the row is an arm of a tripped"
    " escalation pair (Escalation check, below) still under"
    f" {ESCALATION_CONFIRMED_REPS} reps. An arm sheds the mark at that depth;"
    " a thin row whose deltas stay quiet never carries it."
)

_SWEEP_BULLETS = (
    "- Models lists every model the pipeline actually used; the requested pin"
    " binds only the root agent. The pin renders beside a version only when"
    " the record holds that version under more than one pin.",
    "- Tasks counts the row's measured tasks over the page's task count. The"
    " spend columns price one sweep for budgeting — every task run once,"
    " failures included: each task cell contributes its mean spend per rep,"
    " and the row sums those means. They price runs, not passes; judgment"
    " lives in the per-task tables. A task unmeasured in a row adds nothing,"
    " so a row under the full count prices a partial sweep.",
    "- Grading spend reports the netted share (accounted basis), so Agent"
    " spend plus Grading spend approximates the whole-sweep figure; the run"
    " pages break each run out.",
    "- Judge spend is the optional Tier C measurement cost: each cell's mean"
    " over its judged reps only, summed across tasks like the other columns."
    " `—` means the judge did not run.",
)


def _bar_1(r: Run) -> bool:
    """Tell whether the run reads under bar 1."""
    return r.bar < BAR_FINISHED_PIPELINE


def bar_cell(cell_runs: list[Run], *, provisional: bool = False) -> str:
    """Render the Bar cell: reps cleared over reps run."""
    # The battery's published-figures check reads this cell as two counts,
    # the first under the provisional mark alone, so every per-rep mark sits
    # in the Reps cell (`_reps_cell`).
    n = len(cell_runs)
    cleared = sum(1 for r in cell_runs if r.cleared)
    mark = "~" if provisional else ""
    return f"{mark}{cleared}/{n}"


def cost_cell(cell_runs: list[Run], *, provisional: bool = False) -> str:
    """Render the Cost/pass cell, the same figure the escalation trigger compares."""
    unit = unit_cost(cell_runs)
    if unit is None:
        return "—"
    mark = "~" if provisional else ""
    return f"{mark}{spend_bound(cell_runs)}${unit:.2f}"


def burn_cell(cell_runs: list[Run]) -> str:
    """Render the median spend per delivery minute over the clearing reps."""
    # A refusal delivers no change, so it has no delivery minute: its wall
    # is session start plus one consultation, and a 30-second stall halves
    # the figure. The judge skips refusal runs on the same ground.
    if any(r.task_kind == KIND_REFUSAL for r in cell_runs):
        return "—"
    # A median of per-rep ratios, so one slow rep cannot move the figure
    # through the denominator.
    rates = [
        r.agent_spend / (r.delivery_wall / 60)
        for r in cell_runs
        if r.cleared and r.spend_known and r.delivery_wall
    ]
    return f"${statistics.median(rates):.2f}" if rates else "—"


def _condition_marks(cell_runs: list[Run], prev_runs: list[Run]) -> str:
    """Name the conditions two cells differ on beside the version: the SUT base, the bar."""
    marks = ""
    if {r.epoch for r in cell_runs} != {r.epoch for r in prev_runs}:
        marks += " (base)"
    # The refusal bar is the same under every bar version.
    implementing = [r for r in (*cell_runs, *prev_runs) if r.task_kind != KIND_REFUSAL]
    if implementing and {r.bar for r in cell_runs} != {r.bar for r in prev_runs}:
        marks += " (bar)"
    return marks


def delta_cell(
    cell_runs: list[Run],
    prev_runs: list[Run] | None,
    *,
    flagged: bool = False,
    pin_change: bool = False,
) -> str:
    """Render the cost-per-pass move against the previous measured version's cell."""
    if prev_runs is None:
        return ""
    cur, prev = unit_cost(cell_runs), unit_cost(prev_runs)
    # A cell whose spend went entirely unrecorded compares as zero: the
    # move measures nothing.
    if cur is None or prev is None or cur <= 0 or prev <= 0:
        return "—"
    move = f"{(cur - prev) / prev * 100:+.0f}%"
    marks = _condition_marks(cell_runs, prev_runs)
    if spend_bound(cell_runs) or spend_bound(prev_runs):
        marks += " (bound)"
    if pin_change:
        return f"{move} (model){marks}"
    return (f"{move} !" if flagged else move) + marks


def waste_cell(cell_runs: list[Run]) -> str:
    """Render the below-bar reps' spend, blank when every rep cleared."""
    wasted = [r for r in cell_runs if not r.cleared]
    if not wasted:
        return ""
    return f"{spend_bound(wasted)}${sum(r.agent_spend for r in wasted):.2f}"


def wall_cell(cell_runs: list[Run], *, provisional: bool = False) -> str:
    """Render the median delivery wall of the clearing reps, or of the wasted reps without one."""
    mark = "~" if provisional else ""
    pool = [r for r in cell_runs if r.cleared] or cell_runs
    walls = [r.delivery_wall for r in pool if r.delivery_wall is not None]
    return f"{mark}{statistics.median(walls) / 60:.0f}m" if walls else f"{mark}?m"


def outcome_cell(cell_runs: list[Run]) -> str:
    """Render each rep's fate in Reps order for a refusal section."""

    def fate(r: Run) -> str:
        if r.cleared:
            return "refused" if r.consultations else "refused*"
        if r.status != "complete":
            return scrub(r.status) or "?"
        if r.src_files_changed:
            return "implemented"
        if r.suite_green is False:
            return "suite red"
        return "?"

    return " · ".join(fate(r) for r in cell_runs)


def ckpt_cell(cell_runs: list[Run]) -> str:
    """Render each rep's checkpoints over its ladder, blank when every rep hit them all."""
    # The spread stays visible, never medianed away, so a stopped rep is
    # identifiable from the cell.
    marks = [r.checkpoints() for r in cell_runs]
    if all(hit == total for hit, total in marks):
        return ""
    figures = []
    for r, (hit, total) in zip(cell_runs, marks, strict=True):
        label = f"{hit}/{total}"
        if r.folder and LINK_SAFE.match(r.folder):
            label = f"[{label}]({r.folder}/README.md#checkpoints)"
        figures.append(label)
    return " · ".join(figures)


def rubric_cell(name: str) -> str:
    """Render the rubric as a link into judge/ when a file of exactly that name exists."""
    # Membership is byte-exact against the directory listing: a
    # case-insensitive is_file hit would commit a link that 404s on GitHub.
    on_disk = (
        {p.name for p in bench_paths.JUDGE_DIR.iterdir() if p.is_file()}
        if bench_paths.JUDGE_DIR.is_dir()
        else set()
    )
    if "/" not in name and LINK_SAFE.match(name) and name in on_disk:
        return f"[{name}](../judge/{name})"
    return scrub(name)


def sut_line(runs: list[Run]) -> str:
    """Render where the SUT lives, from the newest manifest on record."""
    latest = max(runs, key=lambda r: r.started)
    repo = scrub(latest.sut_repo)
    branch = scrub(latest.sut_branch)
    if (
        REPO_SLUG.match(repo)
        and BRANCH_SAFE.match(branch)
        and not DOT_SEGMENT.search(f"{repo}/{branch}")
    ):
        line = (
            f"SUT: [`{repo}`](https://github.com/{repo}/tree/{branch}),"
            f" branch `{branch}`"
        )
    else:
        line = f"SUT: `{repo or '?'}`" + (f", branch `{branch}`" if branch else "")
    line += (
        ". A sweep pins the branch head as its base commit;"
        " each run's manifest records the exact SHA."
    )
    bases = len({r.epoch for r in runs})
    if bases > 1:
        line += f" Runs on record span {bases} base commits."
    return line


def _cc_key(value: str) -> tuple[int, ...]:
    """Return the numeric sort key of an executing-tool version's leading token."""
    try:
        return tuple(int(part) for part in value.split(" ", maxsplit=1)[0].split("."))
    except ValueError:
        return ()


def conditions_line(runs: list[Run]) -> str | None:
    """Render the callout for a record spanning tool versions or prep conditions, or None."""
    clauses: list[str] = []
    # Distinct leading tokens, not distinct raw strings: a suffix-only
    # difference is one version. The raw-string tie-break keeps equal-key
    # tokens in one fixed order — set iteration is hash-seed dependent, and
    # a flapping line would fail the derivation gate intermittently.
    cc = sorted(
        {r.cc_version.split(" ")[0] for r in runs if r.cc_version},
        key=lambda token: (_cc_key(token), token),
    )
    if len(cc) > 1:
        clauses.append(
            f"{len(cc)} executing Claude Code versions ({scrub(cc[0])}–{scrub(cc[-1])})"  # noqa: RUF001
        )
    env = {r.env_prep for r in runs}
    if len(env) > 1:
        clauses.append(f"{len(env)} settings-env prep conditions")
    if not clauses:
        return None
    return (
        "Runs on record span "
        + " and ".join(clauses)
        + "; each run's manifest records its own condition."
    )


def notes_header_lines(notes: tuple[Note, ...]) -> list[str]:
    """Render the page-level notes block with the unscoped notes as dated bullets."""
    if not notes:
        return []
    lines = [
        "Notes — dated operator commentary recorded in"
        " [`notes.toml`](notes.toml); a scoped note renders under its task."
        " Figures never come from notes; the run folders stay the ground"
        " truth.",
        "",
    ]
    page = sorted((n for n in notes if n.task is None), key=lambda n: n.date)
    if page:
        lines += [f"- {n.date} — {note_text(n)}" for n in page]
        lines.append("")
    return lines


def task_note_lines(notes: tuple[Note, ...], task: str) -> list[str]:
    """Render the dated bullets under one task's table."""
    scoped = sorted(
        (n for n in notes if n.task == task),
        key=lambda n: (n.date, n.version or ""),
    )
    lines: list[str] = []
    for note in scoped:
        prefix = f"{scrub(note.version)}: " if note.version else ""
        lines.append(f"- {note.date} — {prefix}{note_text(note)}")
    if lines:
        lines.append("")
    return lines


def unmeasured_note(measured: set[str]) -> str | None:
    """Name the tasks defined on disk but absent from the recorded series, or None."""
    if not bench_paths.TASKS_DIR.is_dir():
        return None
    defined = {path.parent.name for path in bench_paths.TASKS_DIR.glob("*/task.toml")}
    missing = sorted(defined - measured)
    if not missing:
        return None
    names = ", ".join(f"`{scrub(name)}`" for name in missing)
    return f"Defined in `../tasks/` but unmeasured in this series: {names}."


def _row_spend(total: float, bound: str = "") -> str:
    """Render a row spend figure, `$?` when a crafted record overflowed the sum."""
    if not math.isfinite(total):
        return "$?"
    return f"{bound}${total:.2f}"


def _arm_label(version: str, pin: str, ambiguous: set[str]) -> str:
    """Render the row label: the version, with its pin only when the version is ambiguous."""
    return scrub(version) + (pin_note(pin) if version in ambiguous else "")


@dataclass(frozen=True, slots=True)
class _Layout:
    """The row and column order every trend table shares."""

    tasks: list[str]
    arms: list[tuple[str, str]]
    ambiguous: set[str]
    thin: set[tuple[str, str, str]]


def _layout(runs: list[Run]) -> _Layout:
    """Derive the shared table layout: tasks sorted, arms newest first, pin ascending."""
    arms = sorted(
        {(run.version, run.model_requested) for run in runs}, key=lambda a: a[1]
    )
    arms.sort(key=lambda a: version_key(a[0]), reverse=True)
    return _Layout(
        tasks=sorted({run.task for run in runs}),
        arms=arms,
        ambiguous=ambiguous_versions(runs),
        thin=provisional_cells(runs),
    )


def _task_rows(
    runs: list[Run], task: str, arms: list[tuple[str, str]]
) -> list[tuple[str, str, list[Run]]]:
    """Return one task's measured (version, pin, reps) rows in arm order."""
    rows = []
    for version, pin in arms:
        cell_runs = sorted(
            (
                run
                for run in runs
                if run.version == version
                and run.model_requested == pin
                and run.task == task
            ),
            key=lambda run: (run.rep, run.started),
        )
        if cell_runs:
            rows.append((version, pin, cell_runs))
    return rows


def _task_description(runs: list[Run], task: str) -> tuple[str, bool]:
    """Return the task's heading description and whether it is a refusal task."""
    latest = max((run for run in runs if run.task == task), key=lambda run: run.started)
    kind = scrub(latest.task_kind) or "?"
    title = scrub(latest.task_title) or "?"
    description = f"{kind}: {title}"
    refusal = latest.task_kind == KIND_REFUSAL
    if refusal:
        description += (
            " — the expected outcome is a refusal: consult and change"
            " nothing. The bar inverts to complete, suite green, no"
            " `src/` change; whether the run consulted stays an advisory"
            " checkpoint, never part of the bar (README § Refusal tasks)."
        )
    return description, refusal


def _trend_lines(
    runs: list[Run], layout: _Layout, notes: tuple[Note, ...] = ()
) -> list[str]:
    """Render one subsection per task: its heading, then its versions newest first."""
    lines: list[str] = []
    tasks, arms, ambiguous, thin = (
        layout.tasks,
        layout.arms,
        layout.ambiguous,
        layout.thin,
    )
    for task in tasks:
        description, refusal = _task_description(runs, task)
        outcome_head = "Outcome | " if refusal else ""
        unexplained = {
            (move.pin, move.later)
            for move in settled_moves_check(runs, notes)[1]
            if move.task == task
        }
        # A clarifying prompt edit keeps the task id, so one section's runs
        # may span fingerprints. The span is called out like the page-level
        # condition spans, never silently mixed; the dated note records what
        # changed, and each run's manifest records its own fingerprint.
        fingerprints = {r.fingerprint for r in runs if r.task == task and r.fingerprint}
        span_lines = (
            [
                f"Runs on record span {len(fingerprints)} task fingerprints;"
                " a dated note records each prompt change, and each run's"
                " manifest records its own.",
                "",
            ]
            if len(fingerprints) > 1
            else []
        )
        lines += [
            f"#### {scrub(task)}",
            "",
            description,
            "",
            *span_lines,
            f"| Version | Reps | Bar | {outcome_head}Ckpt | Cost/pass | Δ | Burn"
            " | Waste | Wall |",
            "|---" * (10 if refusal else 9) + "|",
        ]
        rows = _task_rows(runs, task, arms)
        for n, (version, pin, cell_runs) in enumerate(rows):
            provisional = (pin, version, task) in thin
            # The previous measured version — the row below. Across a pin
            # change the Δ cell carries the caveat; the `!` rule stays within
            # a pin, as the pairing doctrine holds.
            older = rows[n + 1][2] if n + 1 < len(rows) else None
            pin_change = n + 1 < len(rows) and rows[n + 1][1] != pin
            row = [
                _arm_label(version, pin, ambiguous),
                _reps_cell(cell_runs, row_mark=True),
                bar_cell(cell_runs, provisional=provisional),
                *([outcome_cell(cell_runs)] if refusal else []),
                ckpt_cell(cell_runs),
                cost_cell(cell_runs, provisional=provisional),
                delta_cell(
                    cell_runs,
                    older,
                    flagged=(pin, version) in unexplained,
                    pin_change=pin_change,
                ),
                burn_cell(cell_runs),
                waste_cell(cell_runs),
                wall_cell(cell_runs, provisional=provisional),
            ]
            lines.append("| " + " | ".join(row) + " |")
        lines.append("")
        lines += task_note_lines(notes, task)
    return lines


def _rep_mark(r: Run) -> str:
    """Name a rep the trend row lists as stalled or unfinished, or nothing."""
    if r.stalled:
        return " (stalled)"
    return " (unfinished)" if r.unfinished else ""


def _arm_agent_spend(arm_runs: list[Run], tasks: list[str]) -> tuple[str, int]:
    """Return the arm's per-sweep agent spend and the count of tasks it measures."""
    total = 0.0
    bound = ""
    measured = 0
    for task in tasks:
        cell_runs = [r for r in arm_runs if r.task == task]
        if not cell_runs:
            continue
        measured += 1
        if any(not r.spend_known for r in cell_runs):
            bound = ">="
        total += sum(r.agent_spend for r in cell_runs) / len(cell_runs)
    return _row_spend(total, bound), measured


def headline_section(runs: list[Run]) -> list[str]:
    """Render the at-a-glance grid: cost per pass per task down the versions."""
    # The grid carries no sum: a total of per-task figures hides which task
    # moved; the Sweep spend table prices a whole sweep.
    layout = _layout(runs)
    tasks, arms, ambiguous, thin = (
        layout.tasks,
        layout.arms,
        layout.ambiguous,
        layout.thin,
    )
    width = len(tasks) + 1
    lines = [
        "### At a glance",
        "",
        "Cost per pass by task, newest version first — the figure each task"
        " table below carries, read across. `~` is provisional and `>=` a"
        " lower bound as in the tables; an empty cell is an unmeasured task.",
        "",
        "| Version | " + " | ".join(scrub(t) for t in tasks) + " |",
        "|---" * width + "|",
    ]
    for version, pin in arms:
        arm_runs = [
            r for r in runs if r.version == version and r.model_requested == pin
        ]
        cells = []
        for task in tasks:
            cell_runs = [r for r in arm_runs if r.task == task]
            provisional = (pin, version, task) in thin
            cells.append(
                cost_cell(cell_runs, provisional=provisional) if cell_runs else ""
            )
        lines.append(
            "| " + " | ".join([_arm_label(version, pin, ambiguous), *cells]) + " |"
        )
    lines.append("")
    return lines


def _sweep_lines(runs: list[Run], layout: _Layout) -> list[str]:
    """Render the per-version table: resolved models and the sweep spend columns."""
    tasks, arms, ambiguous = layout.tasks, layout.arms, layout.ambiguous
    lines = [
        "| Version | Tasks | Models | Agent spend | Grading spend | Judge spend |",
        "|---" * 6 + "|",
    ]
    for version, pin in arms:
        arm_runs = [
            r for r in runs if r.version == version and r.model_requested == pin
        ]
        resolved = tuple(sorted({m for r in arm_runs for m in r.models}))
        measured = sum(1 for t in tasks if any(r.task == t for r in arm_runs))
        row = [
            _arm_label(version, pin, ambiguous),
            f"{measured}/{len(tasks)}",
            models_label(resolved),
        ]
        # The spend columns are per-sweep figures: each task cell contributes
        # its per-rep mean, so rows with unequal rep depth stay comparable.
        # A rep with unrecorded spend still counts in its cell's denominator,
        # so the row's Agent spend becomes a lower bound (`>=`).
        grading_total = 0.0
        judge_total = 0.0
        judged_any = False
        for task in tasks:
            cell_runs = [r for r in arm_runs if r.task == task]
            if not cell_runs:
                continue
            grading_total += sum(r.grading_spend for r in cell_runs) / len(cell_runs)
            judged_costs = [r.judge_cost for r in cell_runs if r.judge_cost is not None]
            if judged_costs:
                judged_any = True
                judge_total += sum(judged_costs) / len(judged_costs)
        row.append(_arm_agent_spend(arm_runs, tasks)[0])
        row.append(_row_spend(grading_total) if grading_total else "—")
        row.append(_row_spend(judge_total) if judged_any else "—")
        lines.append("| " + " | ".join(row) + " |")
    lines.append("")
    return lines


def table_section(runs: list[Run], notes: tuple[Note, ...] = ()) -> list[str]:
    """Render the trend tables, the sweep spend, the judge medians, the defect probes, and scope coverage."""
    layout = _layout(runs)
    bullets = [*_TREND_BULLETS, *noise_bullet(runs)]
    if has_comparable_pair(runs):
        bullets.append(_PROVISIONAL_BULLET)
    lines: list[str] = ["### Trend by task", "", *bullets, ""]
    lines += _trend_lines(runs, layout, notes)
    lines += ["### Sweep spend", "", *_SWEEP_BULLETS, ""]
    lines += _sweep_lines(runs, layout)
    lines += _judge_section(runs)
    lines += defect_section(runs)
    lines += scope_section(runs)
    return lines


def _judge_section(runs: list[Run]) -> list[str]:
    """Render the advisory judge medians per task and their provenance rows."""
    judged = [run for run in runs if run.judge_median]
    lines: list[str] = []
    if judged:
        lines.append("### Advisory judge medians")
        lines.append("")
        lines.append(
            "Tier C context, never a claim: a blind judge scores each run's"
            " sanitized patch 1–5 per facet, and each score is the median of"  # noqa: RUF001
            " independent samples against the pinned rubric and model. The"
            " scores never enter the quality bar or cost per pass — they exist"
            " to show quality drift the bar cannot see. A multi-rep cell lists"
            " every rep's score in Reps order — the spread stays visible,"
            " never averaged away."
        )
        lines.append("")
        facet_heads = " | ".join(f.replace("_", "-") for f in JUDGE_FACETS)
        judged_rows = sorted(judged, key=lambda r: (r.task, r.started))
        judged_rows.sort(key=lambda r: version_key(r.version), reverse=True)
        # One subsection per judged task, mirroring the trend's per-task
        # split: a task's quality trajectory reads down one short table.
        for task in sorted({r.task for r in judged}):
            lines.append(f"#### {scrub(task)}")
            lines.append("")
            lines.append(f"| Version | Reps | {facet_heads} |")
            lines.append("|---" * (len(JUDGE_FACETS) + 2) + "|")
            cells: dict[str, list[Run]] = {}
            for r in judged_rows:
                if r.task == task:
                    cells.setdefault(scrub(r.version), []).append(r)
            for version, cell_runs in cells.items():
                rep_cell = ", ".join(rep_link(r) for r in cell_runs)
                facet_cells = " | ".join(
                    " · ".join(_facet_score(r, facet) for r in cell_runs)
                    for facet in JUDGE_FACETS
                )
                lines.append(f"| {version} | {rep_cell} | {facet_cells} |")
            lines.append("")
        lines.append(
            "The models behind the judged rows — one row per distinct"
            " provenance: the run's agent models, the pinned judge, the"
            " rubric. A version listed whole shares the row across every"
            " judged rep; a cell judged under two provenances names its"
            " reps, so a rubric or judge change mid-cell stays attributable:"
        )
        lines.append("")
        lines.append("| Judged rows | Agent models | Judge model | Rubric |")
        lines.append("|---" * 4 + "|")
        grouped: dict[tuple[str, str, str], list[Run]] = {}
        for r in judged_rows:
            provenance = (
                models_label(r.models),
                scrub(r.judge_model or "?"),
                rubric_cell(r.judge_rubric or "?"),
            )
            grouped.setdefault(provenance, []).append(r)
        for provenance, members in grouped.items():
            models_cell, judge_model, rubric = provenance
            lines.append(
                f"| {_judged_coverage(members, judged_rows)} | {models_cell}"
                f" | {judge_model} | {rubric} |"
            )
        lines.append("")
    return lines


def defect_section(runs: list[Run]) -> list[str]:
    """Render one named-defect probe table per task that declares a probe."""
    probed = [r for r in runs if r.known_defects is not None]
    if not probed:
        return []
    lines = [
        "### Named-defect probes",
        "",
        "Tier B context, never a claim: each probe is a pattern over the added"
        " lines of the recorded `change.patch`, declared per task in its"
        " `task.toml`, and computed over every run on record. `hit` means the"
        " shipped change carries the named defect; `clear` means it does not."
        " The bar and the cost cells never read it (README § Named-defect"
        " probes).",
        "",
    ]
    # Every rep of a probed task renders, a rep that kept no patch as "—":
    # the cell keeps Reps order and the spread stays visible.
    for task, cells in _task_cells(runs, {r.task for r in probed}):
        ids = sorted(
            {
                pid
                for cell in cells.values()
                for r in cell
                for pid in (r.known_defects or {})
            }
        )
        lines.append(f"#### {scrub(task)}")
        lines.append("")
        lines.append("| Version | Reps | " + " | ".join(scrub(i) for i in ids) + " |")
        lines.append("|---" * (len(ids) + 2) + "|")
        for version, cell_runs in cells.items():
            rep_cell = ", ".join(rep_link(r) for r in cell_runs)
            probe_cells = " | ".join(
                " · ".join(_defect_cell(r, pid) for r in cell_runs) for pid in ids
            )
            lines.append(f"| {version} | {rep_cell} | {probe_cells} |")
        lines.append("")
    return lines


def _task_cells(
    runs: list[Run], tasks: set[str]
) -> list[tuple[str, dict[str, list[Run]]]]:
    """Group every rep of the named tasks by task, then version newest first, reps in start order."""
    rows = sorted(
        (r for r in runs if r.task in tasks), key=lambda r: (r.task, r.started)
    )
    rows.sort(key=lambda r: version_key(r.version), reverse=True)
    grouped: list[tuple[str, dict[str, list[Run]]]] = []
    for task in sorted(tasks):
        cells: dict[str, list[Run]] = {}
        for r in rows:
            if r.task == task:
                cells.setdefault(scrub(r.version), []).append(r)
        grouped.append((task, cells))
    return grouped


def _defect_cell(r: Run, probe_id: str) -> str:
    """Render one rep's result for one probe."""
    hits = r.known_defects or {}
    if probe_id not in hits:
        return "—"
    return "hit" if hits[probe_id] else "clear"


def scope_section(runs: list[Run]) -> list[str]:
    """Render one scope-coverage table per task with a comparable rep on record."""
    scoped = [r for r in runs if r.scope is not None]
    if not scoped:
        return []
    lines = [
        "### Scope coverage",
        "",
        "Tier B context, never a claim: each rep's recorded `change.patch` is"
        " compared with the triage in its ledger. `Outside triage` counts the"
        " files outside `docs/` the patch touches that no `design-block`"
        " names, over all such files. `Required tests` counts the required"
        " test names an added test line carries whole, over the names"
        " required. `Consultations` is the rep's recorded"
        " `consultation-request` count. The run page names the files; the"
        " bar and the cost cells never read it (README § Scope coverage).",
        "",
    ]
    # Every rep of a scoped task renders, a rep without facts as "—": the
    # cell keeps Reps order and the spread stays visible.
    for task, cells in _task_cells(runs, {r.task for r in scoped}):
        lines.append(f"#### {scrub(task)}")
        lines.append("")
        lines.append(
            "| Version | Reps | Outside triage | Required tests | Consultations |"
        )
        lines.append("|---|---|---|---|---|")
        for version, cell_runs in cells.items():
            rep_cell = ", ".join(rep_link(r) for r in cell_runs)
            outside = " · ".join(_outside_cell(r) for r in cell_runs)
            tests = " · ".join(_tests_cell(r) for r in cell_runs)
            consults = " · ".join(
                "—" if r.scope is None else str(r.consultations) for r in cell_runs
            )
            lines.append(
                f"| {version} | {rep_cell} | {outside} | {tests} | {consults} |"
            )
        lines.append("")
    return lines


def _outside_cell(r: Run) -> str:
    """Render one rep's files outside the triage over its files outside docs/, or a dash."""
    if r.scope is None:
        return "—"
    return f"{len(r.scope.outside_triage)}/{r.scope.files}"


def _tests_cell(r: Run) -> str:
    """Render one rep's delivered required tests over the required count, or a dash."""
    if r.scope is None:
        return "—"
    return f"{r.scope.tests_delivered}/{r.scope.tests_required}"


def grader_concordance_section(runs: list[Run]) -> list[str]:
    """Render whether the change grader's verdict tracks the bar or the judge."""
    graded = [r for r in runs if r.grader_verdict]
    if not graded:
        return []
    lines = [
        "### Grader concordance",
        "",
        "Tier B context, never a claim: the change grader's verdict is the"
        " system under test's self-assessment of its own change. The table"
        " asks one question — does a `scrutinize` verdict track the"
        " bar or the advisory judge? Judge quality is a"
        " run's mean over its facet medians; the cell holds the median of"
        " those means across the group's judged runs, `—` when the judge"
        " ran on none or under more than one model or rubric.",
        "",
        "| Verdict | Runs | Bar cleared | Median judge quality |",
        "|---|---|---|---|",
    ]
    rates: list[tuple[str, float]] = []
    verdicts = {r.grader_verdict for r in graded if r.grader_verdict}
    for verdict in sorted(verdicts, key=lambda v: (GRADE_ORDER.get(v, 2), v)):
        group = [r for r in graded if r.grader_verdict == verdict]
        cleared = sum(1 for r in group if r.cleared)
        quality = [
            statistics.mean(r.judge_median.values()) for r in group if r.judge_median
        ]
        # Scores of two judge models or rubrics are no one series.
        judges = {(r.judge_model, r.judge_rubric) for r in group if r.judge_median}
        quality_cell = f"{statistics.median(quality):.1f}" if len(judges) == 1 else "—"
        lines.append(
            f"| {scrub(verdict)} | {len(group)} | {cleared}/{len(group)}"
            f" | {quality_cell} |"
        )
        rates.append((scrub(verdict), 100 * cleared / len(group)))
    lines.append("")
    if len(rates) > 1:
        spread = max(r for _, r in rates) - min(r for _, r in rates)
        lines.append(
            "Bar clearance by verdict: "
            + ", ".join(f"`{v}` {r:.0f}%" for v, r in rates)
            + f" — a {spread:.0f}-point spread. The verdict tracks the bar"
            " only as far as that spread reaches."
        )
        lines.append("")
    return lines


def _judged_coverage(members: list[Run], judged_rows: list[Run]) -> str:
    """Render a provenance row's coverage at the coarsest attributable grain."""
    ids = {id(r) for r in members}
    items: list[str] = []
    done: set[tuple[str, str | None]] = set()
    for r in members:
        version_runs = [v for v in judged_rows if v.version == r.version]
        if all(id(v) in ids for v in version_runs):
            if (r.version, None) not in done:
                done.add((r.version, None))
                items.append(scrub(r.version))
            continue
        if (r.version, r.task) in done:
            continue
        done.add((r.version, r.task))
        label = f"{scrub(r.version)} {scrub(r.task)}"
        cell_runs = [v for v in version_runs if v.task == r.task]
        if all(id(v) in ids for v in cell_runs):
            items.append(label)
        else:
            in_cell = [m for m in members if id(m) in {id(c) for c in cell_runs}]
            reps = ", ".join(rep_link(m) for m in in_cell)
            items.append(f"{label} ({reps})")
    return ", ".join(items)


def _facet_score(r: Run, facet: str) -> str:
    """Render one rep's facet score, dropping the spurious .0 of an even-sample median."""
    median = r.judge_median or {}
    return f"{median[facet]:g}" if facet in median else "?"


def _reps_cell(reps: list[Run], *, row_mark: bool) -> str:
    """Render a row's rep links, with each rep's marks where the caller asks for them."""
    return ", ".join(
        rep_link(r)
        + (COST_GAP_MARK if row_mark and r.cost_gap is not None else "")
        + (_rep_mark(r) if row_mark else "")
        for r in reps
    )


def _roster_verdict(r: Run) -> str:
    """Render one rep's bar verdict for the roster."""
    if r.cleared:
        return "cleared"
    if r.stalled:
        return "wasted (stalled)"
    fate = "unfinished" if r.unfinished else html_safe(r.status)
    return f"wasted ({fate})"


def bar_versions_section(runs: list[Run]) -> list[str]:
    """Render what bar 1 let through: per version, the bar-1 runs naming an unfinished pipeline."""
    earlier = [r for r in runs if _bar_1(r)]
    if not earlier:
        return []
    named = [
        r for r in earlier if r.task_kind != KIND_REFUSAL and r.let_through is not None
    ]
    lines = [
        "### Bar versions",
        "",
        "Each run records the bar version it ran under, and a folder without"
        f" the stamp, started no later than {BAR_1_LAST_DAY}, reads under bar 1."
        " Bar 2 clears an implementing run only"
        " when its pipeline finished (README § Bar versions)."
        f" On record: {len(earlier)} run{'s' if len(earlier) != 1 else ''}"
        f" under bar 1, {len(runs) - len(earlier)} under bar 2."
        f" Of the bar-1 runs, {len(named)} name an unfinished pipeline and"
        f" {sum(1 for r in named if r.cleared)} of those count as cleared."
        " The label is the run's recorded one. Where the record carries no"
        " label, the current completion rule reads the committed ledger.",
        "",
    ]
    if not named:
        return lines
    lines += [
        "| Version | Bar-1 runs | Unfinished | Cleared | Reps |",
        "|---|---|---|---|---|",
    ]
    for version in sorted({r.version for r in named}, key=version_key, reverse=True):
        listed = sorted(
            (r for r in named if r.version == version),
            key=lambda r: (r.task, r.rep, r.started),
        )
        reps = " · ".join(
            f"{scrub(r.task)} {rep_link(r)}: {r.let_through}" for r in listed
        )
        lines.append(
            f"| {scrub(version)}"
            f" | {sum(1 for r in earlier if r.version == version)}"
            f" | {len(listed)} | {sum(1 for r in listed if r.cleared)} | {reps} |"
        )
    lines.append("")
    return lines


def roster_section(runs: list[Run]) -> list[str]:
    """Render the collapsed per-rep table behind every trend cell."""
    plural = "s" if len(runs) != 1 else ""
    lines = [
        "### Recorded runs",
        "",
        "<details>",
        f"<summary>Per-rep detail — {len(runs)} run{plural}, the spread behind"
        " each trend cell</summary>",
        "",
        "Each run folder carries a generated `README.md` presenting the run;"
        " the folder's records are the ground truth. Spend and wall are the"
        " delivery figures the trend cells aggregate. A multi-rep cell lists"
        " every rep's figures in Reps order.",
        "",
        "| Version | Task | Reps | Bar | Spend | Wall |",
        "|---|---|---|---|---|---|",
    ]
    cells = sorted({(r.version, r.task) for r in runs}, key=lambda c: c[1])
    cells.sort(key=lambda c: version_key(c[0]), reverse=True)
    for version, task in cells:
        reps = sorted(
            (r for r in runs if r.version == version and r.task == task),
            key=lambda r: (r.rep, r.started),
        )
        # html_safe, not scrub: these cells sit inside the details
        # block, where a literal `</details>` in a record would close it.
        bars = " · ".join(_roster_verdict(r) for r in reps)
        spends = " · ".join(
            f"${r.agent_spend:.2f}" if r.spend_known else "$?" for r in reps
        )
        walls = " · ".join(
            f"{r.delivery_wall / 60:.0f}m" if r.delivery_wall is not None else "?m"
            for r in reps
        )
        rep_cell = _reps_cell(reps, row_mark=False)
        lines.append(
            f"| {html_safe(version)} | {html_safe(task)} | {rep_cell}"
            f" | {bars} | {spends} | {walls} |"
        )
    lines += ["", "</details>", ""]
    return lines


FIGURE_EMBED = (
    '<p align="center">\n'
    '  <img src="../../docs/images/eval-trend.drawio.png" width="720"'
    ' alt="Five aligned panels across every measured harness version:'
    " cost of a clearing rep per task, median delivery wall, burn rate,"
    " share of reps clearing the bar with the known-defect clear rate dashed"
    " beside it, and blind-judge quality as one line"
    ' per rubric facet">\n'
    "</p>\n\n"
    "*The figure is a dated snapshot the `update-diagrams` skill redraws"
    " at story changes; the tables below are the live series.*"
)


def render(
    runs: list[Run],
    note: str | None = None,
    operator_notes: tuple[Note, ...] = (),
    *,
    include_figure: bool = True,
) -> str:
    """Render the trend page for a series of runs."""
    lines = ["# Harness Eval Trend", "", INTRO, ""]
    if note:
        lines += [note, ""]
    if not runs:
        # Page notes still render — only scoped notes need rows, and
        # validation already rejects a scoped note with no recorded cell.
        lines += ["No runs recorded yet.", ""]
        lines += notes_header_lines(operator_notes)
        return "\n".join(lines)
    lines += [sut_line(runs), ""]
    conditions = conditions_line(runs)
    if conditions:
        lines += [conditions, ""]
    if include_figure:
        lines += [
            "What every recorded run used at list price, on every tool, is in"
            " [`COSTS.md`](COSTS.md).",
            "",
        ]
        # The figure and trend-data.json carry the tagged series only, so
        # the dev page embeds neither — its rows are not in either artifact.
        lines += [FIGURE_EMBED, ""]
        lines += [
            "Machine-readable series: [`trend-data.json`](trend-data.json) —"
            " the same cells as the tables below, regenerated with this page.",
            "",
        ]
    lines += headline_section(runs)
    lines += notes_header_lines(operator_notes)
    note = unmeasured_note({r.task for r in runs})
    if note:
        lines += [note, ""]
    lines += [TREND_INTRO, ""]
    lines += table_section(runs, operator_notes)
    lines += grader_concordance_section(runs)
    lines += escalation_section(runs)
    lines += settled_moves_section(runs, operator_notes)
    lines += bar_versions_section(runs)
    lines += roster_section(runs)
    return "\n".join(lines)


def trend_views(
    runs: list[Run],
    notes: tuple[Note, ...] = (),
    tool_notes: tuple[ToolNote, ...] = (),
    patches: Mapping[str, str] | None = None,
) -> dict[Path, str]:
    """Render the trend views and the tools page: the tagged page and data, plus the dev page when a dev run exists."""
    # A committed row would link folders git never holds, so dev runs stay
    # on the gitignored page; notes validate against the tagged series.
    # The trend compares versions on one tool. A run on another tool is
    # shown on the tools page and enters neither the trend nor its data.
    series = claude_runs(runs)
    tagged = [r for r in series if not r.version.startswith(DEV_LABEL_PREFIX)]
    validate_notes(notes, tagged)
    views = {
        bench_paths.TREND: render(tagged, operator_notes=notes),
        bench_paths.TREND_DATA: trend_data_json(tagged),
    }
    if len(tagged) < len(series):
        views[bench_paths.TREND_DEV] = render(
            series, note=DEV_NOTE, operator_notes=notes, include_figure=False
        )
    released = [r for r in runs if not r.version.startswith(DEV_LABEL_PREFIX)]
    validate_tool_notes(tool_notes, released)
    return views | tools_views(released, tool_notes, patches)


def trend_data_json(tagged: list[Run]) -> str:
    """Render the tagged series as per-rep records, the machine-readable contract of the figure."""
    versions = sorted({r.version for r in tagged}, key=version_key)
    order = {v: i for i, v in enumerate(versions)}
    rows = sorted(
        tagged, key=lambda r: (r.task, order[r.version], r.model_requested, r.rep)
    )
    payload = {
        "spec_version": "0.4.0",
        "versions": versions,
        "reps": [
            {
                "task": r.task,
                "task_kind": r.task_kind,
                "version": r.version,
                "model_pin": r.model_requested,
                "models": sorted(m for m in r.models if m != SYNTHETIC_MODEL),
                "gate_verbs": list(r.gate_verbs),
                "rep": r.rep,
                "cleared": r.cleared,
                "bar": r.bar,
                "agent_spend_usd": round(r.agent_spend, 4),
                "spend_known": r.spend_known,
                "wall_seconds": None if r.wall is None else round(r.wall, 1),
                "delivery_wall_seconds": None
                if r.delivery_wall is None
                else round(r.delivery_wall, 1),
                "judge_facet_medians": r.judge_median,
                "known_defects": r.known_defects,
                "scope": _scope_payload(r.scope),
                "run_folder": r.folder,
            }
            for r in rows
        ],
    }
    return json.dumps(payload, indent=1, sort_keys=True) + "\n"


def _scope_payload(scope: ScopeFacts | None) -> dict[str, object] | None:
    """Return the rep's scope facts as JSON data, or None unrecorded."""
    if scope is None:
        return None
    return {
        "files": scope.files,
        "outside_triage": list(scope.outside_triage[:MAX_LISTED_PATHS]),
        "outside_triage_count": len(scope.outside_triage),
        "tests_required": scope.tests_required,
        "tests_delivered": scope.tests_delivered,
    }
