#!/usr/bin/env python3
"""Print the counts behind a version's "In short" texts, or hold the recorded texts to them.

The texts on the tools page are written by hand (`[[tool_note]]` in
results/notes.toml). The counts come from the recorded runs, the same for
every tool. `--check` refuses a text with a figure that occurs nowhere in its
tool's counts; it cannot tell whether a figure stands beside the right words,
and it does not read the notes on a single task.

Usage: evals/overview_facts.py <version> [--check]
"""

import argparse
import re
import statistics
import sys
from collections.abc import Iterable, Sequence

from pages import tools_page
from pages.tools_page import BuiltRun
from records import bench_paths, operator_notes, run_records
from records.run_records import KIND_REFUSAL, TOOL_TITLES, Run
from run_eval import sanitize_text

BRIEFS = {
    "requirements": "prd.md",
    "design": "system-design.md",
    "glossary": "ubiquitous-language.md",
}
ANNOTATION = re.compile(r"@\w+")
NUMBER = re.compile(r"\d+(?:\.\d+)?")
RATIO = re.compile(r"\d+ of \d+")
RATIO_FORMS = re.compile(r"(\d+)(?: out of | ?/ ?)(\d+)")
# "One" is left out: it is a pronoun as often as a figure.
NUMBER_WORDS = {
    word: str(value)
    for value, word in enumerate(
        [
            "two",
            "three",
            "four",
            "five",
            "six",
            "seven",
            "eight",
            "nine",
            "ten",
            "eleven",
            "twelve",
            "thirteen",
            "fourteen",
            "fifteen",
            "sixteen",
            "seventeen",
            "eighteen",
            "nineteen",
            "twenty",
        ],
        start=2,
    )
}
Facts = dict[str, str]


def _share(hits: Iterable[bool]) -> str:
    """Render how many of the runs a fact holds for."""
    listed = list(hits)
    return f"{sum(listed)} of {len(listed)}"


def _spread(values: Sequence[int]) -> str:
    """Render a mean per run over the range of the single runs."""
    if not values:
        return "unrecorded"
    return f"{statistics.mean(values):.1f} ({min(values)}–{max(values)})"  # noqa: RUF001


def _annotations(built: BuiltRun) -> set[str]:
    """Return the annotations a run's change adds to production classes."""
    return {
        found.group()
        for change in built.in_area("code")
        for line in change.added
        if (found := ANNOTATION.match(line.strip()))
    }


def tool_facts(built: Sequence[BuiltRun]) -> Facts:
    """Count, over one tool's runs, what an overview text may state."""
    facts = {
        "runs": str(len(built)),
        "changes the reviewers asked for, per run": _spread(
            [f for b in built if (f := b.run.review_findings) is not None]
        ),
        "reviews that asked for changes, per run": _spread(
            [s for b in built if (s := b.run.sent_back) is not None]
        ),
        "runs that asked the experts mid-build": _share(
            b.run.consultations > 0 for b in built
        ),
    }
    for label, name in BRIEFS.items():
        facts[f"runs that updated the {label}"] = _share(
            any(change.name == name for change in b.changes) for b in built
        )
    annotations = [_annotations(b) for b in built]
    for name in sorted(set().union(*annotations)):
        facts[f"runs that added {name}"] = _share(name in a for a in annotations)
    for task in sorted({b.run.task for b in built}):
        for b in built:
            if b.run.task == task:
                classes = sorted(c.short for c in b.in_area("code"))
                facts[f"{task} r{b.run.rep}, classes changed"] = ", ".join(classes)
    return facts


def _built(run: Run) -> BuiltRun:
    """Read a run's recorded patch beside its record."""
    patch = bench_paths.RUNS_DIR.parent / run.folder / "change.patch"
    text = patch.read_text(encoding="utf-8") if patch.is_file() else ""
    return BuiltRun(run, tools_page.patch_changes(text))


def version_facts(version: str) -> dict[str, Facts]:
    """Return each tool's counts over the feature and bugfix tasks every tool has run."""
    runs = [
        _built(r)
        for r in run_records.scan_runs()[0]
        if r.version == version and r.task_kind != KIND_REFUSAL
    ]
    by_tool = tools_page.runs_by_tool(runs)
    shared = tools_page.shared_tasks(by_tool)
    return {
        tool: tool_facts([b for b in reps if b.run.task in shared])
        for tool, reps in by_tool.items()
    }


def _in_figures(text: str) -> str:
    """Rewrite spelled-out numbers and the other forms of a ratio as `N of M`."""
    digits = re.sub(r"[A-Za-z]+", lambda m: NUMBER_WORDS.get(m[0].lower(), m[0]), text)
    return RATIO_FORMS.sub(r"\1 of \2", digits)


def unsupported_figures(text: str, facts: Facts) -> list[str]:
    """Return the figures a text states that its tool's counts do not hold."""
    counts = " | ".join(
        v for k, v in facts.items() if not k.endswith("classes changed")
    )
    text = _in_figures(text)
    ratios = [r for r in RATIO.findall(text) if r not in RATIO.findall(counts)]
    known = set(NUMBER.findall(counts))
    rest = RATIO.sub("", text)
    return ratios + [n for n in NUMBER.findall(rest) if n not in known]


def check(version: str, facts: dict[str, Facts]) -> list[str]:
    """Name every overview text of the version that its counts do not support."""
    return [
        f"{TOOL_TITLES[note.tool]}: {', '.join(missing)} not in the counts"
        for note in operator_notes.load_tool_notes()
        if note.version == version and note.task is None and note.tool in facts
        if (missing := unsupported_figures(note.text, facts[note.tool]))
    ]


def main(argv: Sequence[str] | None = None) -> int:
    """Print a version's counts per tool, or check the recorded texts against them."""
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("version", help="a recorded version, e.g. v0.6.5")
    parser.add_argument("--check", action="store_true", help="check the recorded texts")
    args = parser.parse_args(argv)
    facts = version_facts(args.version)
    if not facts:
        print(f"overview_facts: no recorded run of {args.version}", file=sys.stderr)
        return 2
    if args.check:
        problems = check(args.version, facts)
        print("\n".join(problems) or "every figure is in the counts")
        return 1 if problems else 0
    for tool, counts in facts.items():
        print(f"{TOOL_TITLES[tool]}")
        # Class names come from a recorded patch, which an agent wrote.
        lines = (f"  {label}: {value}" for label, value in counts.items())
        print("\n".join(sanitize_text(line) for line in lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
