"""Assemble the tools page and the full report of each version it links."""

from collections.abc import Mapping, Sequence
from pathlib import Path

from records import bench_paths
from records.operator_notes import ToolNote
from records.run_records import TEAM_SIDE, Run, version_key

from pages.tools_figure import tools_drawings
from pages.tools_page import (
    TOOLS_INTRO,
    TOOLS_READING,
    TOOLS_READING_HEADING,
    TOOLS_TITLE,
    built_runs,
    compared_versions,
    figure_lines,
    render_version_page,
    version_opening,
)
from pages.trial_overview import Setup, setups_of
from pages.version_trend import (
    TREND_HEADING,
    VersionSetups,
    render_version_trend,
    trend_notes,
    trend_rows,
    trend_table,
)

# A figure's place in a version's name, in the order of its page.
FIGURES = ("tasks", "quality", "findings")


def _folder() -> Path:
    """Return the folder that holds the reports and every figure."""
    return bench_paths.TOOLS_PAGE.parent / "tools"


def _link(path: Path) -> str:
    """Return how the tools page links a file of the folder."""
    return path.relative_to(bench_paths.TOOLS_PAGE.parent).as_posix()


def version_page_path(version: str) -> Path:
    """Return where a version's full report lives, in a folder of its own beside the tools page."""
    return _folder() / f"{version}.md"


def _figure_paths(version: str) -> tuple[Path, Path, Path]:
    """Return where a version's three figures live."""
    page = version_page_path(version)
    first, second, third = (
        page.with_name(f"{page.stem}-{name}.svg") for name in FIGURES
    )
    return first, second, third


def _trend_path() -> Path:
    """Return where the figure over the versions lives."""
    return _folder() / "trend.svg"


def recorded_tools_views() -> tuple[Path, ...]:
    """Return every tools page and figure on disk, so one no run backs any more is found."""
    versions = sorted(_folder().glob("v[0-9]*"))
    return (
        bench_paths.TOOLS_PAGE,
        _trend_path(),
        *(p for p in versions if p.suffix in (".md", ".svg")),
    )


def _by_version(runs: Sequence[Run], versions: Sequence[str]) -> dict[str, list[Setup]]:
    """Group each version's runs into setups."""
    return {
        v: setups_of((TEAM_SIDE, r) for r in runs if r.version == v) for v in versions
    }


def _trend_lines(setups: VersionSetups, figure: str | None) -> list[str]:
    """Render the section that sets the versions beside each other and links their reports."""
    lines = [TREND_HEADING, ""]
    if figure:
        words = "Score, cost and time of every tool over the versions"
        lines = figure_lines(TREND_HEADING, words, figure)
    return [
        *lines,
        "Each version links to its full report: every task, what each tool built, and the"
        " diffs.",
        "",
        *trend_table(setups, {v: _link(version_page_path(v)) for v in setups}),
        *trend_notes(setups),
    ]


def tools_views(
    tagged: list[Run],
    notes: tuple[ToolNote, ...] = (),
    patches: Mapping[str, str] | None = None,
) -> dict[Path, str]:
    """Render the tools page, each version's report and their figures, or nothing without a run on another tool."""
    # The label names a file, so only a version number has a page.
    versions = [v for v in compared_versions(tagged) if version_key(v)[0] == 0]
    if not versions:
        return {}
    views: dict[Path, str] = {}
    for v in versions:
        runs = [r for r in tagged if r.version == v]
        paths, drawn = _figure_paths(v), tools_drawings(runs)
        first, second, third = (path.name for path in paths)
        views[version_page_path(v)] = render_version_page(
            built_runs(runs, patches),
            notes,
            (first, second, third) if drawn else None,
        )
        views |= zip(paths, drawn or (), strict=False)
    setups = _by_version(tagged, versions)
    trend = trend_rows(setups) if len(versions) > 1 else []
    if trend:
        views[_trend_path()] = render_version_trend(
            "Every tool over the versions", trend
        )
    newest = versions[0]
    report = _link(version_page_path(newest))
    lines = [TOOLS_TITLE, ""]
    for paragraph in TOOLS_INTRO:
        lines += [paragraph, ""]
    lines += _trend_lines(setups, _link(_trend_path()) if trend else None)
    lines += version_opening(
        built_runs([r for r in tagged if r.version == newest], patches),
        tuple(n for n in notes if n.version == newest),
    )
    tasks_figure = _figure_paths(newest)[0]
    if tasks_figure in views:
        lines += figure_lines(
            "### Quality, cost and time, task by task",
            "Score, cost and time of every tool on each task",
            _link(tasks_figure),
        )
    lines += [
        f"The full report of this version: [`{report}`]({report}).",
        "",
        TOOLS_READING_HEADING.replace("###", "##"),
        "",
    ]
    for paragraph in TOOLS_READING:
        lines += [paragraph, ""]
    views[bench_paths.TOOLS_PAGE] = "\n".join(lines).rstrip("\n") + "\n"
    return views
