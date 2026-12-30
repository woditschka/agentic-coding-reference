"""Hold the append-time gates: the refusals that keep a record off the ledger until its precondition holds.

A leaf over handoff.ledger, handoff.records, handoff.autofix, handoff.findings, and handoff.repository. Each gate
returns the refusal naming the fix, or None when the record may land.
"""

import posixpath
from collections.abc import Sequence

from .autofix import uncovered_design_doc_paths
from .findings import location_path
from .ledger import STANDING_HALTS, Entry, halt_answer
from .records import (
    DESIGNER,
    IMPLEMENTER,
    PRODUCT,
    ROUTINE_IMPLEMENTER,
    BuildPass,
    ConsultationResponse,
    DesignBlock,
    DispatchStart,
    HumanDecision,
    PrdEntry,
    ReviewFeedback,
    RouteDecision,
)
from .repository import PRD_PATH, Repository
from .schema import sanitize

MAX_ACCEPTANCE_CRITERIA = 12


def criteria_over_maximum(record: PrdEntry) -> str | None:
    """Refuse a prd-entry carrying more acceptance criteria than one slice may."""
    count = len(record.acceptance_criteria)
    if count <= MAX_ACCEPTANCE_CRITERIA:
        return None
    return (
        f"prd-entry carries {count} acceptance criteria; a slice carries at most "
        f"{MAX_ACCEPTANCE_CRITERIA} — split the requirement into slices "
        "(prd-authoring skill § Slice-Sizing Rule) and append the first"
    )


def owes_coverage_trace(log: Sequence[Entry], record: BuildPass) -> bool:
    """Return whether the build-pass's slice has a prd-entry, whose criteria its trace must cover."""
    return any(
        entry.req_id == record.req_id and isinstance(entry.record, PrdEntry)
        for entry in log
    )


def review_anchor_missing(log: Sequence[Entry], record: ReviewFeedback) -> str | None:
    """Refuse a review-feedback whose author has no dispatch-start since the slice's last build-pass."""
    last_build_pass: int | None = None
    anchored = False
    for entry in log:
        if entry.req_id != record.req_id:
            continue
        if isinstance(entry.record, BuildPass):
            last_build_pass, anchored = entry.no, False
        elif isinstance(entry.record, DispatchStart) and entry.author == record.author:
            anchored = True
    if last_build_pass is None or anchored:
        return None
    return (
        f"review-feedback by {sanitize(str(record.author))} has no dispatch-start since the "
        f"build-pass at line {last_build_pass}; append a dispatch-start "
        "(handoff-append skill § Dispatch-Start) and retry"
    )


def design_sync_missing(log: Sequence[Entry], record: BuildPass) -> str | None:
    """Refuse a build-pass while a PRD-changing product response awaits its design response."""
    pending: int | None = None
    for entry in log:
        if entry.req_id != record.req_id:
            continue
        prior = entry.record
        if isinstance(prior, DesignBlock) or (
            isinstance(prior, ConsultationResponse) and prior.author == DESIGNER
        ):
            pending = None
        elif (
            isinstance(prior, ConsultationResponse)
            and prior.author == PRODUCT
            and changes_prd(prior)
        ):
            pending = entry.no
    if pending is None:
        return None
    return (
        f"build-pass follows the product-requirements-expert's consultation-response "
        f"at line {pending}, which changed docs/prd.md, with no system-design-expert "
        "response or design-block since; append a consultation-request to "
        "system-design-expert to carry the change into docs/system-design.md "
        "(tdd-workflow skill § TDD Cycle, step 2), then stop; the build-pass "
        "lands on resume after the consultation returns"
    )


def changes_prd(response: ConsultationResponse) -> bool:
    """Return whether a consultation-response's memory updates name the PRD."""
    return any(
        isinstance(update.path, str) and _names_prd(update.path)
        for update in response.memory_updates
    )


def _names_prd(path: str) -> bool:
    """Return whether a memory-update path names the PRD, however it is spelled.

    A line, an anchor, a remark and backticks are dropped, the separators
    and dot segments are folded, and the case is ignored: a file system
    that folds case opens the same file.
    """
    file = location_path(path).replace("\\", "/")
    return posixpath.normpath(file).casefold() == PRD_PATH.casefold()


def start_unnamed(log: Sequence[Entry], record: DispatchStart) -> str | None:
    """Refuse a dispatch-start that the slice's latest recorded routing decision does not name."""
    # A slice with no recorded decision is ungated: a ledger from an older
    # harness, or a root that does not record, has no decision to check.
    latest: Entry | None = None
    for entry in log:
        if entry.req_id == record.req_id and isinstance(entry.record, RouteDecision):
            latest = entry
    if latest is None or not isinstance(latest.record, RouteDecision):
        return None
    decision = latest.record
    # The routine implementer writes its records as the implementer.
    named = {
        IMPLEMENTER if agent == ROUTINE_IMPLEMENTER else agent
        for agent in decision.next
    }
    if decision.decision == "dispatch" and record.author in named:
        return None
    names = ", ".join(sorted(named)) or "no agent"
    return (
        f"dispatch-start by {sanitize(str(record.author))} is not named by the routing "
        f"decision at line {latest.no} (rule {sanitize(str(decision.rule))} names "
        f"{sanitize(names)}). This dispatch ends here: do no work, append nothing "
        "more, and report this refusal to root. Root alone runs `route --record` "
        "and `route-override`"
    )


def answer_names_no_halt(log: Sequence[Entry], record: HumanDecision) -> str | None:
    """Refuse a human-decision that names no unanswered recorded halt of its slice."""
    halt = next((entry for entry in log if entry.no == record.halt_line), None)
    decision = halt.record if halt is not None else None
    if (
        halt is None
        or halt.req_id != record.req_id
        or not isinstance(decision, RouteDecision)
        or decision.decision != "blocked"
        or decision.rule not in STANDING_HALTS
    ):
        return (
            f"halt_line {sanitize(str(record.halt_line))} names no recorded halt of "
            f"{sanitize(str(record.req_id))}; `route --record` prints the halt's line "
            "as context.halt_line"
        )
    if halt_answer(log, halt) is not None:
        return f"the halt at line {halt.no} already has its answer"
    return None


def responding_to_dangling(record: DispatchStart, line_count: int) -> str | None:
    """Refuse a dispatch-start whose responding_to names a line the log does not have."""
    bad = [
        target
        for target in record.responding_to
        if not isinstance(target, int)
        or isinstance(target, bool)
        or target < 0
        or target > line_count
    ]
    if not bad:
        return None
    return (
        f"responding_to references non-existent log line(s) {sanitize(str(bad))} "
        f"(log has {line_count} line(s))"
    )


def design_block_uncovered(
    log: Sequence[Entry], candidate: Entry, repository: Repository
) -> str | None:
    """Refuse a design-block that leaves an uncommitted design-doc path with no covering record."""
    audit = uncovered_design_doc_paths([*log, candidate], repository)
    if audit is None or not audit.uncovered:
        return None
    shown = ", ".join(sanitize(p) for p in audit.uncovered)
    return (
        "design-block leaves uncommitted design-doc path(s) with no "
        f"covering record: {shown} — list every design-doc path this "
        "dispatch wrote in primary_paths or supporting_paths and "
        "re-append; a path this dispatch did not write is an unrecorded "
        "design-doc edit the autofix audit fails at the gate: record it "
        "(a design-doc-autofix for a mechanical fix) or revert it"
    )
