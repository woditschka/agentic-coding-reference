"""Read the ledger as typed lines and answer the questions every reader shares.

A leaf over handoff.records and handoff.schema: the typed line, the latest-of query, and the review
cycle arithmetic the router decides on and the board displays.
"""

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from itertools import pairwise
from typing import Any, TypeVar

from .records import (
    GRADER,
    HUMAN,
    PLAN_ENGINE,
    SUBSTANTIVE_CLASSES,
    BuildFailure,
    BuildPass,
    ConsultationRequest,
    ConsultationResponse,
    DesignBlock,
    DispatchStart,
    HandoffRecord,
    HumanDecision,
    IntakeDecision,
    PrdEntry,
    ReviewFeedback,
    RouteDecision,
    UnknownRecord,
    parse_record,
)
from .schema import LogEntry

# Authors that never run as a dispatch: the engine, the human, and the terminal grader.
DISPATCH_EXEMPT = frozenset({PLAN_ENGINE, HUMAN, GRADER})
APPROVED = "approved"
TRUNCATION_TAG = "truncation"
REFACTOR_FIRST = "refactor-first"

_RecordT = TypeVar("_RecordT", bound=HandoffRecord)


@dataclass(frozen=True, slots=True)
class Entry:
    """One ledger line: its number, its raw object, and its typed record."""

    no: int
    raw: dict[str, Any]
    record: HandoffRecord

    @property
    def author(self) -> object:
        """Return the author, falling back to the raw value for an unknown type."""
        record = self.record
        return (
            self.raw.get("author")
            if isinstance(record, UnknownRecord)
            else record.author
        )

    @property
    def req_id(self) -> object:
        """Return the raw req_id value."""
        return self.raw.get("req_id")

    @property
    def type_name(self) -> object:
        """Return the raw type value."""
        return self.raw.get("type")

    @property
    def ts(self) -> object:
        """Return the raw ts value."""
        return self.raw.get("ts")


def typed_log(entries: Iterable[LogEntry]) -> tuple[Entry, ...]:
    """Lift every parsed log line into a typed entry."""
    return tuple(Entry(no, raw, parse_record(raw)) for no, raw in entries)


def cycle_round(
    records: Sequence[Entry], start: int, build_pass_line: int, roster: Sequence[str]
) -> int:
    """Return the current pass's round: one plus the earlier passes with substantive dissent."""
    windows = pass_windows(records, start, build_pass_line, roster)
    return 1 + sum(1 for window in windows if has_substantive_dissent(window))


def pass_windows(
    records: Sequence[Entry], start: int, build_pass_line: int, roster: Sequence[str]
) -> list[dict[object, ReviewFeedback]]:
    """Return the latest feedback per roster reviewer for each completed pass of the cycle."""
    pass_lines = [
        entry.no
        for entry in records
        if isinstance(entry.record, BuildPass) and start < entry.no <= build_pass_line
    ]
    return [
        _roster_feedback_between(records, first, last, roster)
        for first, last in pairwise(pass_lines)
    ]


def _roster_feedback_between(
    records: Sequence[Entry], first: int, last: int, roster: Sequence[str]
) -> dict[object, ReviewFeedback]:
    """Return the latest feedback per roster reviewer strictly between two lines."""
    window: dict[object, ReviewFeedback] = {}
    for entry in records:
        if (
            first < entry.no < last
            and isinstance(entry.record, ReviewFeedback)
            and entry.author in roster
        ):
            window[entry.author] = entry.record
    return window


def cycle_start(records: Sequence[Entry]) -> int:
    """Return the line the slice's current review cycle counts from, or 0.

    A design-block that supersedes an earlier one starts a cycle; so does a
    prd-entry that opens a later slice of a split, whose review rounds are
    its own and never inherit the earlier slice's dissent.
    """
    by_line = {entry.no: entry for entry in records}
    start, seen_index = 0, 1
    for entry in records:
        if superseded_design_block(entry, by_line) is not None:
            start = entry.no
            continue
        index = _slice_index(entry.record)
        if index is not None and index > seen_index:
            # A new later slice opens; its fix-round repeat does not.
            start, seen_index = entry.no, index
    return start


def _slice_index(record: HandoffRecord) -> int | None:
    """Return a prd-entry's slice_of index, or None when it carries none."""
    if not isinstance(record, PrdEntry) or record.slice_of is None:
        return None
    index = record.slice_of.index
    if isinstance(index, bool) or not isinstance(index, int):
        return None
    return index


def superseded_design_block(entry: Entry, by_line: Mapping[int, Entry]) -> Entry | None:
    """Return the earlier design-block a design-block validly supersedes, or None."""
    if not isinstance(entry.record, DesignBlock):
        return None
    pointer = entry.record.supersedes_record_at
    # bool is excluded: True passes isinstance(int).
    if not isinstance(pointer, int) or isinstance(pointer, bool) or pointer >= entry.no:
        return None
    target = by_line.get(pointer)
    if target is None or not isinstance(target.record, DesignBlock):
        return None
    return target


def has_substantive_dissent(feedback: Mapping[object, ReviewFeedback]) -> bool:
    """Return whether any feedback in a pass window dissents substantively."""
    return any(is_substantive_dissent(record) for record in feedback.values())


def is_substantive_dissent(feedback: ReviewFeedback) -> bool:
    """Return whether one feedback dissents with a finding other than a truncation checkpoint."""
    return feedback.verdict != APPROVED and any(
        finding.tag != TRUNCATION_TAG for finding in feedback.findings
    )


def latest_of(
    entries: Iterable[Entry], cls: type[_RecordT]
) -> tuple[Entry, _RecordT] | None:
    """Return the latest (entry, record) whose record is a `cls`, or None."""
    found: tuple[Entry, _RecordT] | None = None
    for entry in entries:
        if isinstance(entry.record, cls):
            found = (entry, entry.record)
    return found


# --- dispatch and recovery arithmetic -----------------------------------------


def silent_starts(records: Sequence[Entry], after_line: int, author: object) -> int:
    """Count the author's dispatch-starts after a line."""
    return sum(
        1
        for entry in records
        if entry.no > after_line
        and isinstance(entry.record, DispatchStart)
        and entry.record.author == author
    )


def failures_since(records: Sequence[Entry], line: int) -> int:
    """Count the build-failures after a line."""
    return sum(
        1
        for entry in records
        if entry.no > line and isinstance(entry.record, BuildFailure)
    )


def truncation_run(records: Sequence[Entry], line: int, author: object) -> int:
    """Count the author's trailing consecutive dispatch-starts after a line; any other record of theirs resets it."""
    run = 0
    for entry in records:
        if entry.no <= line or entry.author != author:
            continue
        run = run + 1 if isinstance(entry.record, DispatchStart) else 0
    return run


# The halts a later agent record must not lift. feature-complete is a halt
# too and is left out: the next requirement follows it. human-consultation
# has its own pause, and an invalid transcription is root's to redo.
STANDING_HALTS = frozenset(
    {
        "escalate-finding-halt",
        "escalate-on-approved",
        "review-non-convergence",
        "reviewer-stalled",
        "planner-stalled",
        "expert-stalled",
        "grader-stalled",
        "dispatch-silent",
        "design-conflict",
        "abort-prerequisite",
        "owner-absent-repeat",
        "bounce-non-convergence",
        "retriage-non-convergence",
        "abort-repeat",
        "consultation-non-convergence",
        "dispatch-budget",
    }
)
# The decision the router returns while a recorded halt has no answer. It is
# never recorded: a second record would move the line the answer names.
STANDING_RULE = "halt-standing"
CONTINUE = "continue"


def recorded_halts(records: Sequence[Entry]) -> list[Entry]:
    """Return the blocked route-decisions of a standing rule, in ledger order."""
    return [
        entry
        for entry in records
        if isinstance(entry.record, RouteDecision)
        and entry.record.decision == "blocked"
        and isinstance(entry.record.rule, str)
        and entry.record.rule in STANDING_HALTS
    ]


def halt_answer(records: Sequence[Entry], halt: Entry) -> Entry | None:
    """Return the human-decision that lets the run continue past a recorded halt, or None."""
    # The answer follows the halt, names its line, and belongs to its slice:
    # a record written ahead of the halt answers nothing.
    return next(
        (
            entry
            for entry in records
            if entry.no > halt.no
            and entry.req_id == halt.req_id
            and isinstance(entry.record, HumanDecision)
            and entry.record.halt_line == halt.no
            and entry.record.outcome == CONTINUE
        ),
        None,
    )


def unanswered_halt(records: Sequence[Entry]) -> Entry | None:
    """Return the earliest recorded halt no human-decision lets continue, or None."""
    return next(
        (
            halt
            for halt in recorded_halts(records)
            if halt_answer(records, halt) is None
        ),
        None,
    )


def latest_answered(records: Sequence[Entry], rule: str) -> tuple[Entry, Entry] | None:
    """Return the latest answered halt of one rule with its answer, or None."""
    pairs = [
        (halt, answer)
        for halt in recorded_halts(records)
        if isinstance(halt.record, RouteDecision)
        and halt.record.rule == rule
        and (answer := halt_answer(records, halt)) is not None
    ]
    return max(pairs, key=lambda pair: pair[1].no, default=None)


def answered_line(records: Sequence[Entry], rule: str, since: int = 0) -> int:
    """Return the line of the latest answer to a halt of one rule recorded after a line, or 0; a ceiling counts from it."""
    answers = [
        answer.no
        for halt in recorded_halts(records)
        if halt.no > since
        and isinstance(halt.record, RouteDecision)
        and halt.record.rule == rule
        and (answer := halt_answer(records, halt)) is not None
    ]
    return max(answers, default=0)


def entry_at(by_no: Mapping[int, Entry], pointer: object) -> Entry | None:
    """Return the entry a line pointer names under number equality, or None for any other value."""
    if isinstance(pointer, bool):
        return None
    return next((entry for entry in by_no.values() if entry.no == pointer), None)


def owner_present_for(log: Sequence[Entry], req_id: str, before: int) -> bool:
    """Return whether the slice's latest intake-decision before line `before` records a reachable owner.

    No such record, or no field, reads present. An intake appended after the
    request it would release is never consulted: a re-seeded intake cannot
    dissolve a pause the way a human reply does.
    """
    present = True
    for entry in log:
        if entry.no >= before:
            break
        if entry.req_id == req_id and isinstance(entry.record, IntakeDecision):
            present = entry.record.owner_present is not False
    return present


def pending_human_request(log: Sequence[Entry]) -> Entry | None:
    """Return the earliest human-targeted consultation-request left unanswered, or None."""
    return next(iter(pending_human_requests(log)), None)


def pending_human_requests(log: Sequence[Entry]) -> list[Entry]:
    """Return every unanswered human-targeted consultation-request, earliest first.

    A request is answered by a later consultation-response on its slice that
    names its line. The answer also releases every earlier pending request
    of the same author: that author asked again and moved on. A response
    naming any other line leaves the request pending. It is superseded by a
    later request from the same author that targets a specialist, for the
    same reason. Another agent's request supersedes nothing.
    """
    pending: dict[str, list[Entry]] = {}
    by_line = {entry.no: entry for entry in log}
    for entry in log:
        req_id = entry.req_id
        if not isinstance(req_id, str):
            continue
        record = entry.record
        if isinstance(record, ConsultationRequest):
            if _targets_human(record):
                pending.setdefault(req_id, []).append(entry)
            else:
                pending[req_id] = [
                    held
                    for held in pending.get(req_id, [])
                    if held.record.author != record.author  # type: ignore[union-attr]
                ]
        elif isinstance(record, ConsultationResponse):
            pending[req_id] = _left_open(
                pending.get(req_id, []), _named_request_line(by_line, entry)
            )
    return sorted(
        (entry for entries in pending.values() for entry in entries),
        key=lambda entry: entry.no,
    )


def _left_open(held: list[Entry], named: int | None) -> list[Entry]:
    """Return the held questions a response leaves open: all of them unless it names one.

    The named question closes, and with it the earlier ones its author asked.
    """
    answered = next((entry for entry in held if entry.no == named), None)
    if answered is None:
        return held
    return [
        entry
        for entry in held
        if entry.no > answered.no or entry.author != answered.author
    ]


def answered_elsewhere(log: Sequence[Entry], question: Entry) -> Entry | None:
    """Return the other human question of the slice that the latest response after a pending one named, or None.

    The human answered, and not this question: the halt names the one that
    was closed, so the open one is read as separate and not as unanswered.
    """
    by_line = {entry.no: entry for entry in log}
    closed: Entry | None = None
    for entry in log:
        if entry.no <= question.no or entry.req_id != question.req_id:
            continue
        named = by_line.get(_named_request_line(by_line, entry) or 0)
        if (
            named is not None
            and named.no != question.no
            and isinstance(named.record, ConsultationRequest)
            and _targets_human(named.record)
        ):
            closed = named
    return closed


def unmatched_human_replies(log: Sequence[Entry], question: Entry) -> list[Entry]:
    """Return the human's responses after a pending question, on its slice, that name no question put to the human.

    Each is a reply that was recorded and closed nothing: the pause holds,
    and the halt says which record has to be written again.
    """
    by_line = {entry.no: entry for entry in log}
    unmatched: list[Entry] = []
    for entry in log:
        record = entry.record
        if (
            entry.no <= question.no
            or entry.req_id != question.req_id
            or not isinstance(record, ConsultationResponse)
            or record.author != HUMAN
        ):
            continue
        named = by_line.get(_named_request_line(by_line, entry) or 0)
        asked = named.record if named is not None else None
        if not (isinstance(asked, ConsultationRequest) and _targets_human(asked)):
            unmatched.append(entry)
    return unmatched


def _targets_human(request: ConsultationRequest) -> bool:
    """Return whether a request is put to the human, whatever the spelling of the target."""
    target = request.target
    return isinstance(target, str) and target.strip().casefold() == HUMAN


def _named_request_line(by_line: dict[int, Entry], response: Entry) -> int | None:
    """Return the line of the earlier request of its slice a response names, or None when it names none."""
    record = response.record
    named = record.in_response_to if isinstance(record, ConsultationResponse) else None
    if not isinstance(named, int) or isinstance(named, bool) or named >= response.no:
        return None
    target = by_line.get(named)
    if (
        target is None
        or target.req_id != response.req_id
        or not isinstance(target.record, ConsultationRequest)
    ):
        return None
    return named


def unstarted_substantive(log: Sequence[Entry]) -> list[Entry]:
    """List the substantive records whose author never appended a dispatch-start for their slice."""
    started: set[tuple[object, object]] = set()
    unstarted: list[Entry] = []
    for entry in log:
        key = (entry.req_id, entry.author)
        if isinstance(entry.record, DispatchStart):
            started.add(key)
        elif (
            isinstance(entry.record, SUBSTANTIVE_CLASSES)
            and entry.author not in DISPATCH_EXEMPT
            and key not in started
        ):
            unstarted.append(entry)
    return unstarted


def unresolved_refactor(log: Sequence[Entry]) -> list[str]:
    """List the req_ids whose latest design-block verdict is still refactor-first."""
    return sorted(refactor_waits(log))


def refactor_waits(log: Sequence[Entry]) -> dict[str, int]:
    """Return each requirement waiting on a refactor with the line its wait began at.

    A requirement waits while its latest design-block says refactor-first.
    The wait began at the first block of the unbroken run of such verdicts
    since its latest prd-entry: a verdict emitted again moves no line.
    """
    blocks: dict[str, list[tuple[int, str | None]]] = {}
    entered: dict[str, int] = {}
    for entry in log:
        req_id = entry.req_id
        if not isinstance(req_id, str):
            continue
        if isinstance(entry.record, DesignBlock):
            blocks.setdefault(req_id, []).append((entry.no, entry.record.verdict))
        elif isinstance(entry.record, PrdEntry):
            entered[req_id] = entry.no
    waits: dict[str, int] = {}
    for req_id, verdicts in blocks.items():
        line, verdict = verdicts[-1]
        if verdict != REFACTOR_FIRST:
            continue
        for earlier, said in reversed(verdicts[:-1]):
            if said != REFACTOR_FIRST or earlier < entered.get(req_id, 0):
                break
            line = earlier
        waits[req_id] = line
    return waits


def refactor_owner(log: Sequence[Entry], req_id: str) -> str | None:
    """Return the waiting requirement a slice is the refactor of, or None when it is no one's.

    A slice belongs to the requirement whose wait began nearest before the
    slice's first record. A requirement that waits itself is no refactor.
    """
    waits = refactor_waits(log)
    opened = next((entry.no for entry in log if entry.req_id == req_id), None)
    if opened is None or req_id in waits:
        return None
    before = [(line, waiting) for waiting, line in waits.items() if line < opened]
    return max(before)[1] if before else None


def refactor_siblings(log: Sequence[Entry], req_id: str) -> list[str]:
    """Return the slices that are the refactor of one waiting requirement, in the order they opened."""
    opened = dict.fromkeys(e.req_id for e in log if isinstance(e.req_id, str))
    return [other for other in opened if refactor_owner(log, other) == req_id]
