"""Render the page of one run folder."""

import json
import re
import subprocess
import sys
import tempfile
from collections.abc import Callable, Mapping
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import NamedTuple

from records import bench_paths
from records.json_values import (
    bool_or_none,
    finite,
    int_or_none,
    json_list,
    json_table,
    str_or_none,
)
from records.ledger_facts import (
    MAX_LEDGER_BYTES,
    GradingShare,
    grading_figures,
    ledger_grader_verdict,
    ledger_records,
)
from records.run_records import (
    BAR_FINISHED_PIPELINE,
    COST_GAP_MARK,
    JUDGE_FACETS,
    KIND_REFUSAL,
    RECOST_MAX_GAP,
    TOOL_CLAUDE,
    TOOL_TITLES,
    LadderFacts,
    Outcome,
    Run,
    bar_version,
    checkpoint_ladder,
    completion_label,
    folder_scope,
    manifest_tool,
    manifest_trial,
    read_json,
    run_stalled,
)
from records.run_scope import ScopeFacts, defect_hits, load_defect_probes

from pages.page_text import (
    CELL_UNSAFE,
    CODE_INDENT,
    EMBED_MAX_LINES,
    FENCE_MIN_BACKTICKS,
    FENCE_UNSAFE,
    GREEN,
    LINK_SAFE,
    MAX_LISTED_PATHS,
    RED,
    SECONDS_PER_MINUTE,
    code_cell,
    diff_fence,
    html_safe,
    models_label,
    quote_safe,
    scrub,
    wall_text,
    yes_no_mark,
)
from pages.timing_page import stored_record, timing_section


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


def rep_link(r: Run) -> str:
    """Render the rep label, linked to its run folder when the path holds the link shape."""
    label = scrub(f"r{r.rep}")
    if r.folder and LINK_SAFE.match(r.folder):
        return f"[{label}]({r.folder}/README.md)"
    return label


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
SHOWN_SUITE_FAILURES = 20
SUITE_FAILURE_CHARS = 160
SHA_CHARS = 12


HANDOFF_VIEW = (
    bench_paths.EVALS.parent
    / "harness"
    / "core"
    / "scripts"
    / "agent-team"
    / "handoff.py"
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


def board_section(board: str) -> list[str]:
    """Render the board inline, closing any code fence agent-influenced text left open."""
    # A closer is backticks-only and at least as long as its opener; parity
    # counting would pair a four-backtick opener with a three-backtick line.
    clean = FENCE_UNSAFE.sub(" ", board).rstrip("\n")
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
                f" | {_sum_cell([e.wall_seconds for e in group], wall_text)}"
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
                f" | {wall_text(entry.wall_seconds)}"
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
    return ["> " + CELL_UNSAFE.sub(" ", line).rstrip() for line in text.splitlines()]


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
    task = json_table(manifest, "task")
    agent = json_table(result, "agent")
    oracle = json_table(result, "oracle")
    pipeline = json_table(result, "pipeline")
    diff = json_table(result, "diff")
    tests = json_table(oracle, "tests")
    kind = str(task.get("kind", ""))
    consultations = int_or_none(pipeline.get("consultation_requests"))
    src_changed = int_or_none(diff.get("src_files_changed"))
    ladder = checkpoint_ladder(
        LadderFacts(
            kind,
            str(result.get("status", "error")),
            int_or_none(diff.get("files_changed")),
            src_changed,
            bool_or_none(oracle.get("suite_green")),
            {str(name): str(outcome) for name, outcome in tests.items()},
            consultations or 0,
        )
    )
    return _PageFacts(
        task=task,
        version=json_table(manifest, "version"),
        sut=json_table(manifest, "sut"),
        agent=agent,
        accounted=json_table(agent, "accounted"),
        oracle=oracle,
        pipeline=pipeline,
        judge=json_table(result, "quality_judge"),
        earlier_judges=[
            judge
            for judge in json_list(result.get("earlier_quality_judges"))
            if isinstance(judge, dict)
        ],
        diff=diff,
        tests=tests,
        kind=kind,
        label=scrub(str(json_table(manifest, "version").get("label", "?"))),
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
        f" · {label} {code_cell(rule)}"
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
        on_tool = f" of the trial {scrub(trial)}{on_tool}"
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
    passed = int_or_none(facts.oracle.get("passed"))
    total = int_or_none(facts.oracle.get("total"))
    return (
        f"| oracle | {yes_no_mark(facts.oracle.get('oracle_passed'))} "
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
    started = str_or_none(folder.manifest.get("started")) or ""
    label = completion_label(folder.result, facts.kind, started)
    if bar_version(folder.result, started) >= BAR_FINISHED_PIPELINE:
        verdict = GREEN if label is None else f"{RED} {label}"
        return [f"| pipeline finished (bar 2) | {verdict} |"]
    if label is None:
        return []
    return [f"| pipeline finished (outside bar 1) | {RED} {label} |"]


def _verdict_lines(folder: RunFolder, facts: _PageFacts) -> list[str]:
    """Render the verdict table with its grade note, test list, and suite failures."""
    oracle, grade = facts.oracle, folder.grade
    lines = [
        "## Verdict",
        "",
        "| check | result |",
        "|---|---|",
        _oracle_row(facts),
        f"| suite (post-agent) | {yes_no_mark(oracle.get('suite_green'))} |",
        f"| suite (pristine baseline) | {yes_no_mark(oracle.get('suite_green_base'))} |",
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
            f"- {yes_no_mark(outcome == 'passed')} `{scrub(str(name))}` — "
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
        *(f"- {yes_no_mark(hit)} `{scrub(name)}`" for name, hit in facts.ladder),
    ]


def _judge_samples(
    judge: dict[str, object],
) -> tuple[list[dict[str, object]], list[tuple[int, dict[str, object]]]]:
    """Return the parsed samples and the reason-bearing ones numbered by position."""
    # Reason-bearing samples keep their position in the parsed list, so a
    # sample number on the page indexes result.json directly.
    parsed = [
        sample for sample in json_list(judge.get("samples")) if isinstance(sample, dict)
    ]
    numbered = [
        (number, sample)
        for number, sample in enumerate(parsed, 1)
        if str(sample.get("rationale", "")).strip() or "findings" in sample
    ]
    return parsed, numbered


def _findings(sample: dict[str, object]) -> list[dict[str, object]]:
    """Return the defects one sample found."""
    return [f for f in json_list(sample.get("findings")) if isinstance(f, dict)]


def _finding_line(finding: dict[str, object]) -> str:
    """Render one defect: its facet, question and rating, then the judge's evidence."""
    facet, question = (
        quote_safe(str(finding.get(key, "?"))).replace("_", "-")
        for key in ("facet", "question")
    )
    rating = quote_safe(_score_cell(finding.get("rating", "?")))
    evidence = quote_safe(str(finding.get("evidence", "")))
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
            lines.append("> " + quote_safe(rationale))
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
        median = json_table(judge, "median")
        scores = " · ".join(
            f"{scrub(facet).replace('_', '-')} {quote_safe(_score_cell(median[facet]))}"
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
    median = json_table(judge, "median")
    spread = json_table(judge, "spread")
    judge_cost = finite(judge.get("cost_usd"))
    judge_spend = f"${judge_cost:.2f}" if judge_cost is not None else "$?"
    parsed, samples = _judge_samples(judge)
    # The median's basis is the parsed sample count; the runner records
    # samples_requested as asked-for, not delivered.
    requested = int_or_none(judge.get("samples_requested"))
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
    limit = int_or_none(manifest.get("timeout_minutes"))
    return (
        f"- harness `{facts.label}` ({kind}) on the copy channel, for"
        f" {TOOL_TITLES[tool]}; time limit {'?' if limit is None else limit} min"
    )


def _provenance_lines(folder: RunFolder, facts: _PageFacts) -> list[str]:
    """Render the artifact roster and the provenance block that close the page."""
    manifest, sut, task = folder.manifest, facts.sut, facts.task
    present = set(folder.artifacts)
    models = json_list(facts.agent.get("models"))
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
    consultations = int_or_none(
        json_table(folder.result, "pipeline").get("consultation_requests")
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
    result = read_json(out_dir / "result.json")
    manifest = read_json(out_dir / "manifest.json")
    if result is None or manifest is None:
        return None
    patch_path = out_dir / "change.patch"
    pipeline = json_table(result, "pipeline")
    outcome = Outcome(
        kind=str(json_table(manifest, "task").get("kind", "")),
        status=str(result.get("status", "error")),
        oracle_ok=json_table(result, "oracle").get("oracle_passed"),
        route=str_or_none(pipeline.get("route_decision")),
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
        costs=read_json(out_dir / "agent-costs.json"),
        approved=reviewer_approvals(out_dir),
        suite_failures=failed_suite_tests(out_dir),
        grade=ledger_grader_verdict(out_dir),
        stalled=run_stalled(outcome, out_dir),
        scope=folder_scope(out_dir),
        timing=stored_record(out_dir / TIMING_RECORD),
    )


def load_run_folders() -> dict[Path, RunFolder]:
    """Load every run folder that holds a result, keyed by its path."""
    # Loading a folder starts one process for its board and waits for it, so
    # the folders load on threads. map keeps the sorted order.
    out_dirs = [
        path.parent for path in sorted(bench_paths.RUNS_DIR.glob("*/*/result.json"))
    ]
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
        out_dir.relative_to(bench_paths.RUNS_DIR.parent).as_posix(): folder.patch
        for out_dir, folder in folders.items()
        if folder.patch
    }
