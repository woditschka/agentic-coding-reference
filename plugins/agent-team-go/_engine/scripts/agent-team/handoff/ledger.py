"""Read the ledger as typed lines and answer the questions every reader shares.

A leaf over handoff.records and handoff.schema: the typed line, the latest-of query, and the review
cycle arithmetic the router decides on and the board displays.
"""

from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from itertools import pairwise
from typing import Any, TypeAlias, TypeVar

from .records import (
    DESIGNER,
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


def cycle_start(
    records: Sequence[Entry], accepted: Collection[int] | None = None
) -> int:
    """Return the line the slice's current review cycle counts from, or 0.

    A design-block that supersedes an earlier one starts a cycle; so does a
    prd-entry that opens a later slice of a split, whose review rounds are
    its own and never inherit the earlier slice's dissent. `accepted` holds
    the lines of the split entries Gate 1 accepted: an entry the gate
    bounced opens no slice. A reader without the gate passes None and
    counts every entry.
    """
    by_line = {entry.no: entry for entry in records}
    start, seen_index = 0, 1
    for entry in records:
        if superseded_design_block(entry, by_line) is not None:
            start = entry.no
            continue
        if accepted is not None and entry.no not in accepted:
            continue
        index = _slice_index(entry.record)
        if index is not None and index == seen_index + 1:
            # The next slice opens; its fix-round repeat does not, and an
            # index that skips one is an entry Gate 1 bounces.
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
    """Count the author's dispatch-starts after a line that ended in no record of theirs.

    A start that ended in a consultation-request was not silent: the request
    resets the count.
    """
    starts = 0
    for entry in records:
        if entry.no <= after_line or entry.author != author:
            continue
        if isinstance(entry.record, DispatchStart):
            starts += 1
        elif isinstance(entry.record, ConsultationRequest):
            starts = 0
    return starts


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


def pending_human_requests(
    log: Sequence[Entry], *, superseding: bool = True
) -> list[Entry]:
    """Return every unanswered human-targeted consultation-request, earliest first.

    A request is answered by a later consultation-response on its slice that
    names its line. The answer also releases every earlier pending request
    of the same author: that author asked again and moved on. A response
    naming any other line leaves the request pending. It is superseded by a
    later request from the same author that targets a specialist, for the
    same reason. Another agent's request supersedes nothing. With
    `superseding` off no request supersedes another: the result is every
    question put to the human that no response closed.
    """
    pending: dict[str, list[Entry]] = {}
    by_line = {entry.no: entry for entry in log}
    for entry in log:
        req_id = entry.req_id
        if not isinstance(req_id, str):
            continue
        record = entry.record
        if isinstance(record, ConsultationRequest):
            if targets_human(record.target):
                pending.setdefault(req_id, []).append(entry)
            elif superseding:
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
            and targets_human(named.record.target)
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
        if not (isinstance(asked, ConsultationRequest) and targets_human(asked.target)):
            unmatched.append(entry)
    return unmatched


def targets_human(target: object) -> bool:
    """Return whether a request's target names the human, whatever its spelling."""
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


# Whether, in a ledger prefix, a slice has closed as the refactor of a waiting
# requirement: (prefix, refactor, waiting requirement). Closing is a routing
# decision, so the reader of the waits is handed it.
RefactorClosed: TypeAlias = Callable[[Sequence[Entry], str, str], bool]


def unresolved_refactor(log: Sequence[Entry]) -> list[str]:
    """List the req_ids whose latest design-block verdict is still refactor-first."""
    latest = {
        entry.req_id: entry.record.verdict
        for entry in log
        if isinstance(entry.req_id, str) and isinstance(entry.record, DesignBlock)
    }
    return sorted(req_id for req_id, said in latest.items() if said == REFACTOR_FIRST)


@dataclass(slots=True)
class _RefactorWaits:
    """The waits standing at one point of the ledger, with what the next verdict is read against."""

    began: dict[str, int] = field(default_factory=dict)
    opened: dict[str, int] = field(default_factory=dict)
    # The requirement whose wait stood nearest when each slice opened: a slice
    # is that requirement's refactor or no one's, whatever is decided later.
    opened_under: dict[str, str] = field(default_factory=dict)
    latest_verdict: dict[str, int] = field(default_factory=dict)
    # The waiting requirements a prd-entry has cut off from their next verdict.
    entered_since: set[str] = field(default_factory=set)
    # The designer's dispatch still to end in a design-block, by requirement.
    triage_started: dict[str, int] = field(default_factory=dict)
    # The slices the designer opened with an entry of its own.
    may_be_a_refactor: set[str] = field(default_factory=set)

    def open(self, req_id: str, first: Entry) -> None:
        """Record a slice's first line, under the wait that began nearest before it.

        Only a slice the designer's prd-entry opened may be a refactor; any
        other is a requirement of its own, whoever waits beside it.
        """
        if req_id in self.opened:
            return
        self.opened[req_id] = first.no
        if not _opens_a_refactor(first):
            return
        self.may_be_a_refactor.add(req_id)
        if self.began:
            self.opened_under[req_id] = max(self.began, key=self.began.__getitem__)

    def owner(self, req_id: str) -> str | None:
        """Return the waiting requirement a slice is the refactor of; a slice that waits itself is no refactor.

        The wait it opened under still has to stand: one that ended, or
        began again after the slice opened, owns the slice no longer.
        """
        original = self.opened_under.get(req_id)
        if original is None or req_id in self.began:
            return None
        began = self.began.get(original)
        return original if began is not None and began < self.opened[req_id] else None

    def siblings(self, req_id: str) -> list[str]:
        """Return the slices that are the refactor of one waiting requirement, in the order they opened."""
        return [other for other in self.opened if self.owner(other) == req_id]

    def enter(self, req_id: str) -> None:
        """Record a prd-entry: a standing wait holds from its latest verdict, and the next verdict begins anew."""
        if req_id in self.began:
            self.began[req_id] = self.latest_verdict[req_id]
            self.entered_since.add(req_id)

    def start_triage(self, req_id: str, line: int) -> None:
        """Record the designer's dispatch-start: the verdict it ends in was decided from this line on."""
        self.triage_started.setdefault(req_id, line)

    def wait(self, req_id: str, line: int, *, consumed: bool) -> None:
        """Record a refactor-first verdict: the standing wait emitted again, or a wait begun by its dispatch.

        A wait begins where the designer's dispatch started, so the refactor
        that dispatch entered is the wait's on either side of the verdict.
        """
        emitted_again = req_id in self.began and req_id not in self.entered_since
        if consumed or not emitted_again:
            self.began[req_id] = self.triage_started.get(req_id, line)
            self._adopt_entered_since(req_id, line)
        self.latest_verdict[req_id] = line
        self.entered_since.discard(req_id)
        self.triage_started.pop(req_id, None)

    def _adopt_entered_since(self, req_id: str, verdict_line: int) -> None:
        """Place under a wait just begun the slices its dispatch opened before the verdict, unless a nearer wait holds them."""
        began = self.began[req_id]
        for slice_id in self.may_be_a_refactor:
            holder = self.opened_under.get(slice_id)
            if (
                slice_id != req_id
                and began < self.opened[slice_id] < verdict_line
                and self.began.get(holder or "", 0) < began
            ):
                self.opened_under[slice_id] = req_id

    def end(self, req_id: str) -> None:
        """Record a verdict other than refactor-first: the requirement waits no longer."""
        self.began.pop(req_id, None)
        self.entered_since.discard(req_id)
        self.triage_started.pop(req_id, None)


def _waits(log: Sequence[Entry], closed: RefactorClosed) -> _RefactorWaits:
    """Read the ledger in order into the waits standing at its end.

    A requirement waits while its latest design-block says refactor-first. A
    verdict emitted again moves no line while the refactor is still to come;
    one emitted after a refactor of the wait closed, or after a new
    prd-entry, begins a wait of its own. A wait begins at the designer's
    dispatch-start that led to its verdict, or at the verdict without one.
    """
    waits = _RefactorWaits()
    for index, entry in enumerate(log):
        req_id, record = entry.req_id, entry.record
        if not isinstance(req_id, str):
            continue
        waits.open(req_id, entry)
        if isinstance(record, PrdEntry):
            waits.enter(req_id)
        elif isinstance(record, DispatchStart) and record.author == DESIGNER:
            waits.start_triage(req_id, entry.no)
        elif isinstance(record, ConsultationResponse) and record.author == DESIGNER:
            waits.triage_started.pop(req_id, None)
        elif isinstance(record, DesignBlock) and record.verdict == REFACTOR_FIRST:
            consumed = any(
                closed(log[:index], sibling, req_id)
                for sibling in waits.siblings(req_id)
            )
            waits.wait(req_id, entry.no, consumed=consumed)
        elif isinstance(record, DesignBlock):
            waits.end(req_id)
    return waits


def _opens_a_refactor(first: Entry) -> bool:
    """Return whether a slice's first record is a prd-entry of the designer."""
    record = first.record
    return isinstance(record, PrdEntry) and record.author == DESIGNER


def refactor_owner(
    log: Sequence[Entry], req_id: str, closed: RefactorClosed
) -> str | None:
    """Return the waiting requirement a slice is the refactor of, or None when it is no one's.

    A slice belongs to the requirement whose wait stood nearest before the
    slice's first record, for as long as that wait stands. A requirement
    that waits itself is no refactor.
    """
    return _waits(log, closed).owner(req_id)


def refactor_siblings(
    log: Sequence[Entry], req_id: str, closed: RefactorClosed
) -> list[str]:
    """Return the slices that are the refactor of one waiting requirement, in the order they opened."""
    return _waits(log, closed).siblings(req_id)
