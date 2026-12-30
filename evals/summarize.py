#!/usr/bin/env python3
"""Regenerate the derived views from the run folders and the operator notes.

The folders are the ground truth; every view is derived and deterministic,
and --check renders without writing and fails on drift from any committed
view. Every rendered string is scrubbed to stay inert in a terminal.
--noise prints the acceptance threshold and the per-task chance ranges.
"""

import datetime
import fnmatch
import functools
import itertools
import json
import math
import random
import re
import statistics
import subprocess
import sys
import tempfile
import tomllib
from collections import Counter
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import NamedTuple

import java_patch
from java_patch import AddedTest, FileChange, RuleCounts
from judge_verdict import FACET_QUESTIONS
from timing_page import record_problems, stored_record, timing_section
from trial import Trial
from trial_registry import TRIALS

EVALS = Path(__file__).resolve().parent
RUNS_DIR = EVALS / "results" / "runs"
TASKS_DIR = EVALS / "tasks"
JUDGE_DIR = EVALS / "judge"
TREND = EVALS / "results" / "TREND.md"
TREND_DEV = EVALS / "results" / "TREND-dev.md"
TOOLS_PAGE = EVALS / "results" / "TOOLS.md"
TREND_DATA = EVALS / "results" / "trend-data.json"
NOTES = EVALS / "results" / "notes.toml"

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

# The escalation rule's confirmation depth: the default single rep plus the
# two re-runs the rule adds. A pair whose cells both reach this depth is
# settled, however the reps landed.
ESCALATION_CONFIRMED_REPS = 3

# The share of the self-reported cost a transcript accounting may sit away
# from it and still describe the same run. The recost verb matches a
# transcript under it, and the views mark a rep whose two sources sit past it.
RECOST_MAX_GAP = 0.10
COST_GAP_MARK = "‡"

# The date of the bar-2 change, the last day a run was recorded under bar 1.
# A run started later holds a bar-1 reading only through a runner that
# predates the stamp, so it reads under the current bar.
BAR_1_LAST_DAY = "2026-11-28"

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

# The refusal task kind, graded by the recorded diff rather than a held-out
# oracle. The constant lives here because run_eval imports this module.
KIND_REFUSAL = "refusal"
# The tool a run folder ran on. A manifest that names none is a Claude Code
# run, and so is a folder name without a tool: the trend's folders keep both.
TOOL_CLAUDE = "claude"
OTHER_TOOLS = ("codex", "vibe")
TOOL_TITLES = {
    TOOL_CLAUDE: "Claude Code",
    "codex": "Codex CLI",
    "vibe": "Mistral Vibe",
}
# The side of a trial page the harness itself stands on, and every heading a
# comparison page gives a run: its tool's, or its side's.
TEAM_SIDE = "team"
ARM_TITLES = {
    **TOOL_TITLES,
    TEAM_SIDE: "Team",
    **{trial.word: trial.word.capitalize() for trial in TRIALS.values()},
}
# How a run ended, read from the router's answer after the session: the
# slice is complete, a recorded halt stands, a limit ended the session, or
# anything else. A run that broke and a run with work owed are both open.
OUTCOME_FINISHED = "finished"
OUTCOME_PAUSED = "paused"
OUTCOME_CUT = "cut"
OUTCOME_OPEN = "open"
OUTCOMES = (OUTCOME_FINISHED, OUTCOME_PAUSED, OUTCOME_CUT, OUTCOME_OPEN)
STATUS_COMPLETE = "complete"
STATUS_TIMEOUT = "timeout"
RULE_FEATURE_COMPLETE = "feature-complete"
# The rule the router names while a recorded halt has no answer.
RULE_HALT_STANDING = "halt-standing"
# The other designed pause: a recorded question waits for the owner's answer.
RULE_HUMAN_CONSULTATION = "human-consultation"

# The result.json schema stamp the runner writes and this reader expects.
RESULT_SCHEMA = 1

# The bar version the runner stamps into result.json as `bar`. Bar 1 clears an
# implementing run on status, oracle, and suite. Bar 2 adds a finished
# pipeline: the runner's completion rule names nothing. A run is read under
# the version it recorded, so a row keeps the reading it was recorded under.
BAR_VERSION = 2
BAR_FINISHED_PIPELINE = 2
# A folder without the stamp was recorded before the stamp existed.
BAR_UNSTAMPED = 1
_START_DAY = re.compile(r"^(\d{4}-\d{2}-\d{2})T")
# The label of a bar-2 run that recorded no ledger, or no completion fact.
NO_PIPELINE_RECORD = "no pipeline record"
# The label of a complete run whose ledger holds records and no build pass,
# with no implementation evidence beside it.
NO_BUILD_RECORD = "no build record"
NEVER_REVIEWED = "built but never reviewed"
UNCONVERGED = "review cycle unconverged: "
# The three order conditions of a ledger that holds a review plan.
UNREPORTED_REVIEW = "planned review unreported: "
LATE_IMPLEMENTATION = "implementation after the last review"
ROUTER_OWES_DISPATCH = "router still names a dispatch"
ROUTE_DISPATCH = "dispatch"
IMPLEMENTER_ROLE = "feature-implementer"
# The completion label is derived from the agent-authored ledger, so its
# rendered length is bounded like the other ledger-derived texts.
MAX_LABEL_CHARS = 160


@dataclass(frozen=True, slots=True)
class LadderFacts:
    """The recorded facts a checkpoint ladder is derived from."""

    kind: str
    status: str
    files_changed: int | None
    src_files_changed: int | None
    suite_green: bool | None
    oracle_tests: dict[str, str]
    consultations: int


def checkpoint_ladder(facts: LadderFacts) -> list[tuple[str, bool]]:
    """Derive the task kind's graded checkpoint ladder, a missing fact reading as not hit."""
    # The refusal ladder's consultation step reads the agent-authored ledger
    # and never enters the bar.
    if facts.kind == KIND_REFUSAL:
        return [
            ("agent complete", facts.status == "complete"),
            ("no src change", facts.src_files_changed == 0),
            ("suite green", facts.suite_green is True),
            ("consultation recorded", facts.consultations > 0),
        ]
    steps = [
        ("agent complete", facts.status == "complete"),
        ("change produced", bool(facts.files_changed)),
        ("suite green", facts.suite_green is True),
    ]
    steps += [
        (name, outcome == "passed")
        for name, outcome in sorted(facts.oracle_tests.items())
    ]
    return steps


# The judge facet roster in render order; the runner and the rubric contract
# test import it from here.
JUDGE_FACETS = tuple(FACET_QUESTIONS)


@dataclass(frozen=True)
class DefectProbe:
    """A named defect a task declares: a pattern over the added lines of its diff, optionally guarded."""

    # The probe is deterministic context over every run on record, never
    # part of the bar.

    id: str
    description: str
    added: re.Pattern[str]
    guard: re.Pattern[str] | None
    # Path prefix the probe reads; "" reads every changed file. A probe over
    # production code names its root so a doc that quotes the pattern never
    # counts.
    files: str = ""


def _probe_from_entry(manifest: Path, entry: object) -> DefectProbe:
    """Parse one `[[defect]]` table, refusing any malformed field by name."""
    if not isinstance(entry, dict):
        raise TypeError(f"{manifest}: [[defect]] entries must be tables")
    probe_id = entry.get("id")
    added = entry.get("added")
    guard = entry.get("guard")
    files = entry.get("files", "")
    if not isinstance(files, str):
        raise TypeError(
            f"{manifest}: [[defect]] {probe_id}: files must be a path prefix"
        )
    if not isinstance(probe_id, str) or not probe_id:
        raise ValueError(f"{manifest}: [[defect]] id must be a non-empty string")
    if not isinstance(added, str) or not added:
        raise ValueError(f"{manifest}: [[defect]] {probe_id}: added must be a regex")
    if guard is not None and not isinstance(guard, str):
        raise TypeError(f"{manifest}: [[defect]] {probe_id}: guard must be a regex")
    try:
        return DefectProbe(
            id=probe_id,
            description=str(entry.get("description", "")),
            added=re.compile(added),
            guard=re.compile(guard) if guard else None,
            files=files,
        )
    except re.error as error:
        raise ValueError(
            f"{manifest}: [[defect]] {probe_id}: invalid regex: {error}"
        ) from None


def load_defect_probes(
    tasks_dir: Path | None = None,
) -> dict[str, tuple[DefectProbe, ...]]:
    """Load each task's declared probes from its task.toml, failing loud on a malformed one."""
    # A missing directory is not memoized: one created later must be read.
    resolved = (tasks_dir or TASKS_DIR).resolve()
    if not resolved.is_dir():
        return {}
    return _read_defect_probes(resolved)


@functools.cache
def _read_defect_probes(tasks_dir: Path) -> dict[str, tuple[DefectProbe, ...]]:
    """Read every task's probes beneath one resolved tasks directory."""
    # A silently dropped probe would read as a clean history.
    probes: dict[str, tuple[DefectProbe, ...]] = {}
    for manifest in sorted(tasks_dir.glob("*/task.toml")):
        raw = tomllib.loads(manifest.read_text(encoding="utf-8"))
        declared = raw.get("defect") or []
        if not isinstance(declared, list):
            raise TypeError(f"{manifest}: [[defect]] must be an array of tables")
        loaded = tuple(_probe_from_entry(manifest, entry) for entry in declared)
        if loaded:
            probes[manifest.parent.name] = loaded
    return probes


def _added_lines_by_file(patch: str) -> dict[str, list[str]]:
    """Return the added lines per changed file, keyed by the `+++ b/` header path."""
    # A `+++ ` line is a header only directly after its `--- ` partner,
    # outside any hunk; inside a hunk an added line beginning `++ ` is content.
    files: dict[str, list[str]] = {}
    current: str | None = None
    after_minus = False
    for line in patch.split("\n"):
        if line.startswith("diff "):
            current = None
            after_minus = False
            continue
        if line.startswith("--- ") and current is None:
            after_minus = True
            continue
        if line.startswith("+++ ") and after_minus:
            after_minus = False
            current = _header_path(line[4:])
            if current is not None:
                files.setdefault(current, [])
            continue
        after_minus = False
        if line.startswith("+") and current is not None:
            files[current].append(line[1:])
    return files


def _under(path: str, prefix: str) -> bool:
    """Tell whether path sits under the directory prefix names, an empty prefix matching every path."""
    if not prefix:
        return True
    root = prefix.rstrip("/")
    return path == root or path.startswith(root + "/")


def defect_hits(patch: str, probes: tuple[DefectProbe, ...]) -> dict[str, bool]:
    """Judge each probe against the recorded diff: an added match with no guard added in the same file."""
    # Only added lines count, so a defect the diff removes or leaves
    # untouched is not the change's; the guard is file-scoped.
    by_file = _added_lines_by_file(patch)
    hits: dict[str, bool] = {}
    for probe in probes:
        hit = False
        for path, lines in by_file.items():
            if not _under(path, probe.files):
                continue
            present = any(probe.added.search(line) for line in lines)
            guarded = probe.guard is not None and any(
                probe.guard.search(line) for line in lines
            )
            if present and not guarded:
                hit = True
                break
        hits[probe.id] = hit
    return hits


# Scope coverage reads two agent-authored surfaces, the ledger's triage and
# the patch. Each is capped so one committed hostile folder cannot stall
# every later render; an input over its cap renders as unrecorded.
MAX_PATCH_BYTES = 1024 * 1024
MAX_TRIAGE_ENTRIES = 500
MAX_TEST_NAMES = 500
MAX_LISTED_PATHS = 100
_DOCS_ROOT = "docs"
_TRIAGE_PATH_FIELDS = ("primary_paths", "supporting_paths")
_DESIGN_AUTHOR = "system-design-expert"
_PRD_AUTHORS = frozenset({"product-requirements-expert", "system-design-expert"})
_GLOB_CHARS = frozenset("*?[")
_WORD = re.compile(r"\w+")
# A test file: a path with `test` in a directory or file name, which covers
# src/test/, *_test.go, *Test.java and *Tests.java without a stack layout.
_TEST_PATH = re.compile(r"test", re.IGNORECASE)


@dataclass(frozen=True, slots=True)
class ScopeFacts:
    """The triage-versus-delivery comparison over one run's recorded ledger and patch."""

    # Tier B context, deterministic over committed records, never part of
    # the bar. A file outside the triage is one no design-block named; a
    # required test name the patch never carries is one the slice's
    # contract named and the change does not, dropped or renamed.

    files: int
    outside_triage: tuple[str, ...]
    tests_required: int
    tests_delivered: int


def _unquoted(name: str) -> str:
    """Return a header path without the quotes git puts around a name with special bytes."""
    if name != '"' and name.startswith('"') and name.endswith('"'):
        inner = name[1:-1]
        try:
            # git writes a special byte as an octal escape of its UTF-8 form
            return (
                inner.encode("latin-1")
                .decode("unicode_escape")
                .encode("latin-1")
                .decode("utf-8")
            )
        except (UnicodeDecodeError, UnicodeEncodeError):
            return inner
    return name


def _header_path(target: str) -> str | None:
    """Return a `---`/`+++` header's path without its `a/` or `b/` prefix, or None for /dev/null."""
    name = _unquoted(target.strip())
    if name == "/dev/null":
        return None
    return name[2:] if name[:2] in ("a/", "b/") else name


def _patch_files(patch: str) -> set[str]:
    """Return every path the patch touches by its header lines: post-image name, pre-image for a deletion."""
    # A pure rename carries no `---`/`+++` pair, only `rename to`; the
    # header forms are read only outside a file's hunks, as the added-line
    # scan reads them, so hunk content never names a phantom file.
    files: set[str] = set()
    minus: str | None = None
    seen_minus = False
    in_hunks = False
    for line in patch.split("\n"):
        if line.startswith("diff "):
            in_hunks = False
            seen_minus = False
            continue
        if in_hunks:
            continue
        if line.startswith("rename to "):
            files.add(_unquoted(line[len("rename to ") :].strip()))
        elif line.startswith("--- "):
            minus = _header_path(line[4:])
            seen_minus = True
            continue
        elif line.startswith("+++ ") and seen_minus:
            path = _header_path(line[4:])
            if path is None:
                path = minus
            if path is not None:
                files.add(path)
            in_hunks = True
        seen_minus = False
    return files


def _triage_entries(records: list[dict[str, object]]) -> tuple[str, ...] | None:
    """Collect the entries every design expert's design-block names, or None when none was recorded."""
    # Every design-block counts, not the latest: a mid-slice record, a fix
    # round or the carry after a requirements consultation, need not repeat
    # the original paths. A superseded re-triage's paths count too, which
    # can only undercount.
    entries: list[str] = []
    seen = False
    for record in records:
        if (
            record.get("type") != "design-block"
            or record.get("author") != _DESIGN_AUTHOR
        ):
            continue
        seen = True
        for key in _TRIAGE_PATH_FIELDS:
            entries += [p for p in _list(record.get(key)) if isinstance(p, str)]
        for pattern in _list(record.get("patterns")):
            ref = pattern.get("ref") if isinstance(pattern, dict) else None
            if isinstance(ref, str):
                entries.append(re.split(r"[:#\s]", ref, maxsplit=1)[0])
    return (
        tuple(dict.fromkeys(e.strip() for e in entries if e.strip())) if seen else None
    )


def _triaged(path: str, entries: tuple[str, ...]) -> bool:
    """Tell whether an entry names the path: as the file, a directory above it, or a glob."""
    return any(
        fnmatch.fnmatchcase(path, entry)
        if _GLOB_CHARS & set(entry)
        else _under(path, entry)
        for entry in entries
    )


def _required_tests(records: list[dict[str, object]]) -> tuple[str, ...]:
    """Unite the latest prd-entry's test names per requirement id, blanks and duplicates dropped."""
    latest: dict[str, list[str]] = {}
    for record in records:
        if (
            record.get("type") != "prd-entry"
            or record.get("author") not in _PRD_AUTHORS
            or not isinstance(record.get("req_id"), str)
        ):
            continue
        latest[str(record.get("req_id"))] = [
            n.strip() for n in _list(record.get("test_names")) if isinstance(n, str)
        ]
    return tuple(dict.fromkeys(n for names in latest.values() for n in names if n))


def _delivered(names: tuple[str, ...], by_file: dict[str, list[str]]) -> int:
    """Count the names an added line of a test file carries whole."""
    # Word tokens are collected once, so an identifier name costs one set
    # lookup; a name with other characters scans the joined text once.
    added = [
        line
        for path, lines in by_file.items()
        if _TEST_PATH.search(path) and not _under(path, _DOCS_ROOT)
        for line in lines
    ]
    tokens = {token for line in added for token in _WORD.findall(line)}
    text = "\n".join(added)
    return sum(
        1
        for name in names
        if (
            name in tokens
            if _WORD.fullmatch(name)
            else re.search(rf"(?<!\w){re.escape(name)}(?!\w)", text) is not None
        )
    )


def scope_facts(records: list[dict[str, object]], patch: str) -> ScopeFacts | None:
    """Compare the recorded patch with the ledger's triage, or None when either input is unusable."""
    entries = _triage_entries(records)
    names = _required_tests(records)
    if (
        entries is None
        or len(patch) > MAX_PATCH_BYTES
        or len(entries) > MAX_TRIAGE_ENTRIES
        or len(names) > MAX_TEST_NAMES
    ):
        return None
    # docs/ is the experts' surface, written on the slice's behalf; every
    # other file counts toward the implementer's scope.
    by_file = _added_lines_by_file(patch)
    files = sorted(p for p in _patch_files(patch) if not _under(p, _DOCS_ROOT))
    return ScopeFacts(
        files=len(files),
        outside_triage=tuple(p for p in files if not _triaged(p, entries)),
        tests_required=len(names),
        tests_delivered=_delivered(names, by_file),
    )


# Control bytes, escape sequences, table syntax, code-span backticks, and
# direction-control, zero-width, or line/paragraph-separator characters have
# no place in a cell — a backtick in agent-influenced content could close
# the span the renderer wraps it in, a bidi override reorders rendered text,
# and U+2028/29 visually split a line mid-string in terminals and on GitHub.
_CELL_UNSAFE = re.compile(
    r"[\x00-\x1f\x7f-\x9f|`\u00ad\u061c\u180e\u200b-\u200f\u2028-\u202e\u2060-\u2069\ufeff]+"
)

# A GitHub owner/name slug and a URL-safe branch name. A run-folder field
# failing the shape renders as plain text, never inside a link target.
_REPO_SLUG = re.compile(r"^[\w.-]+/[\w.-]+\Z")
_BRANCH_SAFE = re.compile(r"^[\w./-]+\Z")
# A `.` or `..` path segment inside a URL normalizes to a different target;
# a repo or branch carrying one renders as plain text, never as a link.
_DOT_SEGMENT = re.compile(r"(?:^|/)\.+(?:/|\Z)")
# A relative link target assembled from on-disk names. Every segment starts
# with a word character — no traversal, no hidden dirs, no scheme, no
# separators beyond `/` — or the name renders as plain text.
_LINK_SAFE = re.compile(r"^\w[\w.-]*(?:/\w[\w.-]*)*\Z")


def finite(value: object) -> float | None:
    """Return a usable number from an agent-influenceable record, or None."""
    # A JSON `true` is not a dollar, and json.loads accepts bare NaN and
    # Infinity, which must not poison arithmetic or abort the corpus render.
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        number = float(value)
    except OverflowError:
        return None
    return number if math.isfinite(number) else None


def scrub(text: str) -> str:
    """Neutralize agent-influenceable bytes before they land in markdown or a terminal."""
    return _CELL_UNSAFE.sub(" ", text).strip()


@dataclass(frozen=True)
class Run:
    """One measured run, loaded from its folder's records."""

    folder: str  # run-folder path relative to results/, "" when unknown
    rep: int
    epoch: str
    sut_repo: str
    sut_branch: str
    version: str
    model_requested: str
    task: str
    task_kind: str
    task_title: str
    started: str
    status: str
    oracle_ok: bool | None
    oracle_tests: dict[str, str]
    suite_green: bool | None
    suite_green_base: bool | None
    files_changed: int | None
    src_files_changed: int | None
    consultations: int
    models: tuple[str, ...]
    cost: float | None
    accounted_cost: float | None
    judge_cost: float | None
    wall: float | None
    judge_median: dict[str, float] | None
    judge_rubric: str | None
    judge_model: str | None
    # The change grader's accounted share, 0.0 when no grader transcript
    # was recorded — the netting below then subtracts nothing.
    grading_spend: float = 0.0
    grading_seconds: float = 0.0
    # The ledger's grader verdict (Tier B, the system under test's
    # self-assessment) — concordance context only, never a claim.
    grader_verdict: str | None = None
    # The run's condition, from the manifest: the executing tool version and
    # the operator-injected settings-env prep lines. The page spans
    # conditions rather than partitioning by them, and calls a span out.
    cc_version: str = ""
    env_prep: tuple[str, ...] = ()
    # Whether prep applied the era contract: the
    # arm ran its version's own era files and entry. A follow-up sweep of
    # such a cell must carry the flag, or its reps land under a different
    # condition than the pair it re-runs.
    era_contract: bool = False
    # The task fingerprint from the manifest. A clarifying prompt edit keeps
    # the task id, so one task's runs may span
    # fingerprints; the task section calls a span out, never silently mixes.
    fingerprint: str = ""
    # The runner-recorded post-session routing decision; None on runs
    # recorded before the field existed.
    route_decision: str | None = None
    # The session completed while the pipeline still owed work — a stall,
    # not a capability failure. Derived at load time (`run_stalled`).
    stalled: bool = False
    # Named-defect probe results over the recorded change.patch (probe id →
    # hit); None when the task declares no probe or the run kept no patch.
    known_defects: dict[str, bool] | None = None
    # Triage-versus-delivery facts over the recorded ledger and patch; None
    # when the run kept no patch or recorded no design-block.
    scope: ScopeFacts | None = None
    # Every gate verb the run's build-pass records name, sorted: what the
    # ledger proves the quality gate ran. It feeds trend-data.json only, so a
    # reading of which checks a version ran stays answerable from the series
    # without a page column.
    gate_verbs: tuple[str, ...] = ()
    # The bar version the run recorded (`bar_version`); a folder without the
    # stamp reads under bar 1.
    bar: int = BAR_UNSTAMPED
    # The runner's completion-rule label (`result.pipeline.incomplete`); None
    # when the rule names nothing.
    incomplete: str | None = None
    # The current completion rule over the folder's committed ledger, kept
    # for a bar-1 run only. It feeds the Bar versions section and no bar.
    ledger_incomplete: str | None = None
    # The tool the run ran on, from the manifest.
    tool: str = TOOL_CLAUDE
    # The trial the run belongs to; None is a run of the harness itself.
    trial: str | None = None
    # The plugin version of a trial's run, which carries a digest of its content.
    trial_build: str = ""
    # Whether that plugin was built from trial files no commit holds.
    trial_dirty: bool = False
    # The trial's own conditions the run did not hold, by record key.
    trial_misses: tuple[str, ...] = ()
    # How the run ended (`run_outcome`): the result's own word where it
    # states one, else the reading of its status and the router's rule.
    # None on a run that recorded no router rule and no limit.
    outcome: str | None = None
    # The tool's own version line, from the manifest.
    tool_version: str = ""
    time_limit: int | None = None
    # The ledger's reviews that sent the work back, by a requested change or
    # a block, and the findings all its reviews list; None without a ledger.
    sent_back: int | None = None
    review_findings: int | None = None

    @property
    def let_through(self) -> str | None:
        """Name the unfinished pipeline of a bar-1 run: its recorded label, else the rule over its ledger."""
        return (
            self.incomplete if self.incomplete is not None else self.ledger_incomplete
        )

    @property
    def cost_gap(self) -> float | None:
        """Return the accounting's distance from the self-reported cost when it is past the bound, or None."""
        # The cell keeps the self-report; the mark only says the two sources
        # price the rep differently.
        if self.cost is None or self.accounted_cost is None or self.cost <= 0:
            return None
        gap = abs(self.accounted_cost - self.cost) / self.cost
        return gap if gap > RECOST_MAX_GAP else None

    @property
    def agent_spend(self) -> float:
        """Return the delivery cost with the change grader's share netted out proportionally."""
        # The self-report and the accounting price the run differently, so a
        # cross-basis subtraction would over-net; the fraction is capped at 1.
        # The CLI self-report is preferred; the accounted figure covers crashes.
        total = self.cost if self.cost is not None else (self.accounted_cost or 0.0)
        if self.grading_spend <= 0 or not self.accounted_cost:
            return total
        fraction = min(self.grading_spend / self.accounted_cost, 1.0)
        return total * (1.0 - fraction)

    @property
    def delivery_wall(self) -> float | None:
        """Return the wall minus the grader's serial terminal hop, or None unrecorded."""
        if self.wall is None:
            return None
        return max(self.wall - self.grading_seconds, 0.0)

    @property
    def spend_known(self) -> bool:
        """Tell whether any cost source recorded a spend for the rep."""
        return self.cost is not None or self.accounted_cost is not None

    @property
    def cleared(self) -> bool:
        """Judge the bar under the run's own bar version, fail-closed on any missing fact."""
        # A red pristine baseline gets no waiver: it makes the bar unreachable
        # and the sweep loudly worthless until the SUT base is fixed. A refusal
        # task's bar reads the recorded diff instead of an oracle.
        if self.task_kind == KIND_REFUSAL:
            return (
                self.status == "complete"
                and self.suite_green is True
                and self.src_files_changed == 0
            )
        return (
            self.status == "complete"
            and self.oracle_ok is True
            and self.suite_green is True
            and not self.unfinished
        )

    @property
    def unfinished(self) -> bool:
        """Tell whether the run's own bar version refuses it for an unfinished pipeline."""
        # Status, oracle and suite are machine-verified. The label reads the
        # agent-authored ledger, so it only ever withholds a pass those facts
        # grant. A bar-1 run keeps its recorded reading, and the refusal bar
        # never reads the label.
        return (
            self.task_kind != KIND_REFUSAL
            and self.bar >= BAR_FINISHED_PIPELINE
            and self.incomplete is not None
        )

    def checkpoints(self) -> tuple[int, int]:
        """Return (hit, total) on the kind's checkpoint ladder."""
        steps = checkpoint_ladder(
            LadderFacts(
                self.task_kind,
                self.status,
                self.files_changed,
                self.src_files_changed,
                self.suite_green,
                self.oracle_tests,
                self.consultations,
            )
        )
        return sum(1 for _name, hit in steps if hit), len(steps)


def _after_bar_1(started: str | None) -> bool:
    """Tell whether a manifest start time falls after the last bar-1 day."""
    # None is a caller with no manifest to consult, which reads the stamp
    # alone. A start time that names no day cannot show a bar-1 recording.
    if started is None:
        return False
    day = _START_DAY.match(started)
    return day is None or day.group(1) > BAR_1_LAST_DAY


def bar_version(result: dict[str, object], started: str | None = None) -> int:
    """Return the bar version a result reads under, from its stamp and its manifest start time."""
    # No recorded folder carries a malformed stamp, so one can only come from
    # a run written since the stamp exists, where the stricter bar is the
    # safe reading. A run started after the last bar-1 day reads under bar 1
    # on no stamp it could carry.
    stamped = "bar" in result
    value = _int_or_none(result["bar"]) if stamped else None
    if _after_bar_1(started):
        if value is not None and value >= BAR_FINISHED_PIPELINE:
            return value
        return BAR_VERSION
    if not stamped:
        return BAR_UNSTAMPED
    return value if value is not None and value >= 1 else BAR_VERSION


def completion_label(
    result: dict[str, object], kind: str, started: str | None = None
) -> str | None:
    """Return the completion-rule label a result records, or None when it names nothing."""
    # Fail-closed: any recorded value but null names an unfinished pipeline,
    # and a value that is no usable text renders as `?`. A complete bar-2 run
    # that recorded no completion fact has not shown a finished pipeline.
    # The refusal bar reads no label.
    if kind == KIND_REFUSAL:
        return None
    pipeline = result.get("pipeline")
    if not isinstance(pipeline, dict) or "incomplete" not in pipeline:
        withheld = (
            bar_version(result, started) >= BAR_FINISHED_PIPELINE
            and result.get("status") == "complete"
        )
        return NO_PIPELINE_RECORD if withheld else None
    value = pipeline["incomplete"]
    if value is None:
        return None
    text = scrub(value)[:MAX_LABEL_CHARS] if isinstance(value, str) else ""
    return text or "?"


@dataclass(frozen=True, slots=True)
class ReviewState:
    """What a ledger shows of a slice: its records, its build, its verdicts, and their order."""

    records: int
    built: bool
    finals: dict[tuple[str, str], str]
    # Whether the ledger holds a review plan. Without one the order
    # conditions say nothing.
    planned: bool = False
    # The (req_id, reviewer) pairs of the latest roster planned after the
    # latest build pass; empty when no plan follows that build.
    roster: tuple[tuple[str, str], ...] = ()
    # Whether a build or an implementer dispatch follows the last review.
    late_implementation: bool = False
    # The (req_id, author) pairs dispatched after the latest build pass with
    # no verdict after that dispatch.
    awaited: frozenset[tuple[str, str]] = frozenset()


def _implementer_start(record: Mapping[str, object]) -> bool:
    """Tell whether a record opens an implementer dispatch, the routine variant included."""
    author = record.get("author")
    return (
        record.get("type") == "dispatch-start"
        and isinstance(author, str)
        and author.startswith(IMPLEMENTER_ROLE)
    )


def review_state(records: Iterable[Mapping[str, object]]) -> ReviewState:
    """Read a ledger's records into the facts the completion rule judges."""
    count = 0
    built = planned = late = False
    finals: dict[tuple[str, str], str] = {}
    roster: tuple[tuple[str, str], ...] = ()
    awaited: set[tuple[str, str]] = set()
    for record in records:
        count += 1
        kind = record.get("type")
        if kind == "build-pass":
            # A new build voids the roster planned for the one before it, and
            # the dispatches still open on it.
            built = late = True
            roster = ()
            awaited.clear()
        elif kind == "build-failure" or _implementer_start(record):
            late = True
        elif kind == "dispatch-start":
            awaited.add((str(record.get("req_id")), str(record.get("author"))))
        elif kind == "review-plan":
            planned = True
            named = record.get("roster")
            # A plan that defers its roster to the planner names nobody.
            if isinstance(named, list):
                req = str(record.get("req_id"))
                roster = tuple((req, a) for a in named if isinstance(a, str))
        elif kind == "review-feedback":
            key = (str(record.get("req_id")), str(record.get("author")))
            finals[key] = str(record.get("verdict"))
            awaited.discard(key)
            late = False
    return ReviewState(count, built, finals, planned, roster, late, frozenset(awaited))


def _review_label(state: ReviewState, *, implemented: bool) -> str | None:
    """Name the missing record, build, review or approval of a ledger, or None."""
    if not state.records:
        return NO_PIPELINE_RECORD
    if not (state.built or implemented):
        return NO_BUILD_RECORD
    if not state.finals:
        return NEVER_REVIEWED
    unconverged = sorted(
        {
            author
            for (_req, author), verdict in state.finals.items()
            if verdict != "approved"
        }
    )
    return UNCONVERGED + ", ".join(unconverged) if unconverged else None


def _order_label(
    state: ReviewState, route_decision: str | None, *, planless: bool
) -> str | None:
    """Name the order condition a ledger fails, or None; one without a review plan is held to it when planless says so."""
    # The conditions read the review plan, and only withhold. A ledger
    # recorded before review plans keeps the reading of the labels above.
    if not (state.planned or planless):
        return None
    # A named reviewer owes a verdict when none is recorded, or when a dispatch
    # after the latest build is unanswered. An earlier approval stands for a
    # reviewer the router did not dispatch again: it re-reviews findings only.
    unreported = sorted(
        {
            author
            for req, author in state.roster
            if (req, author) not in state.finals or (req, author) in state.awaited
        }
    )
    if unreported:
        return UNREPORTED_REVIEW + ", ".join(unreported)
    if state.late_implementation:
        return LATE_IMPLEMENTATION
    return ROUTER_OWES_DISPATCH if route_decision == ROUTE_DISPATCH else None


def unfinished_label(
    state: ReviewState,
    *,
    implemented: bool,
    route_decision: str | None = None,
    planless: bool = False,
) -> str | None:
    """Name what a collected ledger leaves unshown of a finished slice, or None."""
    # planless marks a trial that records no review plan by design; the
    # approval after its last build is owed all the same.
    return _review_label(state, implemented=implemented) or _order_label(
        state, route_decision, planless=planless
    )


def implementation_evidence(result: Mapping[str, object]) -> bool:
    """Tell whether a result records a src change or a passing oracle."""
    diff = result.get("diff")
    oracle = result.get("oracle")
    changed = diff.get("src_files_changed") if isinstance(diff, dict) else None
    passed = oracle.get("oracle_passed") if isinstance(oracle, dict) else None
    return bool(changed) or passed is True


def ledger_completion_label(
    folder: Path, result: dict[str, object], kind: str
) -> str | None:
    """Return the current completion rule's label over a folder's committed ledger."""
    # The derived Bar versions section reads this for a bar-1 run. It changes
    # no folder's bar reading.
    if kind == KIND_REFUSAL or result.get("status") != "complete":
        return None
    if not (folder / "handoff.jsonl").is_file():
        return NO_PIPELINE_RECORD
    label = unfinished_label(
        review_state(ledger_records(folder)),
        implemented=implementation_evidence(result),
        route_decision=_str_or_none(_table(result, "pipeline").get("route_decision")),
    )
    return scrub(label)[:MAX_LABEL_CHARS] if label else None


def _str_or_none(value: object) -> str | None:
    """Return a record's string value, or None for any other type."""
    return value if isinstance(value, str) else None


def _int_or_none(value: object) -> int | None:
    """Return a record's integer value, or None for a bool or any other type."""
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    return None


def _bool_or_none(value: object) -> bool | None:
    """Return a record's boolean value, or None for any other type."""
    return value if isinstance(value, bool) else None


def _table(record: dict[str, object], key: str) -> dict[str, object]:
    """Return the object under key, or {} when it is absent or not an object."""
    value = record.get(key)
    return value if isinstance(value, dict) else {}


def _list(value: object) -> list[object]:
    """Return a record's list value, or [] when it is not a list."""
    return value if isinstance(value, list) else []


def _judge_median(value: object) -> dict[str, float] | None:
    """Return the recorded facet medians as numbers, or None when any is malformed."""
    if not isinstance(value, dict):
        return None
    medians: dict[str, float] = {}
    for facet, score in value.items():
        number = finite(score)
        if number is None:
            return None
        medians[str(facet)] = number
    return medians or None


def _read_json(path: Path) -> dict[str, object] | None:
    """Parse one JSON object file, or None when it is absent, malformed, or not an object."""
    if not path.is_file():
        return None
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, RecursionError):  # deeply nested JSON recurses
        return None
    if isinstance(loaded, dict):
        return loaded
    # A run must never vanish from the trend silently.
    _warn(f"warning: {path.name} is not a JSON object, skipped", path.parent)
    return None


def _folder_grading(folder: Path) -> "tuple[str | None, GradingShare | None]":
    """Return the folder's ledger verdict and the grader share it backs."""
    # A cost row without a backing verdict record does not count as grading.
    verdict = ledger_grader_verdict(folder)
    grading = None
    if verdict:
        grading = grading_figures(_read_json(folder / "agent-costs.json"))
    return verdict, grading


def _known_defects(
    folder: Path, task_id: str, probes_by_task: dict[str, tuple[DefectProbe, ...]]
) -> dict[str, bool] | None:
    """Probe the folder's recorded patch, or None without probes or a patch."""
    patch_path = folder / "change.patch"
    if task_id not in probes_by_task or not patch_path.is_file():
        return None
    return defect_hits(
        patch_path.read_text(encoding="utf-8", errors="replace"),
        probes_by_task[task_id],
    )


def _scope(folder: Path) -> ScopeFacts | None:
    """Compare the folder's recorded patch with its ledger's triage; None without a patch, a design-block, or within the caps."""
    patch_path = folder / "change.patch"
    if not patch_path.is_file() or patch_path.stat().st_size > MAX_PATCH_BYTES:
        return None
    return scope_facts(
        ledger_records(folder),
        patch_path.read_text(encoding="utf-8", errors="replace"),
    )


def _warn(message: str, folder: Path) -> None:
    """Report one loading note on stderr, naming the run folder."""
    rel = folder.relative_to(RUNS_DIR.parent).as_posix()
    print(f"{message}: {rel}", file=sys.stderr)


DEV_LABEL_PREFIX = "dev-"
TAG_KIND = "tag"
NO_RESULT = "no result.json"
_RUN_DAY = r"\d{4}-\d{2}-\d{2}"
# The recorded figures no run can hold below zero: both cost sources, the
# judge's cost, and the wall.
_SPEND_FIELDS: tuple[tuple[str, ...], ...] = (
    ("agent", "total_cost_usd"),
    ("agent", "accounted", "cost"),
    ("quality_judge", "cost_usd"),
    ("wall_seconds",),
)


@dataclass(frozen=True, slots=True)
class Unloaded:
    """One run folder the views leave out, and why."""

    folder: str  # run-folder path relative to results/
    reason: str
    # A dev folder is local and untracked: it is named and never fails the check.
    dev: bool

    @property
    def message(self) -> str:
        """Render the stderr line naming the folder."""
        # A crashed cell leaves a manifest and no result, and reads as a note.
        if self.reason == NO_RESULT:
            return f"note: run folder without result.json, skipped: {self.folder}"
        return f"warning: run folder not loaded ({self.reason}): {self.folder}"


def _field(record: dict[str, object], path: tuple[str, ...]) -> object:
    """Return the value under a key path, or None when a step is absent."""
    value: object = record
    for key in path:
        if not isinstance(value, dict):
            return None
        value = value.get(key)
    return value


def manifest_tool(manifest: Mapping[str, object]) -> str | None:
    """Return the tool a manifest names, Claude Code when it names none, None for an unknown one."""
    tool = manifest.get("tool", TOOL_CLAUDE)
    return tool if isinstance(tool, str) and tool in TOOL_TITLES else None


def manifest_trial(manifest: Mapping[str, object]) -> str | None:
    """Return the trial a manifest names, or None for a run of the harness itself."""
    trial = manifest.get("trial")
    if trial is None:
        return None
    # A malformed block is still no run of the harness: it reads as a trial
    # nobody declared, which the placement check refuses.
    name = trial.get("name") if isinstance(trial, dict) else trial
    return str(name)


def _trial_build(manifest: Mapping[str, object]) -> str:
    """Return the plugin version a trial's run was built as, "" where none is recorded."""
    trial = manifest.get("trial")
    build = trial.get("plugin_version") if isinstance(trial, dict) else None
    return build if isinstance(build, str) else ""


def _trial_refusal(
    manifest: Mapping[str, object], result: Mapping[str, object]
) -> str | None:
    """Name why a folder's trial is not on record as one run's, or None."""
    trial = manifest_trial(manifest)
    if trial is not None and trial not in TRIALS:
        return f"manifest names an unknown trial {scrub(trial)!r}"
    if trial is not None and manifest_tool(manifest) != TOOL_CLAUDE:
        return "a trial run on another tool"
    if result.get("trial") != trial:
        return (
            f"result.json names the trial {scrub(str(result.get('trial')))!r},"
            f" manifest.json {scrub(str(trial))!r}"
        )
    return None


def closing_rule(records: Iterable[Mapping[str, object]]) -> str | None:
    """Return the rule of a ledger's last routing decision, or None without one."""
    rule: str | None = None
    for record in records:
        if record.get("type") == "route-decision":
            rule = _str_or_none(record.get("rule"))
    # Agent-authored, and bound for a table cell.
    return None if rule is None else rule[:MAX_LABEL_CHARS]


class ReviewCounts(NamedTuple):
    """How often a ledger's reviews sent the work back, and the findings they list."""

    sent_back: int
    findings: int


SENT_BACK_VERDICTS = frozenset({"changes_requested", "blocked"})


def review_counts(records: Iterable[Mapping[str, object]]) -> ReviewCounts:
    """Count the reviews that requested changes or blocked, and every review finding."""
    reviews = [r for r in records if r.get("type") == "review-feedback"]
    return ReviewCounts(
        sum(1 for r in reviews if _str_or_none(r.get("verdict")) in SENT_BACK_VERDICTS),
        sum(len(_list(r.get("findings"))) for r in reviews),
    )


def run_outcome(status: str, route_rule: str | None) -> str | None:
    """Name how a run ended, or None when its record cannot tell."""
    # A limit that ended the session outranks the router's answer: the tree
    # and the ledger are as the limit left them.
    if status == STATUS_TIMEOUT:
        return OUTCOME_CUT
    if route_rule is None:
        return None
    if status != STATUS_COMPLETE:
        return OUTCOME_OPEN
    if route_rule == RULE_FEATURE_COMPLETE:
        return OUTCOME_FINISHED
    if route_rule in (RULE_HALT_STANDING, RULE_HUMAN_CONSULTATION):
        return OUTCOME_PAUSED
    return OUTCOME_OPEN


def _placement_refusal(folder: Path, manifest: dict[str, object]) -> str | None:
    """Name why a folder's place disagrees with its manifest, or None."""
    version = _table(manifest, "version")
    label = version.get("label")
    directory = folder.parent.name
    if label != directory:
        return f"manifest label {scrub(str(label))!r} under directory {directory!r}"
    tool = manifest_tool(manifest)
    if tool is None:
        return f"manifest names an unknown tool {scrub(str(manifest.get('tool')))!r}"
    task = _table(manifest, "task").get("id")
    rep = _int_or_none(manifest.get("rep"))
    trial = manifest_trial(manifest)
    infix = "" if tool == TOOL_CLAUDE else f"-{tool}"
    if trial is not None:
        infix = f"-{TRIALS[trial].word}"
    name = rf"{_RUN_DAY}-{re.escape(str(task))}{infix}-r{rep}"
    if not isinstance(task, str) or rep is None or not re.fullmatch(name, folder.name):
        return (
            "folder name is not <date>-<task>[-<tool or trial>]-r<rep> of its manifest"
        )
    if directory.startswith(DEV_LABEL_PREFIX):
        # A run on another tool is recorded for a tagged version alone.
        return None if tool == TOOL_CLAUDE else f"a {tool} run under a dev label"
    return _tag_refusal(directory, version)


def _tag_refusal(directory: str, version: dict[str, object]) -> str | None:
    """Name why a manifest's version does not belong in a tag directory, or None."""
    # A dev folder copied beside the tagged rows keeps its manifest's kind
    # and the version it installed, whatever its label was edited to.
    if version.get("kind") != TAG_KIND:
        return f"version kind {scrub(str(version.get('kind')))!r} in a tag directory"
    if directory.lstrip("v") != version.get("expected_version"):
        return (
            f"label {directory!r} disagrees with the manifest's expected version"
            f" {scrub(str(version.get('expected_version')))!r}"
        )
    return None


def _folder_refusal(
    folder: Path, result: dict[str, object] | None, manifest: dict[str, object] | None
) -> str | None:
    """Name why a run folder does not load, or None when it does."""
    if folder.is_symlink() or folder.parent.is_symlink():
        return "symlinked run folder"
    if not (folder / "result.json").is_file():
        return NO_RESULT
    if result is None:
        return "unreadable result.json"
    if manifest is None:
        return "missing or unreadable manifest.json"
    return (
        _trial_refusal(manifest, result)
        or _placement_refusal(folder, manifest)
        or _figure_refusal(result)
    )


def _figure_refusal(result: dict[str, object]) -> str | None:
    """Name the first recorded spend or wall below zero, or None."""
    for path in _SPEND_FIELDS:
        figure = finite(_field(result, path))
        if figure is not None and figure < 0:
            return f"negative {'.'.join(path)}"
    return None


def _warn_bar_reading(folder: Path, result: dict[str, object], started: str) -> None:
    """Warn when a folder reads under another bar than its record names."""
    read = bar_version(result, started)
    late = f"on a run started after {BAR_1_LAST_DAY}"
    if "bar" not in result:
        cause = f"no bar stamp {late}" if read != BAR_UNSTAMPED else None
    elif _int_or_none(result["bar"]) == read:
        cause = None
    elif bar_version(result) != read:
        cause = f"bar stamp {result['bar']!r} {late}"
    else:
        cause = f"malformed bar stamp {result['bar']!r}"
    if cause:
        _warn(f"warning: {cause}, run reads under bar {read}", folder)


def _run_from_folder(
    folder: Path, probes_by_task: dict[str, tuple[DefectProbe, ...]]
) -> Run | str:
    """Load one run folder's records into a Run, or name why it does not load."""
    result = _read_json(folder / "result.json")
    manifest = _read_json(folder / "manifest.json")
    refusal = _folder_refusal(folder, result, manifest)
    if refusal or result is None or manifest is None:
        return refusal or "unreadable records"
    stamp = result.get("schema")
    if stamp != RESULT_SCHEMA:
        _warn(
            f"warning: result schema {stamp!r} != expected {RESULT_SCHEMA};"
            " fields this reader does not know may go unrendered",
            folder,
        )
    started = _str_or_none(manifest.get("started")) or ""
    _warn_bar_reading(folder, result, started)
    oracle = _table(result, "oracle")
    agent = _table(result, "agent")
    judge = _table(result, "quality_judge")
    diff = _table(result, "diff")
    pipeline = _table(result, "pipeline")
    task = _table(manifest, "task")
    sut = _table(manifest, "sut")
    tests_raw = oracle.get("tests")
    oracle_tests = (
        {str(name): str(outcome) for name, outcome in tests_raw.items()}
        if isinstance(tests_raw, dict)
        else {}
    )
    judge_median = _judge_median(judge.get("median"))
    if judge.get("median") is not None and judge_median is None:
        _warn(
            "warning: malformed judge median, row renders unjudged"
            " while its judge cost still enters Judge spend",
            folder,
        )
    verdict, grading = _folder_grading(folder)
    task_id = str(task.get("id", "unknown"))
    route = _str_or_none(pipeline.get("route_decision"))
    outcome = Outcome(
        kind=str(task.get("kind", "")),
        status=str(result.get("status", "error")),
        oracle_ok=oracle.get("oracle_passed"),
        route=route,
    )
    bar = bar_version(result, started)
    records = ledger_records(folder)
    reviews = review_counts(records)
    stated = result.get("outcome")
    route_rule = _str_or_none(pipeline.get("route_rule"))
    if route_rule is not None:
        route_rule = route_rule[:MAX_LABEL_CHARS]
    return Run(
        folder=folder.relative_to(RUNS_DIR.parent).as_posix(),
        rep=_int_or_none(manifest.get("rep")) or 0,
        epoch=str(sut.get("sha", "unknown")),
        sut_repo=str(sut.get("repo", "")),
        sut_branch=str(sut.get("branch", "")),
        version=str(_table(manifest, "version").get("label", folder.parent.name)),
        model_requested=str(manifest.get("model_requested", "(default)")),
        task=task_id,
        task_kind=outcome.kind,
        task_title=str(task.get("title", "")),
        started=started,
        status=outcome.status,
        oracle_ok=_bool_or_none(oracle.get("oracle_passed")),
        oracle_tests=oracle_tests,
        suite_green=_bool_or_none(oracle.get("suite_green")),
        suite_green_base=_bool_or_none(oracle.get("suite_green_base")),
        files_changed=_int_or_none(diff.get("files_changed")),
        src_files_changed=_int_or_none(diff.get("src_files_changed")),
        consultations=_int_or_none(pipeline.get("consultation_requests")) or 0,
        models=tuple(sorted(str(m) for m in _list(agent.get("models")))),
        cost=finite(agent.get("total_cost_usd")),
        accounted_cost=finite(_table(agent, "accounted").get("cost")),
        judge_cost=finite(judge.get("cost_usd")),
        wall=finite(result.get("wall_seconds")),
        judge_median=judge_median,
        judge_rubric=_str_or_none(judge.get("rubric")),
        judge_model=_str_or_none(judge.get("model")),
        grading_spend=grading.spend if grading else 0.0,
        grading_seconds=grading.seconds if grading else 0.0,
        grader_verdict=verdict,
        cc_version=_str_or_none(manifest.get("cc_version")) or "",
        env_prep=_env_prep(manifest.get("prep")),
        era_contract=_era_contract(manifest.get("prep")),
        fingerprint=_str_or_none(task.get("fingerprint")) or "",
        route_decision=route,
        known_defects=_known_defects(folder, task_id, probes_by_task),
        scope=_scope(folder),
        stalled=run_stalled(outcome, folder),
        gate_verbs=gate_verbs_run(records),
        bar=bar,
        incomplete=completion_label(result, outcome.kind, started),
        ledger_incomplete=ledger_completion_label(folder, result, outcome.kind)
        if bar < BAR_FINISHED_PIPELINE
        else None,
        tool=manifest_tool(manifest) or TOOL_CLAUDE,
        trial=manifest_trial(manifest),
        trial_build=_trial_build(manifest),
        trial_dirty=_table(manifest, "trial").get("dirty") is True,
        trial_misses=tuple(
            key for key, held in _table(result, "trial_checks").items() if held is False
        ),
        outcome=stated
        if isinstance(stated, str) and stated in OUTCOMES
        else run_outcome(outcome.status, route_rule),
        tool_version=_str_or_none(manifest.get("tool_version")) or "",
        time_limit=_int_or_none(manifest.get("timeout_minutes")),
        sent_back=reviews.sent_back if records else None,
        review_findings=reviews.findings if records else None,
    )


def scan_runs() -> tuple[list[Run], list[Unloaded]]:
    """Load every run of the harness on record, and name each folder that does not load."""
    # Every page and every sweep reads through here, so a trial's runs reach
    # none of them.
    runs, unloaded = scan_every_run()
    return [r for r in runs if r.trial is None], unloaded


def scan_every_run() -> tuple[list[Run], list[Unloaded]]:
    """Load every run folder on record, a trial's included, and name each that does not load."""
    # A folder that renders nowhere is named: a silent skip would contradict
    # the every-run-persists rule. A second folder for one (version, pin,
    # task, tool, trial, rep) is a copy, and would count the rep twice.
    if not RUNS_DIR.is_dir():
        return [], []
    probes_by_task = load_defect_probes()
    runs: list[Run] = []
    unloaded: list[Unloaded] = []
    first: dict[tuple[str, str, str, str, str | None, int], str] = {}
    for folder in sorted(RUNS_DIR.glob("*/*")):
        if not (folder.is_dir() or folder.is_symlink()):
            continue
        loaded = _run_from_folder(folder, probes_by_task)
        if isinstance(loaded, Run):
            key = (
                loaded.version,
                loaded.model_requested,
                loaded.task,
                loaded.tool,
                loaded.trial,
                loaded.rep,
            )
            if key not in first:
                first[key] = folder.name
                runs.append(loaded)
                continue
            loaded = f"duplicate of {first[key]}: same version, pin, task, tool, trial and rep"
        unloaded.append(
            Unloaded(
                folder.relative_to(RUNS_DIR.parent).as_posix(),
                loaded,
                dev=folder.parent.name.startswith(DEV_LABEL_PREFIX),
            )
        )
    return runs, unloaded


GIT_TIMEOUT_SECONDS = 30


def _tracked_by_git(folder: Path) -> bool:
    """Tell whether git tracks a file in the folder; an unanswered question counts as tracked."""
    try:
        proc = subprocess.run(
            ["git", "-C", str(folder), "ls-files", "--", "."],
            capture_output=True,
            text=True,
            timeout=GIT_TIMEOUT_SECONDS,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return True
    return proc.returncode != 0 or bool(proc.stdout.strip())


def unfinished_cell(unloaded: Unloaded) -> bool:
    """Tell whether an unloaded folder is a cell that is running or crashed."""
    # The runner writes the manifest first and the result last, and a sweep's
    # folders are committed only when it is recorded. A tracked folder without
    # a result is damage to the record.
    folder = RUNS_DIR.parent / unloaded.folder
    return (
        unloaded.reason == NO_RESULT
        and (folder / "manifest.json").is_file()
        and not _tracked_by_git(folder)
    )


def load_runs() -> list[Run]:
    """Load the Claude Code series on record, naming each unloaded folder on stderr."""
    runs, unloaded = scan_runs()
    for folder in unloaded:
        print(folder.message, file=sys.stderr)
    return claude_runs(runs)


def claude_runs(runs: list[Run]) -> list[Run]:
    """Return the runs on Claude Code, the one tool the trend compares versions on."""
    return [r for r in runs if r.tool == TOOL_CLAUDE]


@dataclass(frozen=True, slots=True)
class Outcome:
    """The recorded outcome facts a stall verdict reads."""

    kind: str
    status: str
    oracle_ok: object
    route: str | None


def run_stalled(outcome: Outcome, folder: Path) -> bool:
    """Tell whether a complete non-refusal run ended with pipeline work still owed."""
    # The runner-recorded route decision is authoritative. Older records
    # read the copied ledger: a non-empty ledger with no implementer terminal
    # record ended before implementation, so a mid-review stall on an old
    # record stays unlabeled rather than guessed.
    if (
        outcome.kind == KIND_REFUSAL
        or outcome.status != "complete"
        or outcome.oracle_ok is True
    ):
        return False
    if outcome.route is not None:
        return outcome.route == "dispatch"
    records = ledger_records(folder)
    if not records:
        return False
    return not any(
        record.get("type") in ("build-pass", "build-failure") for record in records
    )


def _env_prep(prep: object) -> tuple[str, ...]:
    """Return the operator-injected settings-env lines of a manifest's prep array."""
    if not isinstance(prep, list):
        return ()
    return tuple(
        sorted(
            line
            for line in prep
            if isinstance(line, str) and line.startswith("settings.json: env")
        )
    )


def _era_contract(prep: object) -> bool:
    """Tell whether the manifest's prep array records the era contract."""
    return isinstance(prep, list) and any(
        isinstance(line, str) and line.startswith("era contract:") for line in prep
    )


_NOTE_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}\Z")
_NOTE_KEYS = frozenset({"date", "text", "task", "version", "model"})
_TOOL_NOTE_KEYS = frozenset({"date", "version", "tool", "task", "author", "text"})
NOTE_TABLE = "note"
TOOL_NOTE_TABLE = "tool_note"
_NOTES_TABLES = frozenset({NOTE_TABLE, TOOL_NOTE_TABLE})


class NotesError(ValueError):
    """A defect in the hand-authored notes file, phrased for the operator."""


@dataclass(frozen=True)
class Note:
    """One dated operator note, optionally scoped to a task, a cell, or a pin."""

    # task places the note under that task's table; version narrows it to a
    # cell; model narrows its explaining power to one pin's rows. Figures
    # never come from notes.

    date: str
    text: str
    task: str | None = None
    version: str | None = None
    model: str | None = None


@dataclass(frozen=True, slots=True)
class ToolNote:
    """One dated hand-written entry of the tools page, about one tool in one version."""

    # Without a task the text is the tool's overview text in the version's
    # section; with one it is a note under that task's table. Figures never
    # come from notes.

    date: str
    version: str
    tool: str
    author: str
    text: str
    task: str | None = None


def _note_date(value: object, where: str) -> str:
    """Return the note's date as YYYY-MM-DD, refusing a datetime or an impossible day."""
    if type(value) is datetime.date:
        return value.isoformat()
    if isinstance(value, str) and _NOTE_DATE.match(value):
        try:
            datetime.date.fromisoformat(value)
        except ValueError:
            raise NotesError(f"{where} needs a real calendar date") from None
        return value
    raise NotesError(f"{where} needs a calendar date (YYYY-MM-DD)")


def _notes_entries(table: str) -> list[object]:
    """Return one array of tables of the notes file, refusing a key the file does not define."""
    if not NOTES.is_file():
        return []
    try:
        data = tomllib.loads(NOTES.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as error:
        raise NotesError(f"{NOTES.name}: {error}") from error
    unknown = sorted(set(data) - _NOTES_TABLES)
    if unknown:
        raise NotesError(f"{NOTES.name}: unknown top-level keys {unknown}")
    entries = data.get(table, [])
    if not isinstance(entries, list):
        raise NotesError(f"{NOTES.name}: `{table}` must be an array of tables")
    return entries


def load_notes() -> tuple[Note, ...]:
    """Load the operator notes, refusing a malformed entry rather than misplacing prose."""
    return tuple(
        _note_from_entry(entry, f"{NOTES.name}: note {index}")
        for index, entry in enumerate(_notes_entries(NOTE_TABLE), start=1)
    )


def load_tool_notes() -> tuple[ToolNote, ...]:
    """Load the hand-written entries of the tools page, refusing a malformed one."""
    return tuple(
        _tool_note_from_entry(entry, f"{NOTES.name}: tool_note {index}")
        for index, entry in enumerate(_notes_entries(TOOL_NOTE_TABLE), start=1)
    )


def _scope_field(entry: dict[str, object], key: str, where: str) -> str | None:
    """Return one optional string scope of a note, refusing another type."""
    value = entry.get(key)
    if value is not None and not isinstance(value, str):
        raise NotesError(f"{where}: {key} must be a string")
    return value


def _note_from_entry(entry: object, where: str) -> Note:
    """Parse one note table, refusing any malformed field by name."""
    if not isinstance(entry, dict):
        raise NotesError(f"{where} is not a table")
    unknown = sorted(set(entry) - _NOTE_KEYS)
    if unknown:
        raise NotesError(f"{where} has unknown keys {unknown}")
    text = entry.get("text")
    if not isinstance(text, str) or not text.strip():
        raise NotesError(f"{where} needs a non-empty text")
    task = _scope_field(entry, "task", where)
    version = _scope_field(entry, "version", where)
    model = _scope_field(entry, "model", where)
    if version is not None and task is None:
        raise NotesError(f"{where} scopes a version without a task")
    if model is not None and task is None:
        raise NotesError(f"{where} scopes a model without a task")
    return Note(
        date=_note_date(entry.get("date"), where),
        text=text,
        task=task,
        version=version,
        model=model,
    )


def _required_field(entry: dict[str, object], key: str, where: str) -> str:
    """Return one mandatory string field of an entry, refusing its absence or another type."""
    value = entry.get(key)
    if not isinstance(value, str) or not value.strip():
        raise NotesError(f"{where} needs a non-empty {key}")
    return value


def _tool_note_from_entry(entry: object, where: str) -> ToolNote:
    """Parse one tool_note table, refusing any malformed field by name."""
    if not isinstance(entry, dict):
        raise NotesError(f"{where} is not a table")
    unknown = sorted(set(entry) - _TOOL_NOTE_KEYS)
    if unknown:
        raise NotesError(f"{where} has unknown keys {unknown}")
    tool = _required_field(entry, "tool", where)
    if tool not in TOOL_TITLES:
        raise NotesError(
            f"{where} names the unknown tool {tool!r}; the tools are"
            f" {', '.join(TOOL_TITLES)}"
        )
    return ToolNote(
        date=_note_date(entry.get("date"), where),
        version=_required_field(entry, "version", where),
        tool=tool,
        author=_required_field(entry, "author", where),
        text=_required_field(entry, "text", where),
        task=_scope_field(entry, "task", where),
    )


def validate_tool_notes(notes: tuple[ToolNote, ...], runs: list[Run]) -> None:
    """Refuse a tools-page entry the page has no place for."""
    # A version the page leaves out, a tool without a run in it, and a task
    # the tool has not run there each leave the text nowhere to render. A
    # second overview text for one tool and version would replace the first.
    compared = {r.version for r in runs if r.tool != TOOL_CLAUDE}
    on_tool = {(r.version, r.tool) for r in runs}
    cells = {(r.version, r.tool, r.task) for r in runs}
    overviews: set[tuple[str, str]] = set()
    for note in notes:
        about = f"{NOTES.name}: tool_note for {note.tool!r} in {note.version!r}"
        if (note.version, note.tool) not in on_tool:
            raise NotesError(f"{about}: no recorded run of that tool in that version")
        if note.version not in compared:
            raise NotesError(
                f"{about}: the version has no recorded run on another tool than"
                " Claude Code, so the tools page leaves it out"
            )
        if note.task is None:
            if (note.version, note.tool) in overviews:
                raise NotesError(f"{about}: a second entry without a task")
            overviews.add((note.version, note.tool))
        elif (note.version, note.tool, note.task) not in cells:
            raise NotesError(f"{about}: no recorded run of task {note.task!r}")


def validate_notes(notes: tuple[Note, ...], runs: list[Run]) -> None:
    """Refuse a scoped note that names no recorded task, cell, or pin."""
    tasks = {r.task for r in runs}
    cells = {(r.task, r.version) for r in runs}
    pins = {r.model_requested for r in runs}
    for note in notes:
        if note.task is not None and note.task not in tasks:
            raise NotesError(f"{NOTES.name}: no recorded task {note.task!r}")
        if note.version is not None and (note.task, note.version) not in cells:
            raise NotesError(
                f"{NOTES.name}: no recorded cell {note.task!r} / {note.version!r}"
            )
        if note.model is not None and note.model not in pins:
            raise NotesError(f"{NOTES.name}: no recorded pin {note.model!r}")


def version_key(label: str) -> tuple[int, tuple[int, ...] | str]:
    """Return the sort key placing tagged versions numerically before other labels."""
    # isdigit() alone accepts digits int() refuses, such as a superscript.
    if label.startswith("v") and all(
        part.isascii() and part.isdigit() for part in label[1:].split(".")
    ):
        return (0, tuple(int(part) for part in label[1:].split(".")))
    return (1, label)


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


def _spend_bound(cell_runs: list[Run]) -> str:
    """Return the `>=` lower-bound marker when any rep's spend went unrecorded."""
    return ">=" if any(not r.spend_known for r in cell_runs) else ""


def cost_cell(cell_runs: list[Run], *, provisional: bool = False) -> str:
    """Render the Cost/pass cell, the same figure the escalation trigger compares."""
    unit = _unit_cost(cell_runs)
    if unit is None:
        return "—"
    mark = "~" if provisional else ""
    return f"{mark}{_spend_bound(cell_runs)}${unit:.2f}"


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
    cur, prev = _unit_cost(cell_runs), _unit_cost(prev_runs)
    # A cell whose spend went entirely unrecorded compares as zero: the
    # move measures nothing.
    if cur is None or prev is None or cur <= 0 or prev <= 0:
        return "—"
    move = f"{(cur - prev) / prev * 100:+.0f}%"
    marks = _condition_marks(cell_runs, prev_runs)
    if _spend_bound(cell_runs) or _spend_bound(prev_runs):
        marks += " (bound)"
    if pin_change:
        return f"{move} (model){marks}"
    return (f"{move} !" if flagged else move) + marks


def waste_cell(cell_runs: list[Run]) -> str:
    """Render the below-bar reps' spend, blank when every rep cleared."""
    wasted = [r for r in cell_runs if not r.cleared]
    if not wasted:
        return ""
    return f"{_spend_bound(wasted)}${sum(r.agent_spend for r in wasted):.2f}"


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
        if r.folder and _LINK_SAFE.match(r.folder):
            label = f"[{label}]({r.folder}/README.md#checkpoints)"
        figures.append(label)
    return " · ".join(figures)


# A cost-per-pass move past this share of the earlier cell's figure is not
# believed until re-run.
ESCALATION_COST_MOVE = 0.30


@dataclass(frozen=True)
class Escalation:
    """One cell pair tripping the escalation rule, with its follow-up sweep."""

    pin: str
    task: str
    earlier: str
    later: str
    triggers: tuple[str, ...]
    command: str | None
    bar_flip: bool
    unit_cost_lost: bool
    cost_move: float | None


def _severity(candidate: Escalation) -> tuple[int, int, float]:
    """Return the sort key listing candidates most severe first."""
    # A lost unit cost outranks a bar flip, a flip outranks a cost move, a
    # rise outranks a fall, a larger move a smaller.
    tier = 0 if candidate.unit_cost_lost else 1 if candidate.bar_flip else 2
    move = candidate.cost_move if candidate.cost_move is not None else 0.0
    return (tier, 0 if move > 0 else 1, -abs(move))


def _unit_cost(cell_runs: list[Run]) -> float | None:
    """Return the cell's cost per pass, or None without a clearing rep."""
    cleared = sum(1 for r in cell_runs if r.cleared)
    if not cleared:
        return None
    return sum(r.agent_spend for r in cell_runs) / cleared


def _version_spec(label: str) -> str:
    """Return the --version argument reproducing a recorded label."""
    return "dev" if label.startswith("dev-") else label


# The shape a runnable spec, task id, or pin must hold before it renders as
# executable text in a follow-up command; mirrors the runner's label rule.
_SPEC_SAFE = re.compile(r"^[A-Za-z0-9._-]+\Z")


@dataclass(frozen=True, slots=True)
class CellPair:
    """Two adjacent version cells of one task under one pin."""

    pin: str
    task: str
    earlier: str
    later: str
    cell_a: list[Run]
    cell_b: list[Run]

    @property
    def settled(self) -> bool:
        """Tell whether both arms hold the confirmation depth."""
        return min(len(self.cell_a), len(self.cell_b)) >= ESCALATION_CONFIRMED_REPS

    @property
    def touches_dev(self) -> bool:
        """Tell whether either arm is a dev row."""
        return self.earlier.startswith("dev-") or self.later.startswith("dev-")


def _follow_up_command(pair: CellPair, kind: str, *, era_contract: bool) -> str | None:
    """Render the sweep re-running both arms of a tripped pair, or None when none reproduces it."""
    # Two dev rows collapse to one spec; a label, task id, or pin outside the
    # spec shape never renders as executable text. `(default)` is not a flag
    # value and stays implicit.
    spec_a, spec_b = _version_spec(pair.earlier), _version_spec(pair.later)
    if spec_a == spec_b:
        return None
    model = [] if pair.pin == "(default)" else [pair.pin]
    if not all(_SPEC_SAFE.match(part) for part in [spec_a, spec_b, pair.task, *model]):
        return None
    command = (
        f"python3 evals/run_eval.py --version {spec_a} --version {spec_b}"
        f" --task {pair.task} --reps 2"
    )
    if model:
        command += f" --model {pair.pin}"
    if kind != KIND_REFUSAL:
        command += " --judge"
    if era_contract:
        command += " --era-contract"
    return command


def _adjacent_cells(runs: list[Run]) -> Iterator[CellPair]:
    """Yield each task's adjacent version pairs within one pin."""
    # The one pairing both the escalation queue and the settled-moves check
    # walk, so a pair can never fall between them. A task unmeasured on an
    # intervening row pairs its two nearest measured cells.
    for pin in sorted({run.model_requested for run in runs}):
        pin_runs = [run for run in runs if run.model_requested == pin]
        for task in sorted({run.task for run in pin_runs}):
            task_runs = [run for run in pin_runs if run.task == task]
            versions = sorted({run.version for run in task_runs}, key=version_key)
            for earlier, later in itertools.pairwise(versions):
                yield CellPair(
                    pin,
                    task,
                    earlier,
                    later,
                    [run for run in task_runs if run.version == earlier],
                    [run for run in task_runs if run.version == later],
                )


def _priced_move(
    cell_a: list[Run], cell_b: list[Run]
) -> tuple[float, float, float] | None:
    """Return the pair's over-threshold cost move, or None when it stays under."""
    # A cell whose spend went entirely unrecorded compares as zero and is
    # excluded; the figure measures nothing.
    cost_a, cost_b = _unit_cost(cell_a), _unit_cost(cell_b)
    if cost_a is None or cost_b is None or cost_a <= 0 or cost_b <= 0:
        return None
    move = (cost_b - cost_a) / cost_a
    if abs(move) <= ESCALATION_COST_MOVE:
        return None
    return cost_a, cost_b, move


def escalation_candidates(runs: list[Run]) -> list[Escalation]:
    """List the unsettled pairs tripping the escalation rule, most severe first."""
    candidates = [
        candidate
        for pair in _adjacent_cells(runs)
        if not pair.settled and (candidate := _escalation(pair)) is not None
    ]
    return sorted(candidates, key=_severity)


def _escalation(pair: CellPair) -> Escalation | None:
    """Judge one unsettled pair against the triggers, or None when none trips."""
    cell_a, cell_b = pair.cell_a, pair.cell_b
    triggers: list[str] = []
    cleared_a = sum(1 for run in cell_a if run.cleared)
    cleared_b = sum(1 for run in cell_b if run.cleared)
    flipped = (cleared_a == len(cell_a)) != (cleared_b == len(cell_b))
    if flipped:
        triggers.append(
            f"bar verdict flipped ({cleared_a}/{len(cell_a)}"
            f" → {cleared_b}/{len(cell_b)})"
        )
    cost_move: float | None = None
    priced = _priced_move(cell_a, cell_b)
    if priced is not None:
        cost_a, cost_b, cost_move = priced
        # `>=` mirrors the trend cell, so the trigger never presents a
        # lower bound as a measurement.
        triggers.append(
            f"cost per pass {_spend_bound(cell_a)}${cost_a:.2f}"
            f" → {_spend_bound(cell_b)}${cost_b:.2f} ({cost_move * 100:+.0f}%)"
        )
    lost = _unit_cost(cell_a) is not None and _unit_cost(cell_b) is None
    if lost:
        triggers.append("unit cost lost (no clearing rep)")
    if not triggers:
        return None
    latest = max(cell_a + cell_b, key=lambda run: run.started)
    return Escalation(
        pin=pair.pin,
        task=pair.task,
        earlier=pair.earlier,
        later=pair.later,
        triggers=tuple(triggers),
        command=_follow_up_command(
            pair,
            latest.task_kind,
            era_contract=any(run.era_contract for run in cell_a + cell_b),
        ),
        bar_flip=flipped,
        unit_cost_lost=lost,
        cost_move=cost_move,
    )


def provisional_cells(runs: list[Run]) -> set[tuple[str, str, str]]:
    """Return the cells of tripped, unsettled pairs still under the confirmation depth."""
    depth: dict[tuple[str, str, str], int] = {}
    for r in runs:
        key = (r.model_requested, r.version, r.task)
        depth[key] = depth.get(key, 0) + 1
    thin: set[tuple[str, str, str]] = set()
    for candidate in escalation_candidates(runs):
        for version in (candidate.earlier, candidate.later):
            key = (candidate.pin, version, candidate.task)
            if depth.get(key, 0) < ESCALATION_CONFIRMED_REPS:
                thin.add(key)
    return thin


def _has_comparable_pair(runs: list[Run]) -> bool:
    """Tell whether any (pin, task) cell spans two version rows."""
    by_cell: dict[tuple[str, str], set[str]] = {}
    for r in runs:
        by_cell.setdefault((r.model_requested, r.task), set()).add(r.version)
    return any(len(versions) > 1 for versions in by_cell.values())


ESCALATION_LEGEND = (
    "Derived candidates for the escalation rule, which stays operator-applied"
    " (README § Cost accounting and statistical discipline). A pair of"
    " adjacent version rows sharing pin and task lists while a trigger trips"
    f" and either cell holds fewer than {ESCALATION_CONFIRMED_REPS} reps."
    " Each command re-runs both arms, keeping the added reps adjacent in"
    " time. A `~` row in the trend table is an arm of a listed pair still"
    " under that depth. Pairs list most severe first — a lost unit cost, then"
    " a bar flip, then cost rises, then falls, larger moves first — so the"
    " list reads as a backfill queue."
)


def escalation_section(runs: list[Run]) -> list[str]:
    """Render the trend page's escalation check, omitted without a comparable pair."""
    if not _has_comparable_pair(runs):
        return []
    lines = ["### Escalation check", "", ESCALATION_LEGEND, ""]
    candidates = escalation_candidates(runs)
    if not candidates:
        lines += [
            "No pair trips a trigger, or every tripped pair already holds"
            f" {ESCALATION_CONFIRMED_REPS} reps per arm.",
            "",
        ]
        return lines
    ambiguous = ambiguous_versions(runs)
    for candidate in candidates:
        collides = candidate.earlier in ambiguous or candidate.later in ambiguous
        pin = pin_note(candidate.pin) if collides else ""
        lines.append(
            f"- `{scrub(candidate.task)}` · `{scrub(candidate.earlier)} → {scrub(candidate.later)}`"
            f"{pin}: {', '.join(candidate.triggers)}"
        )
        lines.append(
            f"  `{candidate.command}`"
            if candidate.command
            else "  (no runnable follow-up command for this pair's recorded labels)"
        )
    lines.append("")
    return lines


@dataclass(frozen=True)
class SettledMove:
    """One settled pair whose cost per pass moved past the threshold unexplained."""

    pin: str
    task: str
    earlier: str
    later: str
    cost_a: float
    cost_b: float
    bound_a: str
    bound_b: str
    move: float


def _pair_noted(pair: CellPair, notes: tuple[Note, ...]) -> bool:
    """Tell whether an operator note explains the pair's move."""
    # A note scoped to the task and either version, or task-wide, explains
    # the pair; it must be dated no earlier than the younger cell's first
    # rep, so an old note never mutes a later move, and a model-scoped note
    # explains only its own pin's pairs.
    firsts = [
        min(days)
        for cell in (pair.cell_a, pair.cell_b)
        if (days := [run.started[:10] for run in cell if run.started])
    ]
    born = max(firsts) if firsts else None
    return any(
        note.task == pair.task
        and note.model in (None, pair.pin)
        and note.version in (None, pair.earlier, pair.later)
        and (born is None or note.date >= born)
        for note in notes
    )


def settled_moves_check(
    runs: list[Run], notes: tuple[Note, ...]
) -> tuple[bool, list[SettledMove]]:
    """Return whether any settled pair exists and the settled moves no note explains."""
    # The queue stops listing a pair once both arms reach depth, so without
    # this check a believed-shift-sized move between settled cells never
    # surfaces.
    # A pair touching a dev row never lists and never counts as settled: a
    # pre-release move is resolved by the release decision, not a note.
    settled = [
        pair for pair in _adjacent_cells(runs) if pair.settled and not pair.touches_dev
    ]
    flagged = [
        move
        for pair in settled
        if not _pair_noted(pair, notes) and (move := _settled_move(pair)) is not None
    ]
    flagged.sort(key=lambda move: (0 if move.move > 0 else 1, -abs(move.move)))
    return bool(settled), flagged


def _settled_move(pair: CellPair) -> SettledMove | None:
    """Price one settled pair's move, or None when it stays under the threshold."""
    priced = _priced_move(pair.cell_a, pair.cell_b)
    if priced is None:
        return None
    cost_a, cost_b, move = priced
    return SettledMove(
        pair.pin,
        pair.task,
        pair.earlier,
        pair.later,
        cost_a,
        cost_b,
        _spend_bound(pair.cell_a),
        _spend_bound(pair.cell_b),
        move,
    )


SETTLED_MOVES_LEGEND = (
    "Settled pairs — both arms at the confirmation depth, so the escalation"
    " queue no longer lists them — whose cost per pass moved past"
    f" {ESCALATION_COST_MOVE:.0%} of the earlier cell with no explaining"
    " operator note: one scoped to the task and either of the pair's"
    " versions, or a task-wide condition note; dated no earlier than the"
    " younger cell's first rep (both rows existed when it was written), and"
    " matching the pair's pin when it names a model."
    " The README's rule is the reason this renders: a rise with no named"
    " mechanism is a regression at any percentage. A `>=` figure is a lower"
    " bound — a rep's spend went unrecorded. Dev rows never list: a"
    " pre-release move is resolved by the release decision, not a note."
    " Resolve a row by attributing the move from the committed ledgers and"
    " landing the note; rows list rises before falls, larger moves first."
)


def settled_moves_section(runs: list[Run], notes: tuple[Note, ...]) -> list[str]:
    """Render the settled-moves check, omitted while no settled pair exists."""
    any_settled, flagged = settled_moves_check(runs, notes)
    if not any_settled:
        return []
    lines = ["### Settled moves without a note", "", SETTLED_MOVES_LEGEND, ""]
    if not flagged:
        lines += [
            f"No settled pair moved past {ESCALATION_COST_MOVE:.0%} without"
            " an explaining operator note.",
            "",
        ]
        return lines
    ambiguous = ambiguous_versions(runs)
    for move in flagged:
        collides = move.earlier in ambiguous or move.later in ambiguous
        pin = pin_note(move.pin) if collides else ""
        lines.append(
            f"- `{scrub(move.task)}` · `{scrub(move.earlier)} → {scrub(move.later)}`"
            f"{pin}: cost per pass {move.bound_a}${move.cost_a:.2f}"
            f" → {move.bound_b}${move.cost_b:.2f}"
            f" ({move.move * 100:+.0f}%), no explaining note"
        )
    lines.append("")
    return lines


def escalation_report(runs: list[Run]) -> str:
    """Render the sweep's terminal tail: the escalation candidates as copy-ready commands."""
    if not _has_comparable_pair(runs):
        return ""
    candidates = escalation_candidates(runs)
    if not candidates:
        return "escalation check: no pair trips a trigger"
    ambiguous = ambiguous_versions(runs)
    lines = [
        "Escalation candidates (operator-applied rule, README § Cost"
        " accounting and statistical discipline):"
    ]
    for candidate in candidates:
        collides = candidate.earlier in ambiguous or candidate.later in ambiguous
        pin = pin_note(candidate.pin) if collides else ""
        lines.append(
            f"  {scrub(candidate.task)} ({scrub(candidate.earlier)} → {scrub(candidate.later)}){pin}:"
            f" {', '.join(candidate.triggers)}"
        )
        lines.append(
            f"    {candidate.command}"
            if candidate.command
            else "    (no runnable follow-up command for this pair's recorded labels)"
        )
    return "\n".join(lines)


# The CLI ledger lists `<synthetic>` for locally synthesized turns; it is not
# a model, and the angle brackets vanish as an HTML tag on GitHub.
SYNTHETIC_MODEL = "<synthetic>"


def models_label(models: tuple[str, ...]) -> str:
    """Render a models list, `—` for a record holding only the synthetic entry and `?` for none."""
    real = [m for m in models if m != SYNTHETIC_MODEL]
    if not real:
        return "—" if models else "?"
    return scrub(" · ".join(m.removeprefix("claude-") for m in real))


def rubric_cell(name: str) -> str:
    """Render the rubric as a link into judge/ when a file of exactly that name exists."""
    # Membership is byte-exact against the directory listing: a
    # case-insensitive is_file hit would commit a link that 404s on GitHub.
    on_disk = (
        {p.name for p in JUDGE_DIR.iterdir() if p.is_file()}
        if JUDGE_DIR.is_dir()
        else set()
    )
    if "/" not in name and _LINK_SAFE.match(name) and name in on_disk:
        return f"[{name}](../judge/{name})"
    return scrub(name)


def pin_note(pin: str) -> str:
    """Render the pin note for a row whose pin deviates from the record's norm."""
    if pin == "(default)":
        return " (default pin)"
    return f" (pin {scrub(pin.removeprefix('claude-'))})"


def ambiguous_versions(runs: list[Run]) -> set[str]:
    """Return the versions the record holds under more than one requested pin."""
    pins: dict[str, set[str]] = {}
    for r in runs:
        pins.setdefault(r.version, set()).add(r.model_requested)
    return {v for v, p in pins.items() if len(p) > 1}


def sut_line(runs: list[Run]) -> str:
    """Render where the SUT lives, from the newest manifest on record."""
    latest = max(runs, key=lambda r: r.started)
    repo = scrub(latest.sut_repo)
    branch = scrub(latest.sut_branch)
    if (
        _REPO_SLUG.match(repo)
        and _BRANCH_SAFE.match(branch)
        and not _DOT_SEGMENT.search(f"{repo}/{branch}")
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


def _note_text(note: Note | ToolNote) -> str:
    """Render the note as one paragraph, however the TOML author wrapped it."""
    return scrub(" ".join(note.text.split()))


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
        lines += [f"- {n.date} — {_note_text(n)}" for n in page]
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
        lines.append(f"- {note.date} — {prefix}{_note_text(note)}")
    if lines:
        lines.append("")
    return lines


def unmeasured_note(measured: set[str]) -> str | None:
    """Name the tasks defined on disk but absent from the recorded series, or None."""
    if not TASKS_DIR.is_dir():
        return None
    defined = {path.parent.name for path in TASKS_DIR.glob("*/task.toml")}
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


# One (task, version, pin, delivery spend) reading of a rep with a known spend.
SpendReading = tuple[str, str, str, float]
NOISE_MIN_REPS = 3
# A pin is read once every task priced on it holds this many cells.
NOISE_MIN_CELLS = 3
NOISE_ARM_REPS = 3
NOISE_DRAWS = 20_000
NOISE_SEED = 20261128
NOISE_QUANTILE = 0.95
NOISE_Z = 1.96
NOISE_RISES = (0.30, 0.15)


NoiseCells = dict[str, list[list[float]]]


def _pin_cells(rows: list[SpendReading], pin: str) -> NoiseCells:
    """Group one pin's readings into per-task cells of three or more priced reps."""
    cells: dict[tuple[str, str], list[float]] = {}
    for task, version, row_pin, spend in rows:
        if row_pin == pin:
            cells.setdefault((task, version), []).append(spend)
    by_task: NoiseCells = {}
    for (task, _version), spends in sorted(cells.items()):
        if len(spends) >= NOISE_MIN_REPS and statistics.median(spends) > 0:
            by_task.setdefault(task, []).append(spends)
    return by_task


class NoiseBasis(NamedTuple):
    """The pin the chance ranges read, its cells, and a newer pin passed over."""

    pin: str
    cells: NoiseCells
    # The newest pin, when it holds too few cells of a task to be read.
    passed_over: str | None = None


def noise_basis(readings: Iterable[SpendReading]) -> NoiseBasis | None:
    """Choose the newest pin with three cells of each of its tasks, else the newest pin."""
    rows = list(readings)
    newest: dict[str, tuple[int, tuple[int, ...] | str]] = {}
    for _task, version, pin, _spend in rows:
        newest[pin] = max(newest.get(pin, version_key(version)), version_key(version))
    pins = sorted(newest, key=lambda pin: (newest[pin], pin), reverse=True)
    if not pins:
        return None
    for pin in pins:
        cells = _pin_cells(rows, pin)
        tasks = {row[0] for row in rows if row[2] == pin}
        if all(len(cells.get(task, ())) >= NOISE_MIN_CELLS for task in tasks):
            return NoiseBasis(pin, cells, pins[0] if pin != pins[0] else None)
    return NoiseBasis(pins[0], _pin_cells(rows, pins[0]))


def task_half_widths(cells: NoiseCells) -> dict[str, float]:
    """Return each task's 95% half-width of a three-against-three cost delta."""
    # The median within-cell coefficient of variation, carried to the
    # difference of two three-rep means by a normal approximation.
    scale = NOISE_Z * math.sqrt(2 / NOISE_ARM_REPS)
    return {
        task: scale
        * statistics.median(statistics.stdev(c) / statistics.mean(c) for c in found)
        for task, found in cells.items()
    }


@dataclass(frozen=True, slots=True)
class SweepNoise:
    """How far the total of a three-rep sweep moves by chance, and what the threshold catches."""

    threshold: float
    # The share of resampled sweeps past the threshold, per true rise.
    caught: dict[float, float]


def sweep_noise(cells: NoiseCells) -> SweepNoise | None:
    """Resample two arms of three rep-sets and return the 95th percentile of their ratio of means."""
    # Each rep is normalised by its cell's median, so a task's pool holds the
    # spread and no version's level. A rep-set draws one rep per task at the
    # task's median cell level. The seed is fixed and each pool is sorted, so
    # the figure is a record of the reps and not of the order they are read in.
    if not cells:
        return None
    pools = [
        (
            statistics.median(statistics.median(c) for c in found),
            sorted(spend / statistics.median(c) for c in found for spend in c),
        )
        for _task, found in sorted(cells.items())
    ]
    rng = random.Random(NOISE_SEED)

    def arm() -> float:
        return sum(
            level * rng.choice(pool)
            for _ in range(NOISE_ARM_REPS)
            for level, pool in pools
        )

    ratios = sorted(arm() / arm() for _ in range(NOISE_DRAWS))
    threshold = ratios[int(NOISE_QUANTILE * NOISE_DRAWS)] - 1
    caught = {
        rise: sum(1 for r in ratios if r * (1 + rise) > 1 + threshold) / NOISE_DRAWS
        for rise in NOISE_RISES
    }
    return SweepNoise(threshold, caught)


def _run_readings(runs: list[Run]) -> list[SpendReading]:
    """Return the priced tagged reps as noise readings."""
    return [
        (r.task, r.version, r.model_requested, r.agent_spend)
        for r in runs
        if r.spend_known and not r.version.startswith(DEV_LABEL_PREFIX)
    ]


def noise_bullet(runs: list[Run]) -> list[str]:
    """Render the legend line of each task's chance range, or nothing without three-rep cells."""
    basis = noise_basis(_run_readings(runs))
    widths = task_half_widths(basis.cells) if basis else {}
    if not (basis and widths):
        return []
    ranges = ", ".join(f"{scrub(task)} ±{w:.0%}" for task, w in sorted(widths.items()))
    return [
        "- By chance alone a three-against-three Δ moves within these ranges, 95%"
        f" of the time: {ranges}. They read the cells on the `{scrub(basis.pin)}`"
        " pin (README § Per-task noise)."
    ]


def noise_report(data_path: Path) -> str:
    """Render the acceptance threshold and the per-task ranges from the trend data file."""
    reps = json.loads(data_path.read_text(encoding="utf-8"))["reps"]
    # A rep marked priced without a usable figure is left out, as an unpriced one.
    basis = noise_basis(
        (r["task"], r["version"], r["model_pin"], spend)
        for r in reps
        if r["spend_known"] and (spend := finite(r.get("agent_spend_usd"))) is not None
    )
    noise = sweep_noise(basis.cells) if basis else None
    if basis is None or noise is None:
        return "no cell of three or more priced reps on record"
    cells = basis.cells
    passed = (
        f" ({basis.passed_over} holds fewer than {NOISE_MIN_CELLS} cells of a task)"
        if basis.passed_over
        else ""
    )
    lines = [
        f"pin: {basis.pin}{passed}",
        f"tasks pooled: {len(cells)}",
        f"sweep total threshold: +{noise.threshold:.1%}",
    ]
    lines += [
        f"a {rise:.0%} rise in the total is caught in {share:.0%} of sweeps"
        for rise, share in noise.caught.items()
    ]
    lines += [
        f"{task}: ±{width:.0%} over {len(cells[task])} cells"
        for task, width in sorted(task_half_widths(cells).items())
    ]
    return "\n".join(lines)


def table_section(runs: list[Run], notes: tuple[Note, ...] = ()) -> list[str]:
    """Render the trend tables, the sweep spend, the judge medians, the defect probes, and scope coverage."""
    layout = _layout(runs)
    bullets = [*_TREND_BULLETS, *noise_bullet(runs)]
    if _has_comparable_pair(runs):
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


def _run_defect_lines(manifest: dict[str, object], patch: str | None) -> list[str]:
    """Render the run page's probe table, empty without probes or a patch."""
    task = manifest.get("task")
    task_id = task.get("id") if isinstance(task, dict) else None
    probes = load_defect_probes().get(str(task_id), ()) if task_id else ()
    if not probes or patch is None:
        return []
    hits = defect_hits(patch, probes)
    lines = [
        "",
        "## Named-defect probes",
        "",
        "Tier B context, never part of the bar: a pattern over this run's added"
        " lines, declared in the task's `task.toml` (README § Named-defect probes).",
        "",
        "| probe | result | what it names |",
        "|---|---|---|",
    ]
    for probe in probes:
        verdict = "hit" if hits.get(probe.id) else "clear"
        lines.append(
            f"| `{scrub(probe.id)}` | {verdict} | {scrub(probe.description)} |"
        )
    return lines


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


def rep_link(r: Run) -> str:
    """Render the rep label, linked to its run folder when the path holds the link shape."""
    label = scrub(f"r{r.rep}")
    if r.folder and _LINK_SAFE.match(r.folder):
        return f"[{label}]({r.folder}/README.md)"
    return label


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


TIMING_RECORD = "timing.json"
# The run page's artifact roster in render order; only present files render.
RUN_PAGE_ARTIFACTS: tuple[tuple[str, str], ...] = (
    ("change.patch", "the agent's diff against the baseline commit"),
    ("handoff.jsonl", "the pipeline's handoff ledger, one record per line"),
    ("agent-costs.json", "per-agent and per-stage token and dollar figures"),
    (TIMING_RECORD, "per-agent seconds by kind, and the request durations"),
    ("run.log", "prep, gradle, and diagnostic tails"),
    ("egress.log", "the confinement proxy's per-request access records"),
    ("manifest.json", "pre-run coordinates: prompt, fingerprint, prep steps"),
    ("result.json", "the raw measurement record this page derives from"),
)

_GREEN = "✔"
_RED = "✘"
SHOWN_SUITE_FAILURES = 20
SUITE_FAILURE_CHARS = 160
SHA_CHARS = 12

# Past this many lines the page links the diff or board instead of inlining it.
EMBED_MAX_LINES = 400
# The tools page links a patch of few but very long lines as well.
EMBED_MAX_CHARS = 100_000
# Control bytes have no place in an embedded diff; newline and tab stay —
# unlike the cell scrub, the fence must preserve line structure. Direction
# controls and zero-width characters go the way of the cell scrub: a bidi
# override in an agent-authored patch line would reorder the rendered diff.
_FENCE_UNSAFE = re.compile(
    r"[\x00-\x08\x0b-\x1f\x7f-\x9f\u00ad\u061c\u180e\u200b-\u200f\u2028-\u202e\u2060-\u2069\ufeff]+"
)
_BACKTICK_RUN = re.compile(r"`+")
# A markdown fence is three or more backticks; a line indented four or more
# is a code line, never a fence.
FENCE_MIN_BACKTICKS = 3
CODE_INDENT = 4
SECONDS_PER_MINUTE = 60


# A ledger past this is not a real one; the runner imports the same cap.
MAX_LEDGER_BYTES = 5 * 1024 * 1024


# The ledger is agent-authored, so the verb set it yields is bounded like the
# other ledger-derived lists; a build-pass names a handful of checks.
MAX_GATE_VERBS = 100


def gate_verbs_run(records: list[dict[str, object]]) -> tuple[str, ...]:
    """Return every gate verb the ledger's build-pass records name, sorted, deduplicated, and capped."""
    verbs: set[str] = set()
    for record in records:
        if record.get("type") != "build-pass":
            continue
        run = record.get("gate_checks_run")
        if isinstance(run, list):
            verbs.update(v for v in run if isinstance(v, str))
    return tuple(sorted(verbs)[:MAX_GATE_VERBS])


def json_lines(text: str) -> list[str]:
    """Split JSON Lines text into its lines."""
    # On the newline alone: splitlines() also breaks on separators that a
    # JSON writer leaves unescaped inside a string, which cuts a record in two.
    return text.split("\n")


def ledger_records(out_dir: Path) -> list[dict[str, object]]:
    """Parse the folder's handoff ledger, reading a missing or oversized file as empty."""
    # A malformed or non-object line is skipped, and the size cap holds
    # even against a file written into the folder by another path.
    ledger = out_dir / "handoff.jsonl"
    if not ledger.is_file() or ledger.stat().st_size > MAX_LEDGER_BYTES:
        return []
    records: list[dict[str, object]] = []
    for line in json_lines(ledger.read_text(encoding="utf-8", errors="replace")):
        try:
            record = json.loads(line)
        except (ValueError, RecursionError):  # deeply nested JSON recurses
            continue
        if isinstance(record, dict):
            records.append(record)
    return records


HANDOFF_VIEW = (
    EVALS.parent / "harness" / "core" / "scripts" / "agent-team" / "handoff.py"
)


WINDOW_TIER_AGENTS = frozenset({"feature-implementer", "feature-implementer-routine"})
MAX_WINDOW_ENTRIES = 10_000


def recorded_windows(out_dir: Path) -> dict[str, str]:
    """Return the run's recorded implement-window tiers, or an empty map when it holds none."""
    # The page marks a session from what a transcript says ran, never from
    # the current ladder's derivation, so a later ladder change cannot rewrite
    # an archived page. A folder recorded before the field carries no mark.
    try:
        costs = json.loads((out_dir / "agent-costs.json").read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):  # absent, or not a record
        return {}
    raw = costs.get("windows") if isinstance(costs, dict) else None
    if not isinstance(raw, dict) or len(raw) > MAX_WINDOW_ENTRIES:
        return {}
    return {
        line: agent
        for line, agent in raw.items()
        if isinstance(line, str) and line.isdigit() and agent in WINDOW_TIER_AGENTS
    }


def render_pipeline(out_dir: Path) -> str | None:
    """Render the pipeline board from the folder's ledger with the current renderer, or None."""
    # One current implementation reads every version's records, so pages
    # stay comparable across the series. --verbose keeps the finding text
    # the terminal board gists; no --layout, so the reviewer matrix derives
    # from the records rather than a config the folder never captured; the
    # session tiers come from the folder's own record.
    ledger = out_dir / "handoff.jsonl"
    if (
        not HANDOFF_VIEW.is_file()
        or not ledger.is_file()
        or ledger.stat().st_size > MAX_LEDGER_BYTES
    ):
        return None
    try:
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as handle:
            json.dump(recorded_windows(out_dir), handle)
            windows = Path(handle.name)
        try:
            proc = subprocess.run(
                [
                    sys.executable,
                    str(HANDOFF_VIEW),
                    "view",
                    "--markdown",
                    "--verbose",
                    "--file",
                    str(ledger),
                    "--window-tiers",
                    str(windows),
                ],
                capture_output=True,
                text=True,
                cwd=HANDOFF_VIEW.parent,
                timeout=120,
                check=False,
            )
        finally:
            windows.unlink(missing_ok=True)
    except (OSError, subprocess.SubprocessError):
        return None
    return proc.stdout if proc.returncode == 0 and proc.stdout.strip() else None


class Approval(NamedTuple):
    """One reviewer's approved aspects, as its review-feedback record lists them."""

    author: str
    aspects: tuple[str, ...]


def reviewer_approvals(out_dir: Path) -> tuple[Approval, ...]:
    """Read what each reviewer approved from the folder's ledger."""
    # The board renders findings only; the approvals are the only record of
    # what was actually checked.
    approvals: list[Approval] = []
    for record in ledger_records(out_dir):
        if record.get("type") != "review-feedback":
            continue
        aspects = record.get("approved_aspects")
        if not isinstance(aspects, list):
            continue
        kept = tuple(a.strip() for a in aspects if isinstance(a, str) and a.strip())
        author = record.get("author")
        if kept:
            approvals.append(Approval(str(author) if author else "?", kept))
    return tuple(approvals)


# The lookbehind lets a run of backslashes be read once, never from each of
# its places.
_TAG_OPENING = re.compile(r"(?<!\\)(\\*)<")
_LINK_BRACKET = re.compile(r"(?<!\\)(\\*)([\[\]])")


def _quote_safe(text: str) -> str:
    """Make quoted judge text safe in a page: no tag opens, and no link or image goes live."""
    return _LINK_BRACKET.sub(r"\1\1\\\2", html_safe(text))


def html_safe(text: str) -> str:
    """Scrub a string and escape the `<` that could close a surrounding details block."""
    # A backslash the text itself puts before the `<` would undo the escape.
    return _TAG_OPENING.sub(r"\1\1\\<", scrub(text))


# A gradle test-failure line: `Class > method() FAILED`, possibly nested.
_SUITE_FAIL_RE = re.compile(r"^(\S.* > .*\S) FAILED$", re.MULTILINE)


def failed_suite_tests(out_dir: Path) -> list[str]:
    """List the failing test names of the post-agent suite section of the run log."""
    # Presentation only: agent-authored test stdout prints into the gradle
    # tail at column 0, so a name here can be fabricated. The section is
    # the last marker occurrence, since earlier ones may quote agent output.
    log = out_dir / "run.log"
    if not log.is_file():
        return []
    text = log.read_text(encoding="utf-8", errors="replace")
    marker = "\n=== suite run (post-agent) ===\n"
    start = text.rfind(marker)
    if start < 0:
        return []
    section = text[start + len(marker) :]
    boundary = section.find("\n=== ")
    if boundary >= 0:
        section = section[:boundary]
    return [
        m.group(1)
        for m in _SUITE_FAIL_RE.finditer(section)
        if not m.group(1).startswith("> ")
    ]


# The grade's vocabulary, the reading depth the human owes the change, and
# the words older ledgers carry for it. The reader maps those words at the
# parse boundary, so every derived view speaks one vocabulary while the run
# folders stay as recorded. A word outside the vocabulary is not a grade.
GRADE_SKIM = "skim"
GRADE_SCRUTINIZE = "scrutinize"
GRADE_ORDER = {GRADE_SKIM: 0, GRADE_SCRUTINIZE: 1}
LEGACY_GRADES = {"clear": GRADE_SKIM, "concern": GRADE_SCRUTINIZE}


def ledger_grader_verdict(out_dir: Path) -> str | None:
    """Return the ledger's last grader verdict in the current vocabulary, or None."""
    # The ledger is the authority: a grading cost row without a backing
    # verdict record does not count as grading, so a stray transcript
    # cannot shrink a delivery cell.
    verdict: str | None = None
    for record in ledger_records(out_dir):
        if record.get("type") != "grader-verdict":
            continue
        value = record.get("verdict")
        if isinstance(value, str) and value.strip():
            word = LEGACY_GRADES.get(value.strip(), value.strip())
            verdict = word if word in GRADE_ORDER else None
    return verdict


class GradingShare(NamedTuple):
    """The change grader's accounted share of a run, cells plus raw values."""

    spend_cell: str
    wall_cell: str
    hit_cell: str
    spend: float
    seconds: float


def grading_figures(costs: dict[str, object] | None) -> GradingShare | None:
    """Return the change grader's accounted share, or None without a grader row of finite cost."""
    # The wall subtraction is direct, since the grader runs serially as the
    # terminal hop; the spend netting is proportional.
    if not isinstance(costs, dict):
        return None
    per_agent = costs.get("per_agent")
    if not isinstance(per_agent, list):
        return None
    spend = 0.0
    wall = 0.0
    hits: list[object] = []
    grader_seen = False
    for entry in per_agent:
        if not isinstance(entry, dict):
            continue
        agent_type = str(entry.get("agent_type") or "")
        if not (agent_type == "change-grader" or agent_type.endswith(":change-grader")):
            continue
        totals_value = entry.get("totals")
        totals = totals_value if isinstance(totals_value, dict) else {}
        cost = finite(totals.get("cost"))
        if cost is None:
            continue
        grader_seen = True
        spend += cost
        hits.append(finite(totals.get("hit_pct")))
        seconds = finite(entry.get("wall_seconds"))
        if seconds is not None:
            wall += seconds
    if not grader_seen:
        return None
    # A cache-hit percentage averages nothing: it renders only when exactly
    # one grader row carries it.
    hit = hits[0] if len(hits) == 1 else None
    hit_cell = f"{hit:.0f}%" if hit is not None else "?"
    return GradingShare(f"${spend:.2f}", _fmt_wall(wall), hit_cell, spend, wall)


def board_section(board: str) -> list[str]:
    """Render the board inline, closing any code fence agent-influenced text left open."""
    # A closer is backticks-only and at least as long as its opener; parity
    # counting would pair a four-backtick opener with a three-backtick line.
    clean = _FENCE_UNSAFE.sub(" ", board).rstrip("\n")
    open_len = 0
    for line in clean.splitlines():
        stripped = line.lstrip()
        if len(line) - len(stripped) >= CODE_INDENT:
            continue
        backticks = len(stripped) - len(stripped.lstrip("`"))
        if not open_len and backticks >= FENCE_MIN_BACKTICKS:
            open_len = backticks
        elif open_len and backticks >= open_len and not stripped.strip("` "):
            open_len = 0
    return [clean, "`" * max(FENCE_MIN_BACKTICKS, open_len)] if open_len else [clean]


def fenced_diff(patch: str) -> list[str]:
    """Render the patch as a diff block no patch content can close."""
    clean = _FENCE_UNSAFE.sub(" ", patch).rstrip("\n")
    longest = max((len(run) for run in _BACKTICK_RUN.findall(clean)), default=0)
    fence = "`" * max(FENCE_MIN_BACKTICKS, longest + 1)
    return [f"{fence}diff", clean, fence]


def diff_fence(patch: str) -> list[str]:
    """Render the patch as a collapsible diff block."""
    return [
        "<details>",
        "<summary>Diff (rendered from <code>change.patch</code>)</summary>",
        "",
        *fenced_diff(patch),
        "",
        "</details>",
    ]


def _mark(value: object) -> str:
    """Render a boolean fact as a check, a cross, or `?` when unrecorded."""
    if value is None:
        return "?"
    return _GREEN if value else _RED


def _fmt_wall(seconds: object) -> str:
    """Render seconds as minutes and seconds."""
    value = finite(seconds)
    if value is None:
        return "?"
    if value >= SECONDS_PER_MINUTE:
        return f"{int(value // SECONDS_PER_MINUTE)}m {int(value % SECONDS_PER_MINUTE)}s"
    return f"{int(value)}s"


@dataclass(frozen=True)
class AgentEntry:
    """One transcript's accounted figures, parsed out of agent-costs.json."""

    agent_type: str
    models: tuple[str, ...]
    cost: float | None
    wall_seconds: float | None
    hit_pct: float | None
    cache_read: float | None
    total_input: float | None


def _agent_entries(per_agent: list[object]) -> list[AgentEntry]:
    """Parse the accounted per-agent rows, skipping any that is not an object."""
    entries: list[AgentEntry] = []
    for entry in per_agent:
        if not isinstance(entry, dict):
            continue
        totals_value = entry.get("totals")
        totals = totals_value if isinstance(totals_value, dict) else {}
        models = entry.get("models")
        entries.append(
            AgentEntry(
                agent_type=str(entry.get("agent_type") or "?"),
                models=(
                    tuple(sorted(str(m) for m in models))
                    if isinstance(models, list)
                    else ()
                ),
                cost=finite(totals.get("cost")),
                wall_seconds=finite(entry.get("wall_seconds")),
                hit_pct=finite(totals.get("hit_pct")),
                cache_read=finite(totals.get("cache_read")),
                total_input=finite(totals.get("total_input")),
            )
        )
    return entries


def _models_cell(models: tuple[str, ...]) -> str:
    """Render an agent's models, `—` when its ledger row records no API call."""
    return models_label(models) if models else "—"


def _sum_cell(values: list[float | None], fmt: Callable[[float], str]) -> str:
    """Render a total only when every part is known, else `?`."""
    if any(value is None for value in values):
        return "?"
    return fmt(sum(v for v in values if v is not None))


def _hit_cell(group: list[AgentEntry]) -> str:
    """Render the cache-hit rate re-derived from summed tokens, `?` on any unknown part."""
    # Averaging per-transcript percentages would weight a tiny transcript
    # like a huge one.
    reads = [e.cache_read for e in group]
    totals = [e.total_input for e in group]
    if any(v is None for v in reads + totals):
        return "?"
    total = sum(v for v in totals if v is not None)
    if total <= 0:
        return "0%"
    read = sum(v for v in reads if v is not None)
    return f"{round(read * 100 / total)}%"


def _agent_totals_rows(entries: list[AgentEntry]) -> list[str]:
    # A tier variant's transcripts fold into their base role, mirroring
    # accounting.VARIANT_SUFFIX: the tier is an implementation detail of the
    # role, and the deciding cost comparison needs one implementer row.
    """Render the per-agent-type totals, spend-heaviest first."""
    groups: dict[str, list[AgentEntry]] = {}
    for entry in entries:
        agent_type = entry.agent_type
        agent_type = agent_type.removesuffix("-routine")
        groups.setdefault(agent_type, []).append(entry)
    rows: list[tuple[float, str]] = []
    for agent_type, group in groups.items():
        costs = [e.cost for e in group]
        spend = sum(c for c in costs if c is not None)
        models = tuple(sorted({m for e in group for m in e.models}))
        rows.append(
            (
                spend,
                f"| `{scrub(agent_type)}`"
                f" | {len(group)}"
                f" | {_models_cell(models)}"
                f" | {_sum_cell(costs, lambda total: f'${total:.2f}')}"
                f" | {_sum_cell([e.wall_seconds for e in group], _fmt_wall)}"
                f" | {_hit_cell(group)} |",
            )
        )
    return [row for _spend, row in sorted(rows, key=lambda r: -r[0])]


def agents_section(costs: dict[str, object]) -> list[str]:
    """Render the agent roster with its totals and the per-transcript breakdown."""
    per_agent = costs.get("per_agent")
    if not isinstance(per_agent, list):
        return []
    entries = _agent_entries(per_agent)
    if not entries:
        return []
    rows: list[tuple[float, str]] = []
    for entry in entries:
        hit = entry.hit_pct
        rows.append(
            (
                entry.cost or 0.0,
                f"| `{scrub(entry.agent_type)}`"
                f" | {_models_cell(entry.models)}"
                f" | {f'${entry.cost:.2f}' if entry.cost is not None else '?'}"
                f" | {_fmt_wall(entry.wall_seconds)}"
                f" | {f'{hit:g}%' if hit is not None else '?'} |",
            )
        )
    return [
        "",
        "## Agents",
        "",
        "Totals per agent type, spend-heaviest first. Spend is the accounted"
        " (transcript-derived) figure. Wall sums compute time across"
        " transcripts; parallel agents make it exceed elapsed time. Cache hit"
        " re-derives from summed tokens, never averaged percentages.",
        "",
        "| agent | runs | models | spend | wall | cache hit |",
        "|---|---|---|---|---|---|",
        *_agent_totals_rows(entries),
        "",
        "<details>",
        "<summary>Per-transcript breakdown</summary>",
        "",
        "One row per agent transcript, spend-heaviest first. Full token and"
        " per-stage figures: `agent-costs.json`.",
        "",
        "| agent | models | spend | wall | cache hit |",
        "|---|---|---|---|---|",
        *(row for _spend, row in sorted(rows, key=lambda r: -r[0])),
        "",
        "</details>",
    ]


def _quote(text: str) -> list[str]:
    """Render a blockquote neutralized line by line, keeping the prompt's line structure."""
    return ["> " + _CELL_UNSAFE.sub(" ", line).rstrip() for line in text.splitlines()]


def _score_cell(value: object) -> str:
    """Render a judge score for prose, neutralizing a non-numeric record."""
    number = finite(value)
    if number is not None:
        return f"{number:g}"
    return scrub(str(value)) or "?"


@dataclass(frozen=True, slots=True)
class RunFolder:
    """One run folder's records and texts, the whole input of its page."""

    manifest: dict[str, object]
    result: dict[str, object]
    artifacts: list[str]
    patch: str | None = None
    board: str | None = None
    costs: dict[str, object] | None = None
    approved: tuple[Approval, ...] = ()
    suite_failures: list[str] | None = None
    grade: str | None = None
    stalled: bool = False
    scope: ScopeFacts | None = None
    timing: dict[str, object] | None = None


@dataclass(frozen=True, slots=True)
class _PageFacts:
    """The parsed record sections and derived facts every page section reads."""

    task: dict[str, object]
    version: dict[str, object]
    sut: dict[str, object]
    agent: dict[str, object]
    accounted: dict[str, object]
    oracle: dict[str, object]
    pipeline: dict[str, object]
    judge: dict[str, object]
    earlier_judges: list[dict[str, object]]
    diff: dict[str, object]
    tests: dict[str, object]
    kind: str
    label: str
    consultations: int | None
    src_changed: int | None
    ladder: list[tuple[str, bool]]


def _page_facts(folder: RunFolder) -> _PageFacts:
    """Parse the folder's records into the facts the page sections read."""
    manifest, result = folder.manifest, folder.result
    task = _table(manifest, "task")
    agent = _table(result, "agent")
    oracle = _table(result, "oracle")
    pipeline = _table(result, "pipeline")
    diff = _table(result, "diff")
    tests = _table(oracle, "tests")
    kind = str(task.get("kind", ""))
    consultations = _int_or_none(pipeline.get("consultation_requests"))
    src_changed = _int_or_none(diff.get("src_files_changed"))
    ladder = checkpoint_ladder(
        LadderFacts(
            kind,
            str(result.get("status", "error")),
            _int_or_none(diff.get("files_changed")),
            src_changed,
            _bool_or_none(oracle.get("suite_green")),
            {str(name): str(outcome) for name, outcome in tests.items()},
            consultations or 0,
        )
    )
    return _PageFacts(
        task=task,
        version=_table(manifest, "version"),
        sut=_table(manifest, "sut"),
        agent=agent,
        accounted=_table(agent, "accounted"),
        oracle=oracle,
        pipeline=pipeline,
        judge=_table(result, "quality_judge"),
        earlier_judges=[
            judge
            for judge in _list(result.get("earlier_quality_judges"))
            if isinstance(judge, dict)
        ],
        diff=diff,
        tests=tests,
        kind=kind,
        label=scrub(str(_table(manifest, "version").get("label", "?"))),
        consultations=consultations,
        src_changed=src_changed,
        ladder=ladder,
    )


def _router_clause(folder: RunFolder) -> str:
    """Name the router's answer after the session and the ledger's last decision."""
    pipeline = folder.result.get("pipeline")
    if not isinstance(pipeline, dict):
        return ""
    answers = (("router", "route_rule"), ("last decision", "closing_rule"))
    return "".join(
        f" · {label} {_code_cell(rule)}"
        for label, key in answers
        if isinstance(rule := pipeline.get(key), str)
    )


def _header_lines(folder: RunFolder, facts: _PageFacts) -> list[str]:
    """Render the title, the one-line summary, and the frozen prompt."""
    manifest, task = folder.manifest, facts.task
    task_id = scrub(str(task.get("id", "unknown")))
    status = scrub(str(folder.result.get("status", "error")))
    tool = manifest_tool(manifest) or TOOL_CLAUDE
    on_tool = "" if tool == TOOL_CLAUDE else f" on {TOOL_TITLES[tool]}"
    trial = manifest_trial(manifest)
    if trial is not None:
        on_tool = f" of the trial {scrub(trial)}"
    outcome = folder.result.get("outcome")
    return [
        f"# {task_id} r{scrub(str(manifest.get('rep', '?')))}{on_tool} — {facts.label}",
        "",
        f"{scrub(str(task.get('title', '?')))} ({scrub(str(task.get('kind', '?')))})"
        f" · started {scrub(str(manifest.get('started', '?')))}"
        f" · exec `{scrub(str(manifest.get('exec_mode', '?')))}`"
        f" · status **{status}**"
        + (f" · outcome **{scrub(outcome)}**" if isinstance(outcome, str) else "")
        + _router_clause(folder)
        + (
            " · **stalled mid-pipeline** (README § Checkpoints)"
            if folder.stalled
            else ""
        ),
        "",
        "## Prompt",
        "",
        *_quote(str(manifest.get("prompt", ""))),
        "",
    ]


def _oracle_row(facts: _PageFacts) -> str:
    """Render the verdict table's oracle row."""
    if facts.kind == KIND_REFUSAL:
        return "| oracle | — (refusal task: graded by the recorded diff) |"
    # The counts pass the int gate like every other number on the page.
    passed = _int_or_none(facts.oracle.get("passed"))
    total = _int_or_none(facts.oracle.get("total"))
    return (
        f"| oracle | {_mark(facts.oracle.get('oracle_passed'))} "
        f"{'?' if passed is None else passed}"
        f"/{'?' if total is None else total} passed |"
    )


def _finished_row(folder: RunFolder, facts: _PageFacts) -> list[str]:
    """Render the verdict table's finished-pipeline row, absent where the page has nothing to say."""
    # The row renders on an implementing run read under bar 2, and on a bar-1
    # run whose record names an unfinished pipeline, where it sits outside
    # the bar.
    if facts.kind == KIND_REFUSAL:
        return []
    started = _str_or_none(folder.manifest.get("started")) or ""
    label = completion_label(folder.result, facts.kind, started)
    if bar_version(folder.result, started) >= BAR_FINISHED_PIPELINE:
        verdict = _GREEN if label is None else f"{_RED} {label}"
        return [f"| pipeline finished (bar 2) | {verdict} |"]
    if label is None:
        return []
    return [f"| pipeline finished (outside bar 1) | {_RED} {label} |"]


def _verdict_lines(folder: RunFolder, facts: _PageFacts) -> list[str]:
    """Render the verdict table with its grade note, test list, and suite failures."""
    oracle, grade = facts.oracle, folder.grade
    lines = [
        "## Verdict",
        "",
        "| check | result |",
        "|---|---|",
        _oracle_row(facts),
        f"| suite (post-agent) | {_mark(oracle.get('suite_green'))} |",
        f"| suite (pristine baseline) | {_mark(oracle.get('suite_green_base'))} |",
        *_finished_row(folder, facts),
        f"| checkpoints | {sum(1 for _name, hit in facts.ladder if hit)}/{len(facts.ladder)} |",
        f"| reading depth (pipeline grade) | {scrub(grade) if grade else '—'} |",
    ]
    if facts.kind == KIND_REFUSAL:
        src_changed, consultations = facts.src_changed, facts.consultations
        lines += [
            f"| src files changed | {src_changed if src_changed is not None else '?'} |",
            "| consultation-request records (Tier B) |"
            f" {consultations if consultations is not None else '?'} |",
        ]
    if grade:
        lines += [
            "",
            "The pipeline grade estimates how much human review the change"
            " deserves before merge — advisory context from the harness's"
            " change grader (read from the ledger's `grader-verdict`"
            " record), never part of the bar.",
        ]
    if facts.tests:
        lines += [""] + [
            f"- {_mark(outcome == 'passed')} `{scrub(str(name))}` — "
            f"{scrub(str(outcome))}"
            for name, outcome in sorted(facts.tests.items())
        ]
    if folder.suite_failures:
        shown = folder.suite_failures[:SHOWN_SUITE_FAILURES]
        lines += ["", "Post-agent suite failures (from the build log):", ""]
        lines += [f"- `{scrub(name)[:SUITE_FAILURE_CHARS]}`" for name in shown]
        if len(folder.suite_failures) > len(shown):
            lines.append(
                f"- … {len(folder.suite_failures) - len(shown)} more in [`run.log`](run.log)"
            )
    return lines


def _checkpoint_lines(facts: _PageFacts) -> list[str]:
    """Render the ladder under the heading the trend's Ckpt figures link to."""
    return [
        "",
        "## Checkpoints",
        "",
        "The kind's graded ladder, derived from the recorded facts —"
        " context only, outside the quality bar (bench README § Checkpoints).",
        "",
        *(f"- {_mark(hit)} `{scrub(name)}`" for name, hit in facts.ladder),
    ]


def _judge_samples(
    judge: dict[str, object],
) -> tuple[list[dict[str, object]], list[tuple[int, dict[str, object]]]]:
    """Return the parsed samples and the reason-bearing ones numbered by position."""
    # Reason-bearing samples keep their position in the parsed list, so a
    # sample number on the page indexes result.json directly.
    parsed = [
        sample for sample in _list(judge.get("samples")) if isinstance(sample, dict)
    ]
    numbered = [
        (number, sample)
        for number, sample in enumerate(parsed, 1)
        if str(sample.get("rationale", "")).strip() or "findings" in sample
    ]
    return parsed, numbered


def _findings(sample: dict[str, object]) -> list[dict[str, object]]:
    """Return the defects one sample found."""
    return [f for f in _list(sample.get("findings")) if isinstance(f, dict)]


def _finding_line(finding: dict[str, object]) -> str:
    """Render one defect: its facet, question and rating, then the judge's evidence."""
    facet, question = (
        _quote_safe(str(finding.get(key, "?"))).replace("_", "-")
        for key in ("facet", "question")
    )
    rating = _quote_safe(_score_cell(finding.get("rating", "?")))
    evidence = _quote_safe(str(finding.get("evidence", "")))
    return f"> - **{facet} · {question} {rating}** — {evidence}"


def _sample_lines(samples: list[tuple[int, dict[str, object]]]) -> list[str]:
    """Render the per-sample rationales inside a collapsed block."""
    lines = [
        "",
        "<details>",
        "<summary>Per-sample findings, 1 small to 3 severe (judge-authored, untrusted text)</summary>",
    ]
    for number, sample in samples:
        scores = " · ".join(
            f"{facet.replace('_', '-')} {_score_cell(sample.get(facet, '?'))}"
            for facet in JUDGE_FACETS
        )
        # The blockquote marker denies column-0 block syntax: a rationale
        # opening with `~~~` or `#` would otherwise start a fence or heading.
        lines += [
            "",
            f"**Sample {number}** — {scores}",
            "",
        ]
        if rationale := str(sample.get("rationale", "")).strip():
            lines.append("> " + _quote_safe(rationale))
        findings = [_finding_line(finding) for finding in _findings(sample)]
        if "findings" in sample:
            lines += findings or ["> No defect found."]
    lines += ["", "</details>"]
    return lines


def _earlier_judge_lines(earlier: list[dict[str, object]]) -> list[str]:
    """Name the scores a later judge replaced, which no comparison with the current ones reads."""
    if not earlier:
        return []
    lines = ["", "Replaced scores, on another scale (samples: `result.json`):", ""]
    for judge in earlier:
        median = _table(judge, "median")
        scores = " · ".join(
            f"{scrub(facet).replace('_', '-')} {_quote_safe(_score_cell(median[facet]))}"
            for facet in JUDGE_FACETS
            if facet in median
        )
        lines.append(
            f"- `{scrub(str(judge.get('rubric', '?')))}`"
            f" · `{scrub(str(judge.get('model', '?')))}`: {scores}"
        )
    return lines


def _judge_lines(judge: dict[str, object]) -> list[str]:
    """Render the advisory judge section, empty when the judge did not run."""
    if not judge:
        return []
    median = _table(judge, "median")
    spread = _table(judge, "spread")
    judge_cost = finite(judge.get("cost_usd"))
    judge_spend = f"${judge_cost:.2f}" if judge_cost is not None else "$?"
    parsed, samples = _judge_samples(judge)
    # The median's basis is the parsed sample count; the runner records
    # samples_requested as asked-for, not delivered.
    requested = _int_or_none(judge.get("samples_requested"))
    basis = len(parsed) if parsed else requested
    count = f"{basis if basis is not None else '?'} sample(s)"
    if parsed and requested is not None and requested != len(parsed):
        count += f" ({requested} requested)"
    lines = [
        "",
        "## Judge (advisory)",
        "",
        "| " + " | ".join(facet.replace("_", "-") for facet in JUDGE_FACETS) + " |",
        "|---" * len(JUDGE_FACETS) + "|",
        "| "
        + " | ".join(
            f"{_score_cell(median.get(facet, '?'))} (±{_score_cell(spread.get(facet, '?'))})"
            for facet in JUDGE_FACETS
        )
        + " |",
        "",
        f"Median (spread) over {count}"
        f" · rubric `{scrub(str(judge.get('rubric', '?')))}`"
        f" · `{scrub(str(judge.get('model', '?')))}`"
        f" · {judge_spend}. Advisory context, never part"
        " of the quality bar"
        + ("; findings below." if samples else "; samples: `result.json`."),
    ]
    if samples:
        lines += _sample_lines(samples)
    return lines


def _delivery(
    folder: RunFolder, facts: _PageFacts, grading: GradingShare | None
) -> tuple[float | None, float | None]:
    """Return the delivery spend and wall with the grader's share netted out."""
    # Proportional netting, the same rule as Run.agent_spend: the two cost
    # sources price the run differently, so a cross-basis subtraction would
    # over-net.
    wall = finite(folder.result.get("wall_seconds"))
    delivery_wall = (
        max(wall - (grading.seconds if grading else 0.0), 0.0)
        if wall is not None
        else None
    )
    accounted_total = finite(facts.accounted.get("cost"))
    # A run on another tool, or one that ended without a result, states no
    # cost of its own: the priced tokens are its one figure.
    reported = finite(facts.agent.get("total_cost_usd"))
    delivery_spend = reported if reported is not None else accounted_total
    if delivery_spend is not None and grading and accounted_total:
        delivery_spend *= 1.0 - min(grading.spend / accounted_total, 1.0)
    return delivery_spend, delivery_wall


TRANSCRIPT_BASIS = (
    "priced from the session's transcripts; the session reported no cost of its own"
)


def _cost_gap_lines(facts: _PageFacts) -> list[str]:
    """State both cost sources when they sit apart by more than the recost bound, else nothing."""
    reported = finite(facts.agent.get("total_cost_usd"))
    accounted = finite(facts.accounted.get("cost"))
    if reported is None or accounted is None or reported <= 0:
        return []
    gap = abs(accounted - reported) / reported
    if gap <= RECOST_MAX_GAP:
        return []
    return [
        "",
        f"{COST_GAP_MARK} The cost sources disagree by {gap:.0%}: the tool's"
        f" self-report is ${reported:.2f}, and the transcript accounting is"
        f" ${accounted:.2f}. The figures use the self-report.",
    ]


def _figure_lines(folder: RunFolder, facts: _PageFacts) -> list[str]:
    """Render the delivery figures and, when graded, the grader's own share."""
    grading = grading_figures(folder.costs) if folder.grade else None
    delivery_spend, delivery_wall = _delivery(folder, facts, grading)
    hit = facts.accounted.get("hit_pct")
    diff = facts.diff
    lines = ["", "## Figures", ""]
    if grading:
        lines += [
            "Delivery — the change grader's share below excluded from spend and wall:",
            "",
        ]
    lines += [
        "| agent spend | wall | turns | cache hit | diff |",
        "|---|---|---|---|---|",
        "| "
        + " | ".join(
            [
                f"${delivery_spend:.2f}" if delivery_spend is not None else "?",
                f"{delivery_wall / SECONDS_PER_MINUTE:.0f}m"
                if delivery_wall is not None
                else "?",
                scrub(str(facts.agent.get("num_turns", "?"))),
                f"{hit}%" if finite(hit) is not None else "?",
                f"{scrub(str(diff.get('files_changed', '?')))} file(s)"
                f" +{scrub(str(diff.get('insertions', '?')))}"
                f"/−{scrub(str(diff.get('deletions', '?')))}",  # noqa: RUF001
            ]
        )
        + " |",
    ]
    lines += _cost_gap_lines(facts)
    basis = facts.accounted.get("basis")
    if isinstance(basis, str):
        lines += ["", f"Spend basis: {scrub(basis)}"]
    elif (
        finite(facts.agent.get("total_cost_usd")) is None
        and finite(facts.accounted.get("cost")) is not None
    ):
        lines += ["", f"Spend basis: {TRANSCRIPT_BASIS}"]
    if grading:
        lines += [
            "",
            "The change grader — optional support for the human merge"
            " decision, transcript-accounted like the Agents table:",
            "",
            "| spend | wall | cache hit |",
            "|---|---|---|",
            f"| {grading.spend_cell} | {grading.wall_cell} | {grading.hit_cell} |",
        ]
    return lines


def _change_lines(patch: str | None) -> list[str]:
    """Render the diff, linked instead of embedded past the embed bound."""
    if not patch or not patch.strip():
        return []
    lines = ["", "## Change", ""]
    if patch.count("\n") <= EMBED_MAX_LINES:
        lines += diff_fence(patch)
    else:
        lines.append(
            f"Patch over {EMBED_MAX_LINES} lines — too large to"
            " embed; see [`change.patch`](change.patch)."
        )
    return lines


def approved_lines(approvals: tuple[Approval, ...]) -> list[str]:
    """Render the approvals collapsed beneath the board, each string escaped for it."""
    if not approvals:
        return []
    lines = [
        "",
        "<details>",
        "<summary>What the reviewers approved (from"
        " <code>handoff.jsonl</code>)</summary>",
        "",
    ]
    for author, aspects in approvals:
        lines += [f"**{html_safe(author)}**", ""]
        lines += [f"- {html_safe(aspect)}" for aspect in aspects]
        lines.append("")
    lines.append("</details>")
    return lines


def _pipeline_lines(board: str | None, approved: tuple[Approval, ...]) -> list[str]:
    """Render the board and the approvals, linked instead of embedded past the bound."""
    if not board or not board.strip():
        return []
    lines = ["", "## Pipeline", ""]
    if board.count("\n") <= EMBED_MAX_LINES:
        lines += board_section(board)
    else:
        lines.append(
            f"Board over {EMBED_MAX_LINES} lines — too large to"
            " embed; render it from [`handoff.jsonl`](handoff.jsonl) with"
            " `scripts/agent-team/handoff.py view --markdown --verbose`."
        )
    return lines + approved_lines(approved)


def _harness_line(manifest: dict[str, object], facts: _PageFacts) -> str:
    """Render how the harness reached the workspace: the plugin, or the copy channel on another tool."""
    kind = scrub(str(facts.version.get("kind", "?")))
    tool = manifest_tool(manifest) or TOOL_CLAUDE
    if tool == TOOL_CLAUDE:
        return (
            f"- plugin `{scrub(str(facts.version.get('plugin', '?')))}` at"
            f" `{facts.label}` ({kind})"
        )
    limit = _int_or_none(manifest.get("timeout_minutes"))
    return (
        f"- harness `{facts.label}` ({kind}) on the copy channel, for"
        f" {TOOL_TITLES[tool]}; time limit {'?' if limit is None else limit} min"
    )


def _provenance_lines(folder: RunFolder, facts: _PageFacts) -> list[str]:
    """Render the artifact roster and the provenance block that close the page."""
    manifest, sut, task = folder.manifest, facts.sut, facts.task
    present = set(folder.artifacts)
    models = _list(facts.agent.get("models"))
    return [
        "",
        "## Artifacts",
        "",
        *(
            f"- [`{name}`]({name}) — {reading}"
            for name, reading in RUN_PAGE_ARTIFACTS
            if name in present
        ),
        "",
        "## Provenance",
        "",
        _harness_line(manifest, facts),
        f"- model requested `{scrub(str(manifest.get('model_requested', '?')))}`;"
        f" models used: {models_label(tuple(sorted(str(m) for m in models)))}",
        f"- SUT `{scrub(str(sut.get('repo', '?')))}` at"
        f" `{scrub(str(sut.get('sha', '?'))[:SHA_CHARS])}`"
        f" (branch `{scrub(str(sut.get('branch', '?')))}`)",
        f"- task fingerprint `{scrub(str(task.get('fingerprint', '?')))}`"
        f" · `{scrub(str(manifest.get('tool_version') or manifest.get('cc_version', '?')))}`",
        "",
        "Generated by `evals/summarize.py` from this folder's records —"
        " regenerate rather than edit.",
    ]


def _run_scope_lines(folder: RunFolder) -> list[str]:
    """Render the run page's scope-coverage figures and the files outside the triage, empty without facts."""
    scope = folder.scope
    if scope is None:
        return []
    consultations = _int_or_none(
        _table(folder.result, "pipeline").get("consultation_requests")
    )
    lines = [
        "",
        "## Scope coverage",
        "",
        "Tier B context, never part of the bar: this run's recorded diff against"
        " the triage in its ledger (README § Scope coverage).",
        "",
        f"- files outside `docs/`: {scope.files}; outside the triage:"
        f" {len(scope.outside_triage)}",
        f"- required test names carried whole: {scope.tests_delivered}/{scope.tests_required}",
        f"- consultation requests recorded: {'—' if consultations is None else consultations}",
    ]
    if scope.outside_triage:
        lines += ["", "Outside the triage:", ""]
        lines += [
            f"- `{scrub(path)}`" for path in scope.outside_triage[:MAX_LISTED_PATHS]
        ]
        if len(scope.outside_triage) > MAX_LISTED_PATHS:
            lines.append(f"- … and {len(scope.outside_triage) - MAX_LISTED_PATHS} more")
    return lines


def render_run_page(folder: RunFolder) -> str:
    """Render one run folder as prose, derived from its records and texts alone."""
    facts = _page_facts(folder)
    lines = [
        *_header_lines(folder, facts),
        *_verdict_lines(folder, facts),
        *_checkpoint_lines(facts),
        *_judge_lines(facts.judge),
        *_earlier_judge_lines(facts.earlier_judges),
        *_run_defect_lines(folder.manifest, folder.patch),
        *_run_scope_lines(folder),
        *_figure_lines(folder, facts),
        *_change_lines(folder.patch),
        *_pipeline_lines(folder.board, folder.approved),
        *(agents_section(folder.costs) if folder.costs else []),
        *timing_section(folder.timing),
        *_provenance_lines(folder, facts),
    ]
    return "\n".join(lines) + "\n"


def _run_folder(out_dir: Path) -> RunFolder | None:
    """Load one run folder's records and texts, or None when the records are unreadable."""
    result = _read_json(out_dir / "result.json")
    manifest = _read_json(out_dir / "manifest.json")
    if result is None or manifest is None:
        return None
    patch_path = out_dir / "change.patch"
    pipeline = _table(result, "pipeline")
    outcome = Outcome(
        kind=str(_table(manifest, "task").get("kind", "")),
        status=str(result.get("status", "error")),
        oracle_ok=_table(result, "oracle").get("oracle_passed"),
        route=_str_or_none(pipeline.get("route_decision")),
    )
    return RunFolder(
        manifest=manifest,
        result=result,
        artifacts=sorted(
            p.name for p in out_dir.iterdir() if p.is_file() and p.name != "README.md"
        ),
        patch=patch_path.read_text(encoding="utf-8", errors="replace")
        if patch_path.is_file()
        else None,
        board=render_pipeline(out_dir),
        costs=_read_json(out_dir / "agent-costs.json"),
        approved=reviewer_approvals(out_dir),
        suite_failures=failed_suite_tests(out_dir),
        grade=ledger_grader_verdict(out_dir),
        stalled=run_stalled(outcome, out_dir),
        scope=_scope(out_dir),
        timing=stored_record(out_dir / TIMING_RECORD),
    )


def load_run_folders() -> dict[Path, RunFolder]:
    """Load every run folder that holds a result, keyed by its path."""
    # Loading a folder starts one process for its board and waits for it, so
    # the folders load on threads. map keeps the sorted order.
    out_dirs = [path.parent for path in sorted(RUNS_DIR.glob("*/*/result.json"))]
    with ThreadPoolExecutor() as pool:
        folders = list(pool.map(_run_folder, out_dirs))
    return {
        out_dir: folder
        for out_dir, folder in zip(out_dirs, folders, strict=True)
        if folder is not None
    }


def render_run_pages(
    folders: Mapping[Path, RunFolder] | None = None,
) -> dict[Path, str]:
    """Render every run folder's page, keyed by its README.md path."""
    loaded = load_run_folders() if folders is None else folders
    return {
        out_dir / "README.md": render_run_page(folder)
        for out_dir, folder in loaded.items()
    }


def recorded_patches(folders: Mapping[Path, RunFolder]) -> dict[str, str]:
    """Return each loaded folder's patch, keyed as a run names its folder."""
    return {
        out_dir.relative_to(RUNS_DIR.parent).as_posix(): folder.patch
        for out_dir, folder in folders.items()
        if folder.patch
    }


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
    " provider's API list prices.",
    "The harness is developed on Claude Code. The project is not affiliated"
    " with any of the vendors; see its"
    " [Disclaimer](../../README.md#disclaimer).",
)
TOOLS_READING_HEADING = "### Reading a version"
TOOLS_READING = (
    "A version names each tool's version and root model, then opens with **At"
    " a glance**, one row per tool. The judge's scores follow where one judge"
    " scored every tool, then each task. The version closes with the tests held"
    " against the project's testing principles.",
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
    " other classes than the first. Folds with the diffs follow, for the"
    " newest version only. The refusal task has no such part: a correct run"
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
ABSENT = "—"
UNRECORDED = "?"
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
    paths = sorted(_patch_files(block))
    if not block.startswith("diff --git ") or not paths:
        return None
    header, hunk_mark, body = block.partition("\n@@")
    hunks = f"@@{body}".split("\n") if hunk_mark else []
    added = next(iter(_added_lines_by_file(block).values()), [])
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


def _count(number: int, noun: str) -> str:
    """Render a count with its noun, plural past one."""
    return f"{number} {noun}{'' if number == 1 else 's'}"


def _row(cells: Iterable[str]) -> str:
    """Render one table row."""
    return "| " + " | ".join(cells) + " |"


def _rule(columns: int) -> str:
    """Render the rule under a table head."""
    return "|" + "---|" * columns


def _code_cell(text: str | None) -> str:
    """Render an agent-influenced label as code, or the absent mark."""
    label = scrub(text)[:MAX_LABEL_CHARS] if text else ""
    return f"`{label}`" if label else ABSENT


def _cleared_count(runs: Iterable[Run]) -> int:
    """Count the runs that meet the bench's bar."""
    return sum(1 for r in runs if r.cleared)


def _missed_part(r: Run) -> str:
    """Name the part of the bar that a run which did not clear missed."""
    if r.status != STATUS_COMPLETE:
        return "time limit" if r.status == STATUS_TIMEOUT else "session broke"
    if r.unfinished:
        return "reviews open"
    if r.task_kind == KIND_REFUSAL and r.src_files_changed is None:
        return "diff unrecorded"
    if r.task_kind == KIND_REFUSAL and r.src_files_changed != 0:
        return "source changed"
    return "tests"


def _clear_cell(runs: list[Run]) -> str:
    """Render how many runs cleared the bar, then each other rep with the part it missed."""
    missed = [f"r{r.rep}: {_missed_part(r)}" for r in runs if not r.cleared]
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


def _building(runs: Iterable[BuiltRun]) -> list[BuiltRun]:
    """Return the runs of the feature and bugfix tasks, which build something."""
    return [b for b in runs if b.run.task_kind != KIND_REFUSAL]


def shared_tasks(by_tool: Mapping[str, list[BuiltRun]]) -> list[str]:
    """Return the tasks every tool has a run of, the basis of a like-for-like figure."""
    per_tool = [{b.run.task for b in reps} for reps in by_tool.values()]
    return sorted(set.intersection(*per_tool)) if per_tool else []


def _tool_conditions(tool: str, reps: list[Run]) -> str:
    """Render what one tool's runs of a version ran under: its version, root model, run count and time limit."""
    versions = {
        (r.tool_version or r.cc_version).removesuffix(CC_VERSION_SUFFIX) for r in reps
    }
    named = " / ".join(_code_cell(v) for v in sorted(versions - {""}))
    models = " / ".join(
        _code_cell(m) for m in sorted({r.model_requested for r in reps})
    )
    limits = " / ".join(
        str(m) for m in sorted({r.time_limit for r in reps if r.time_limit is not None})
    )
    limit = f", time limit {limits} minutes per run" if limits else ""
    return (
        f"- **{ARM_TITLES[tool]}:** {named or 'version unrecorded'},"
        f" root model {models}, {_count(len(reps), 'run')}{limit}{_builds_note(reps)}"
    )


def _builds_note(reps: list[Run]) -> str:
    """Name the build of a trial's runs and whether a commit holds it."""
    builds = sorted({r.trial_build for r in reps} - {""})
    if not builds:
        return ""
    source = " from uncommitted files" if any(r.trial_dirty for r in reps) else ""
    return f", built as {' / '.join(_code_cell(build) for build in builds)}{source}"


def _task_mean(values_by_task: list[list[float]]) -> float | None:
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
    mean = _task_mean(values_by_task)
    if mean is None:
        return ABSENT
    single = [value for values in values_by_task for value in values]
    low, high = form.bound.format(min(single)), form.bound.format(max(single))
    return f"{form.mean.format(mean)}{mark}<br>({low}–{high})"  # noqa: RUF001


def _glance_models(runs: list[Run]) -> str:
    """Render the root models of the runs, then the other models their sessions used."""
    roots = sorted({r.model_requested for r in runs})
    used = sorted({m for r in runs for m in r.models} - {*roots, SYNTHETIC_MODEL})
    return "<br>".join(_code_cell(m) for m in [*roots, *used]) or ABSENT


def _in_short_text(tool: str, notes: Iterable[ToolNote]) -> str:
    """Return a tool's overview text: the reference clause on Claude Code, then its note."""
    parts = [REFERENCE_CLAUSE] if tool == TOOL_CLAUDE else []
    parts += [_note_text(note) for note in notes if note.tool == tool]
    return " ".join(parts)


def _glance_cells(tool: str, reps: list[BuiltRun], shared: list[str]) -> list[str]:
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
    return _row([*_glance_cells(tool, reps, shared), _in_short_text(tool, notes)])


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
        f"{ARM_TITLES[b.arm]} r{b.run.rep} on {_code_cell(b.run.task)}" for b in failed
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
        f"**Runs:** feature and bugfix runs on the {_count(len(shared), 'task')}"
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
        f"{title} has {_count(runs, 'run')} per task so far"
        for title, runs in depth.items()
        if runs < fullest
    ]
    if not thin:
        more = [
            f" {title} ran {_code_cell(task)} {count} times, the others {fullest}."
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
    runs = _count(most, "run") if fewest == most else f"{fewest} to {most} runs"
    return (
        f"**Reach:** {runs} per task and {noun}, on {_count(len(shared), 'small task')}"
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
        else f"written by {_code_cell(author)} on {date} from the figures and"
        " read by the maintainer"
        for author, date in sorted({(note.author, note.date) for note in notes})
    ]
    return (
        f"**In short:** {'; '.join(sources)}. The counts cover the runs on these"
        " tasks. Changes are the findings the reviewers recorded, as in the task"
        " tables. The glossary is the project's `ubiquitous-language.md`."
    )


def _glance_bullets(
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
    building = runs_by_tool(_building(b for reps in by_tool.values() for b in reps))
    shared = shared_tasks(building)
    lines = [
        "### At a glance",
        "",
        GLANCE_LEAD,
        "",
        _row(["Tool", "Models", "Time", "Cost", "In short"]),
        _rule(5),
        *(
            _glance_row(tool, building.get(tool, []), shared, overview)
            for tool in by_tool
        ),
        "",
    ]
    lines += _glance_bullets(by_tool, building, shared)
    return [*lines, f"- {_in_short_bullet(overview)}", ""]


def _one_judge(runs: list[Run]) -> bool:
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
    return f"**Judge:** {_code_cell(judge)}{also}. The run pages hold its reasons."


def _judge_lines_by_tool(
    by_tool: Mapping[str, list[BuiltRun]], noun: str = "tool"
) -> list[str]:
    """Render the judge's scores per criterion and tool, or nothing unless one judge scored every run."""
    building = runs_by_tool(_building(b for reps in by_tool.values() for b in reps))
    shared = shared_tasks(building)
    runs = [b.run for reps in building.values() for b in reps if b.run.task in shared]
    if not runs or not _one_judge(runs):
        return []
    rows = [
        _row(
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
        _row(["", *(ARM_TITLES[tool] for tool in building)]),
        _rule(1 + len(building)),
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


def _time_cell(minutes: Sequence[float]) -> str:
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
        _time_cell(_minutes(runs)),
        _mean_cell([r.sent_back for r in runs if r.sent_back is not None]),
        _mean_cell([r.review_findings for r in runs if r.review_findings is not None]),
        _mean_cell([len(b.tests) for b in reps if b.patch_read]),
    ]
    return _row([*cells, _judge_cell(runs)] if judged else cells)


def _task_table(by_tool: Mapping[str, list[BuiltRun]], noun: str = "tool") -> list[str]:
    """Render a task's table: one row per tool, the judge's column where one model scored every run."""
    judged = _one_judge([b.run for reps in by_tool.values() for b in reps])
    head = [noun.capitalize(), *_TASK_HEAD, *([JUDGE_HEAD] if judged else [])]
    return [
        _row(head),
        _rule(len(head)),
        *(_task_row(tool, reps, judged=judged) for tool, reps in by_tool.items()),
    ]


def _where_cell(built: BuiltRun) -> str:
    """Name the classes a run changed, then the ones it added."""
    sources = built.in_area(java_patch.AREA_CODE)
    parts = [_code_cell(c.stem) for c in sources if not c.new and not c.deleted]
    parts += [f"new {_code_cell(c.stem)}" for c in sources if c.new]
    parts += [f"deleted {_code_cell(c.stem)}" for c in sources if c.deleted]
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
        f"{_code_cell(c.name)} +{len(c.added)}"
        for c in docs
        if _DECISION_RECORDS not in c.path
    ]
    for new, kind in ((True, "new"), (False, "amended")):
        records = _decision_records(docs, new=new)
        if records:
            lines = sum(len(c.added) for c in records)
            parts.append(f"{_count(len(records), f'{kind} decision record')} +{lines}")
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
            parts.append(f"{len(names)} files in {_code_cell(f'{folder}/')}")
        else:
            parts += [_code_cell(name) for name in sorted(names)]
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
        _rule(len(firsts) + 1),
        *(_row([f"**{label}**", *cells]) for label, cells in rows.items()),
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
    parts = [_code_cell(name) for name in [*sorted(endpoints), *sorted(files)]]
    parts += [f"requirement {_code_cell(r)}" for r in sorted(requirements)]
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
        delta = [f"+{_code_cell(name)}" for name in sorted(mine - base)]
        delta += [f"−{_code_cell(name)}" for name in sorted(base - mine)]  # noqa: RUF001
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


def _fold(summary: str, body: list[str]) -> list[str]:
    """Render lines in a fold under a summary of fixed text and scrubbed names."""
    return [
        "<details>",
        f"<summary>{summary}</summary>",
        "",
        *body,
        "",
        "</details>",
        "",
    ]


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
        label = _code_cell(function.name)
        if function.mapping:
            label += f" ({_code_cell(function.mapping)})"
        labels.append(label if function.declared else f"in {label}")
    return ", ".join(labels)


def _code_table(files: list[FileChange]) -> list[str]:
    """Render the production files of a change with their functions and mappings."""
    if not files:
        return []
    return [
        _row(["File", "Change", "Functions and mappings"]),
        _rule(3),
        *(
            _row(
                [
                    _code_cell(c.short),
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
    parts += [_code_cell(r) for r in sorted(_new_requirements([change]))]
    headings = [line.lstrip("# ") for line in change.added if line.startswith("#")]
    parts += [
        f"section {_code_cell(heading)}" for heading in headings[:MAX_NAMED_HEADINGS]
    ]
    return ", ".join(parts)


def _docs_table(docs: list[FileChange]) -> list[str]:
    """Render the briefs of a change with what each gained."""
    if not docs:
        return []
    return [
        _row(["Doc", "Change", "What was added"]),
        _rule(3),
        *(
            _row(
                [
                    _code_cell(c.path),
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
    return _fold(title, body)


def _tests_fold(tests: list[AddedTest]) -> list[str]:
    """Render the names of the added tests in a fold of its own."""
    if not tests:
        return []
    return _fold(
        f"Tests added ({len(tests)})",
        [
            f"- {_code_cell(f'{test.class_name}.{test.name}')}"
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
    listed = ", ".join(_code_cell(name) for name in names[:MAX_LISTED_PATHS])
    return [f"Production files the design step did not name: {listed}.", ""]


def _fold_lines(built: BuiltRun) -> list[str]:
    """Render one run's detail in a fold: its files, its briefs, its diffs, its tests."""
    production = built.production
    docs = built.in_area(java_patch.AREA_DOCS)
    tests = built.tests
    summary = (
        f"<b>{ARM_TITLES[built.arm]} r{built.run.rep}</b> —"
        f" {_count(len(production), 'code file')}"
        f" +{sum(len(c.added) for c in production)}"
        f" · {_count(len(docs), 'doc')} +{sum(len(c.added) for c in docs)}"
        f" · {_count(len(tests), 'test')}"
    )
    return _fold(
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
    lines = [f"- {note.date} — {_note_text(note)}" for note in scoped]
    return [*lines, ""] if lines else []


def _tools_task_lines(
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
        _row(["Rule", "Asks for", *(ARM_TITLES[tool] for tool in tools)]),
        _rule(len(tools) + 2),
        *(
            _row(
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
        f"- {_code_cell(f'{test.class_name}.{test.name} (r{b.run.rep}, {b.run.task})')}"
        for b in sorted(reps, key=lambda b: (b.run.task, b.run.rep))
        for test in b.tests
        if not java_patch.follows_naming_pattern(test.name)
    ]


def _principles_lines(runs: list[BuiltRun], noun: str = "tool") -> list[str]:
    """Render a version's added tests against the fixture's countable testing rules."""
    by_tool = runs_by_tool(_building(runs))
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
        f"- **Runs:** feature and bugfix runs on the {_count(len(shared), 'task')}"
        f" every {noun} has run. Each task weighs the same, so a {noun} with more"
        " reps or a larger task does not count more.",
        *(f"- {bullet}" for bullet in _PRINCIPLES_BULLETS),
        "",
    ]
    for task in sorted({task for _tool, task in counts}):
        present = ", ".join(ARM_TITLES[t] for t in tools if (t, task) in counts)
        lines += _fold(
            f"{html_safe(task)}: the same rules for this task alone ({present})",
            _principles_table(tools, counts, [task]),
        )
    for tool, reps in by_tool.items():
        outside = _names_outside_pattern(reps)
        if outside:
            lines += _fold(
                f"{ARM_TITLES[tool]}: {_count(len(outside), 'test name')} outside"
                " the naming school",
                outside,
            )
    return lines


def _tools_version_lines(
    version: str, runs: list[BuiltRun], notes: tuple[ToolNote, ...], *, detail: bool
) -> list[str]:
    """Render one compared version: its tools, the overview, a section per task, the testing rules."""
    by_tool = runs_by_tool(runs)
    lines = [f"## {scrub(version)}", ""]
    lines += [
        _tool_conditions(tool, [b.run for b in reps]) for tool, reps in by_tool.items()
    ]
    lines += ["", *_glance_lines(by_tool, notes), *_judge_lines_by_tool(by_tool)]
    for task in sorted({b.run.task for b in runs}):
        lines += _tools_task_lines(
            [b for b in runs if b.run.task == task], notes, detail=detail
        )
    return lines + _principles_lines(runs)


def compared_versions(tagged: Iterable[Run]) -> list[str]:
    """Return every version with a run on another tool than Claude Code, newest first."""
    return sorted(
        {r.version for r in tagged if r.tool != TOOL_CLAUDE},
        key=version_key,
        reverse=True,
    )


def render_tools(
    tagged: list[Run],
    notes: tuple[ToolNote, ...] = (),
    patches: Mapping[str, str] | None = None,
) -> str | None:
    """Render the tools page over the tagged runs, or None when no run on another tool is recorded."""
    versions = compared_versions(tagged)
    if not versions:
        return None
    recorded = patches or {}
    lines = [TOOLS_TITLE, ""]
    for paragraph in (*TOOLS_INTRO, TOOLS_READING_HEADING, *TOOLS_READING):
        lines += [paragraph, ""]
    # The diffs make most of the page's size, so the newest version alone
    # carries its folds.
    for index, version in enumerate(versions):
        built = [
            BuiltRun(r, patch_changes(recorded.get(r.folder, "")))
            for r in tagged
            if r.version == version
        ]
        lines += _tools_version_lines(
            version,
            built,
            tuple(note for note in notes if note.version == version),
            detail=index == 0,
        )
    return "\n".join(lines).rstrip("\n") + "\n"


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
        TREND: render(tagged, operator_notes=notes),
        TREND_DATA: trend_data_json(tagged),
    }
    if len(tagged) < len(series):
        views[TREND_DEV] = render(
            series, note=DEV_NOTE, operator_notes=notes, include_figure=False
        )
    released = [r for r in runs if not r.version.startswith(DEV_LABEL_PREFIX)]
    validate_tool_notes(tool_notes, released)
    tools_page = render_tools(released, tool_notes, patches)
    if tools_page is not None:
        views[TOOLS_PAGE] = tools_page
    return views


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


TRIAL_NOUN = "side"
# What every trial's page says of its form, after the trial's own opening.
TRIAL_PAGE_FORM = (
    "Every figure is derived from a run folder. How to read a version, its tables"
    " and its folds is stated in"
    " [`TOOLS.md`](TOOLS.md#reading-a-version); a side stands here where a tool"
    " stands there. Only team runs on the same version, fixture commit and task as"
    " a trial run are shown. Team runs from another invocation are among them; each"
    " run's folder carries its date."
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
    for agent in _list((costs or {}).get("per_agent")):
        if not isinstance(agent, dict):
            continue
        cost = finite(_table(agent, "totals").get("cost"))
        stage = agent_stage(str(agent.get("agent_type")))
        spent[stage] = spent.get(stage, 0.0) + (cost or 0.0)
    return spent


def recorded_stage_costs(
    folders: Mapping[Path, RunFolder],
) -> dict[str, dict[str, float]]:
    """Return each loaded folder's cost per part of the work, keyed as a run names its folder."""
    return {
        out_dir.relative_to(RUNS_DIR.parent).as_posix(): spent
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
        _task_mean(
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
        _row(["Total without change grading", *costs]),
        _row(
            [
                "Time without change grading",
                *(ABSENT if m is None else f"{m:.1f} min" for m in minutes),
            ]
        ),
    ]


def _money_lines(by_side: Mapping[str, list[BuiltRun]], note: str) -> list[str]:
    """Render the cost per part of the work and side, or nothing unless every counted run splits its cost."""
    building = runs_by_tool(_building(b for reps in by_side.values() for b in reps))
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
            stage: _task_mean(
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
        _row([stage, *(cell(side, stage) for side in spent)])
        for stage in STAGES
        if any(parts[stage] for parts in spent.values())
    ]
    return [
        MONEY_HEADING,
        "",
        _row(["Part", *(ARM_TITLES[side] for side in spent)]),
        _rule(1 + len(spent)),
        *rows,
        _row(["**Total**", *(f"**${total:.2f}**" for total in totals.values())]),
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
    building = runs_by_tool(_building(runs))
    shared = shared_tasks(building)
    lines = [f"## {heading}", ""]
    lines += [
        _tool_conditions(side, [b.run for b in reps]) for side, reps in by_side.items()
    ]
    lines += [
        f"- **Not as planned in {_code_cell(b.run.task)} r{b.run.rep}:**"
        f" {'; '.join(trial.misses.get(key, scrub(key)) for key in b.run.trial_misses)}"
        for b in runs
        if b.run.trial_misses
    ]
    lines += [
        "",
        "### At a glance",
        "",
        _row(["Side", "Models", "Time", "Cost"]),
        _rule(4),
        *(
            _row(_glance_cells(side, building.get(side, []), shared))
            for side in by_side
        ),
        "",
        *_glance_bullets(by_side, building, shared, TRIAL_NOUN),
        "",
        *_money_lines(by_side, trial.money_note),
        *_judge_lines_by_tool(by_side, TRIAL_NOUN),
    ]
    for task in sorted({b.run.task for b in runs}):
        lines += _tools_task_lines(
            [b for b in runs if b.run.task == task], detail=detail, noun=TRIAL_NOUN
        )
    return lines + _principles_lines(runs, TRIAL_NOUN)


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


def _trial_builds(runs: list[Run]) -> list[tuple[str, list[Run]]]:
    """Group a trial's runs by version and build, the newest first, each group under its heading."""
    # Two builds of a trial are two harnesses, so no average holds both.
    builds: dict[tuple[str, str], list[Run]] = {}
    for r in sorted(runs, key=lambda r: r.started, reverse=True):
        builds.setdefault((r.version, r.trial_build), []).append(r)
    drafts = Counter(version for version, _build in builds)
    ordered = sorted(builds, key=lambda key: version_key(key[0]), reverse=True)
    return [
        (
            scrub(version)
            if drafts[version] == 1
            else f"{scrub(version)}, trial build {scrub(build or UNRECORDED)}",
            builds[version, build],
        )
        for version, build in ordered
    ]


def _team_beside(own: list[Run], every: list[Run]) -> list[Run]:
    """Return the team's runs on the same version, base commit and task as a trial's: no other is a comparison."""
    keys = {(r.version, r.epoch, r.task) for r in own}
    return [
        r
        for r in claude_runs(every)
        if r.trial is None and (r.version, r.epoch, r.task) in keys
    ]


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
    return TREND.parent / f"TRIAL-{TRIALS[name].word}{'-dev' if dev else ''}.md"


def _optional_pages() -> tuple[Path, ...]:
    """Return the pages that exist only while a run backs them."""
    trials = (
        trial_page_path(name, dev=dev) for name in TRIALS for dev in (False, True)
    )
    return (TREND_DEV, TOOLS_PAGE, *trials)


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


FIGURE_SOURCE = EVALS.parent / "docs" / "images" / "eval-trend.drawio"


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
        path.relative_to(EVALS).as_posix()
        for path, text in views.items()
        if (path.read_text(encoding="utf-8") if path.is_file() else "") != text
    ]
    # An orphaned page renders from nothing, so the drift compare would skip
    # it; a TREND-dev.md with no dev run folder behind it is the same orphan.
    drifted += [
        f"{page.relative_to(EVALS).as_posix()} (orphaned)"
        for page in sorted(RUNS_DIR.glob("*/*/README.md"))
        if page not in views
    ]
    drifted += [
        f"{page.relative_to(EVALS).as_posix()} (orphaned)"
        for page in _optional_pages()
        if page not in views and page.is_file()
    ]
    return drifted


def _broken_timing_records(folders: Mapping[Path, RunFolder]) -> list[str]:
    """List every timing record that breaks its schema or differs from its cost record."""
    return sorted(
        f"{out_dir.relative_to(EVALS).as_posix()}/{TIMING_RECORD} ({problem})"
        for out_dir, folder in folders.items()
        if TIMING_RECORD in folder.artifacts
        for problem in record_problems(folder.timing, folder.costs)[:1]
    )


def _write_views(views: dict[Path, str]) -> None:
    """Write every derived view, removing an optional page no run backs."""
    TREND.parent.mkdir(parents=True, exist_ok=True)
    for path, text in views.items():
        path.write_text(text, encoding="utf-8")
    for page in _optional_pages():
        if page not in views:
            page.unlink(missing_ok=True)


def main(argv: list[str] | None = None) -> int:
    """Regenerate the derived views, or with --check report any drift from them."""
    flags = (argv if argv is not None else sys.argv)[1:]
    if "--noise" in flags:
        print(noise_report(TREND_DATA))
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
    print(views[TREND])
    notice = figure_freshness_notice(claude_runs(runs))
    if notice:
        print(notice, file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
