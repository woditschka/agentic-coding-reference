#!/usr/bin/env python3
"""Regenerate the derived views from the run folders and the operator notes.

The folders are the ground truth; every view is derived and deterministic,
and --check renders without writing and fails on drift from any committed
view. Every rendered string is scrubbed to stay inert in a terminal.
--noise prints the acceptance threshold and the per-task chance ranges.
"""

import datetime
import re
import sys
from collections.abc import Mapping
from pathlib import Path

from pages.costs_page import costs_paths, costs_views
from pages.page_text import scrub
from pages.run_page import (
    TIMING_RECORD,
    RunFolder,
    load_run_folders,
    recorded_patches,
    render_run_pages,
)
from pages.timing_page import record_problems
from pages.trend_page import trend_views
from pages.trial_page import optional_pages, recorded_stage_costs, trial_views
from records import bench_paths
from records.development_costs import load_development_costs
from records.operator_notes import NotesError, load_notes, load_tool_notes
from records.run_records import (
    Run,
    claude_runs,
    scan_every_run,
    unfinished_cell,
    version_key,
)
from records.spend_noise import noise_report
from trials.trial_registry import TRIALS

FIGURE_SOURCE = bench_paths.EVALS.parent / "docs" / "images" / "eval-trend.drawio"


def trial_end_notice(today: datetime.date) -> str | None:
    """Name the trials whose end date has passed, as a nudge."""
    over = [trial.name for trial in TRIALS.values() if today > trial.ends]
    if not over:
        return None
    return f"note: past its end date, so its files leave the tree: {', '.join(over)}"


def figure_freshness_notice(
    runs: list[Run], source: Path = FIGURE_SOURCE
) -> str | None:
    """Compare the figure's stamped version against the latest measured release, as a nudge."""
    tags = {r.version for r in runs if not r.version.startswith("dev-")}
    if not tags:
        return None
    if not source.is_file():
        return (
            "note: eval-trend figure missing"
            f" ({source.name}) — render with evals/render_figure.py"
        )
    stamped = re.search(
        r"snapshot through (v[0-9]+(?:\.[0-9]+)*)",
        source.read_text(encoding="utf-8"),
    )
    if stamped is None:
        return (
            "note: eval-trend figure carries no version stamp — a hand save"
            " may have compressed it; regenerate with evals/render_figure.py"
        )
    latest = scrub(max(tags, key=version_key))
    if stamped.group(1) == latest:
        return f"eval-trend figure current (stamped {latest})"
    return (
        f"note: eval-trend figure is stamped {stamped.group(1)}; latest"
        f" measured version is {latest} — when the story changed, redraw"
        " with evals/render_figure.py (update-diagrams skill)"
    )


def _drifted_views(views: dict[Path, str]) -> list[str]:
    """List every committed view that differs from its fresh render, orphans included."""
    drifted = [
        path.relative_to(bench_paths.EVALS).as_posix()
        for path, text in views.items()
        if (path.read_text(encoding="utf-8") if path.is_file() else "") != text
    ]
    # An orphaned page renders from nothing, so the drift compare would skip
    # it; a TREND-dev.md with no dev run folder behind it is the same orphan.
    drifted += [
        f"{page.relative_to(bench_paths.EVALS).as_posix()} (orphaned)"
        for page in sorted(bench_paths.RUNS_DIR.glob("*/*/README.md"))
        if page not in views
    ]
    drifted += [
        f"{page.relative_to(bench_paths.EVALS).as_posix()} (orphaned)"
        for page in (*optional_pages(), *costs_paths())
        if page not in views and page.is_file()
    ]
    return drifted


def _broken_timing_records(folders: Mapping[Path, RunFolder]) -> list[str]:
    """List every timing record that breaks its schema or differs from its cost record."""
    return sorted(
        f"{out_dir.relative_to(bench_paths.EVALS).as_posix()}/{TIMING_RECORD} ({problem})"
        for out_dir, folder in folders.items()
        if TIMING_RECORD in folder.artifacts
        for problem in record_problems(folder.timing, folder.costs)[:1]
    )


def _write_views(views: dict[Path, str]) -> None:
    """Write every derived view, removing an optional page no run backs."""
    bench_paths.TREND.parent.mkdir(parents=True, exist_ok=True)
    for path, text in views.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    for page in (*optional_pages(), *costs_paths()):
        if page not in views:
            page.unlink(missing_ok=True)


def main(argv: list[str] | None = None) -> int:
    """Regenerate the derived views, or with --check report any drift from them."""
    flags = (argv if argv is not None else sys.argv)[1:]
    if "--noise" in flags:
        print(noise_report(bench_paths.TREND_DATA))
        return 0
    every, unloaded = scan_every_run()
    runs = [r for r in every if r.trial is None]
    for folder in unloaded:
        print(folder.message, file=sys.stderr)
    folders = load_run_folders()
    try:
        views: dict[Path, str] = {
            **trend_views(
                runs, load_notes(), load_tool_notes(), recorded_patches(folders)
            ),
            **trial_views(
                every, recorded_patches(folders), recorded_stage_costs(folders)
            ),
            **costs_views(every, load_development_costs()),
            **render_run_pages(folders),
        }
    except NotesError as error:
        print(error, file=sys.stderr)
        return 1
    if "--check" in flags:
        refused = [
            folder.folder
            for folder in unloaded
            if not (folder.dev or unfinished_cell(folder))
        ]
        if refused:
            print(
                f"run folder(s) the views leave out: {', '.join(refused)}"
                " — repair or remove each before the views can match",
                file=sys.stderr,
            )
            return 1
        drifted = _drifted_views(views) + _broken_timing_records(folders)
        if drifted:
            print(
                f"derived view(s) drifted from the run folders:"
                f" {', '.join(drifted)} — regenerate with evals/summarize.py;"
                " evals/record_timing.py --force writes a timing record again",
                file=sys.stderr,
            )
            return 1
        print(f"{len(views)} derived view(s) match the run folders")
        if ended := trial_end_notice(datetime.datetime.now(datetime.UTC).date()):
            print(ended, file=sys.stderr)
        return 0
    _write_views(views)
    print(views[bench_paths.TREND])
    notice = figure_freshness_notice(claude_runs(runs))
    if notice:
        print(notice, file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
