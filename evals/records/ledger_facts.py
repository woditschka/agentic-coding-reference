"""Read a run's handoff ledger into the facts the bar and the pages judge."""

import json
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import NamedTuple

from pages.page_text import MAX_LABEL_CHARS, wall_text

from records.json_values import finite, json_list, str_or_none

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
ROUTE_UNFINISHED = "review route stops before the end"
ROUTE_DISPATCH = "dispatch"
IMPLEMENTER_ROLE = "feature-implementer"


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


def closing_rule(records: Iterable[Mapping[str, object]]) -> str | None:
    """Return the rule of a ledger's last routing decision, or None without one."""
    rule: str | None = None
    for record in records:
        if record.get("type") == "route-decision":
            rule = str_or_none(record.get("rule"))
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
        sum(1 for r in reviews if str_or_none(r.get("verdict")) in SENT_BACK_VERDICTS),
        sum(len(json_list(r.get("findings"))) for r in reviews),
    )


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
    return GradingShare(f"${spend:.2f}", wall_text(wall), hit_cell, spend, wall)
