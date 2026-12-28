"""Decide the next pipeline step from the ledger, deterministically and fail-closed.

A middle layer over the ledger and the routing leaves (findings, tiers, roster, ladder,
scope_lock); never imports handoff.view.
"""

import dataclasses
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Literal, Protocol, TypeAlias, TypeVar, assert_never

from .findings import (
    ESCALATE_TAG,
    OWNER_ORDER,
    TRUNCATION_TAG,
    escalate_count,
    finding_owner,
    finding_shape_errors,
    owner_split,
    raw_findings,
)
from .ladder import (
    Ceiling,
    ReviewerLadder,
    ReviewPass,
    dissent_ceiling,
    dissents_below_bar,
    outstanding_dissent,
    prior_below_bar_dissent,
    reviewer_ladder,
)
from .ledger import (
    APPROVED,
    STANDING_HALTS,
    Entry,
    RefactorClosed,
    answered_elsewhere,
    answered_line,
    cycle_round,
    cycle_start,
    entry_at,
    failures_since,
    latest_answered,
    latest_of,
    owner_present_for,
    pending_human_requests,
    refactor_owner,
    refactor_siblings,
    superseded_design_block,
    targets_human,
    truncation_run,
    typed_log,
    unanswered_halt,
    unmatched_human_replies,
)
from .records import (
    DESIGNER,
    GRADER,
    HUMAN,
    IMPLEMENTER,
    OVERRIDE_RULE,
    PLANNER,
    PRODUCT,
    RETRY_CAP,
    REVIEW_ROUND_CAP,
    ROUTE_ENGINE,
    ROUTINE_IMPLEMENTER,
    SUBSTANTIVE_CLASSES,
    BuildFailure,
    BuildPass,
    ConsultationRequest,
    ConsultationResponse,
    DesignBlock,
    DesignDocAutofix,
    DispatchStart,
    GraderFeatures,
    GraderVerdict,
    HandoffRecord,
    HumanDecision,
    IntakeDecision,
    PrdAutofix,
    PrdEntry,
    ReviewFeedback,
    ReviewPlan,
    RouteDecision,
    UnknownRecord,
)
from .roster import (
    PassRoster,
    PlannerStep,
    RosterGap,
    auto_grade,
    pass_roster,
    reviewer_roster,
)
from .schema import LogEntry, SchemaError, load_schema, validate_record
from .scope_lock import OverrideSources, scope_lock_errors, unrecorded_row_errors
from .tiers import implementer_tier

DecisionKind: TypeAlias = Literal["dispatch", "blocked", "escalate"]
# The shape of every agent name a decision may carry; the route-decision
# schema holds its `next` items to the same pattern.
AGENT_NAME = re.compile(r"[a-z][a-z0-9]*(-[a-z0-9]+)*")

IMPLEMENTABLE_VERDICTS = frozenset({"covered", "minor", "new", "foundational"})
CONFLICTING_VERDICT = "conflicting"
REFACTOR_FIRST_VERDICT = "refactor-first"
REFACTOR_RESUME = "refactor-resume"
FEATURE_COMPLETE = "feature-complete"

_RecordT = TypeVar("_RecordT", bound=HandoffRecord)


# --- the decision ----------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Decision:
    """One route decision: its kind, rule, and reason, with the slice and payload the JSON carries."""

    kind: DecisionKind
    rule: str
    reason: str
    req_id: str | None = None
    next: tuple[str, ...] = ()
    errors: tuple[str, ...] = ()
    context: Mapping[str, object] = field(default_factory=dict)

    def as_json(self) -> dict[str, Any]:
        """Return the object `route` prints, keys in the order the contract fixes."""
        out: dict[str, Any] = {"decision": self.kind}
        if self.kind == "dispatch":
            out["next"] = list(self.next)
        out["rule"] = self.rule
        out["reason"] = self.reason
        if self.req_id:
            out["req_id"] = self.req_id
        if self.errors:
            out["errors"] = list(self.errors)
        if self.context:
            out["context"] = dict(self.context)
        return out


def dispatch(
    next_agents: Sequence[str],
    rule: str,
    reason: str,
    req_id: str | None,
    **context: object,
) -> Decision:
    """Build a dispatch decision naming the next agents."""
    return Decision("dispatch", rule, reason, req_id, tuple(next_agents), (), context)


def blocked(
    rule: str,
    reason: str,
    req_id: str | None = None,
    errors: list[str] | None = None,
    **context: object,
) -> Decision:
    """Build a blocked decision: the slice halts for the human."""
    return Decision("blocked", rule, reason, req_id, (), tuple(errors or ()), context)


def escalate(
    rule: str, reason: str, req_id: str | None = None, **context: object
) -> Decision:
    """Build an escalate decision: the coordinator judges the state."""
    return Decision("escalate", rule, reason, req_id, (), (), context)


# --- the route --------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class RouteInput:
    """Everything one route decision reads."""

    entries: Sequence[LogEntry]
    req_id: str | None
    schemas_dir: str
    layout: dict[str, Any]
    non_goal_delta: tuple[str, ...] | None


class GateChecker(Protocol):
    """The schema check every gating record passes before its row routes."""

    def errors(self, entry: Entry, record_type: str) -> list[str]:
        """Return the record's violations; a schema that fails to load is one."""
        ...


@dataclass(frozen=True, slots=True)
class SchemaGate:
    """The schema check loaded per record type from the schemas directory."""

    schemas_dir: str
    layout: dict[str, Any]

    def errors(self, entry: Entry, record_type: str) -> list[str]:
        """Schema-check one gating record; a schema that fails to load is a gate failure."""
        try:
            schema = load_schema(self.schemas_dir, record_type, self.layout)
        except SchemaError as exc:
            return [str(exc)]
        return validate_record(entry.raw, schema)


@dataclass(slots=True)
class SplitWalk:
    """The split entries Gate 1 accepted so far, and the first line the walk has not judged."""

    accepted: list[tuple[Entry, PrdEntry]] = field(default_factory=list)
    scanned: int = 0


@dataclass(frozen=True, slots=True)
class RouteContext:
    """The parsed log narrowed to one slice, with the gate and the decision forms."""

    log: tuple[Entry, ...]
    records: tuple[Entry, ...]
    req_id: str
    roster: tuple[str, ...]
    layout: dict[str, Any]
    non_goal_delta: tuple[str, ...] | None
    # The requirement waiting on this slice as its refactor, when there is one.
    waiting_original: str | None
    gate: GateChecker
    # Results that depend only on a ledger prefix, shared by every truncated
    # reading of this slice so the split walk stays linear.
    memo: dict[tuple[str, int, int], bool] = field(default_factory=dict, compare=False)
    split_walk: SplitWalk = field(default_factory=SplitWalk, compare=False)

    def latest(self, cls: type[_RecordT]) -> tuple[Entry, _RecordT] | None:
        """Return the slice's latest entry whose record is a `cls`."""
        return latest_of(self.records, cls)

    @property
    def by_line(self) -> dict[int, Entry]:
        """Return the slice's entries keyed by line number."""
        return {entry.no: entry for entry in self.records}

    def entry_at(self, pointer: object) -> Entry | None:
        """Return the slice entry a line pointer names, or None for a boolean or a missing line."""
        return entry_at(self.by_line, pointer)

    def gate_errors(self, entry: Entry, record_type: str) -> list[str]:
        """Return the gate's violations for one record of the slice."""
        return self.gate.errors(entry, record_type)

    def dispatch(
        self, next_agents: Sequence[str], rule: str, reason: str, **context: object
    ) -> Decision:
        """Dispatch the named agents for this slice."""
        return dispatch(next_agents, rule, reason, self.req_id, **context)

    def bounce(
        self,
        upstream: str,
        rule: str,
        reason: str,
        errors: list[str],
        **context: object,
    ) -> Decision:
        """Dispatch the producing agent with the exact gate errors."""
        return dispatch([upstream], rule, reason, self.req_id, errors=errors, **context)

    def blocked(
        self, rule: str, reason: str, errors: list[str] | None = None, **context: object
    ) -> Decision:
        """Halt this slice for the human."""
        return blocked(rule, reason, self.req_id, errors, **context)

    def escalate(self, rule: str, reason: str, **context: object) -> Decision:
        """Hand this slice to the coordinator's judgment."""
        return escalate(rule, reason, self.req_id, **context)


def route_decision(request: RouteInput, gate: GateChecker | None = None) -> Decision:
    """Decide the next step for one slice of the ledger."""
    checker = gate or SchemaGate(request.schemas_dir, request.layout)
    context = route_context(request, checker)
    if isinstance(context, Decision):
        return context
    decision = route_slice(context)
    decision = _original_decision(context, decision) or decision
    return _naming_what_is_owed(context, decision)


def _naming_what_is_owed(ctx: RouteContext, decision: Decision) -> Decision:
    """Name on a completed feature what the ledger still owes the other requirements and the owner."""
    # A reset of the ledger reads the answer: complete with nothing named is
    # a ledger no slice and no question still needs. A slice run without its
    # owner leaves open points in its records' notes, so its intake is named.
    if decision.rule != FEATURE_COMPLETE:
        return decision
    others = dict.fromkeys(
        entry.req_id
        for entry in ctx.log
        if isinstance(entry.req_id, str) and entry.req_id not in ("", ctx.req_id)
    )
    owed = {
        "unfinished_requirements": [
            req_id
            for req_id in others
            if route_slice(_requirement_context(ctx, req_id)).rule != FEATURE_COMPLETE
        ],
        "unanswered_human_requests": [
            entry.no for entry in pending_human_requests(ctx.log, superseding=False)
        ],
        "owner_absent_intakes": [
            entry.no
            for entry in ctx.log
            if isinstance(entry.record, IntakeDecision)
            and entry.record.owner_present is False
        ],
    }
    named = {name: value for name, value in owed.items() if value}
    return dataclasses.replace(decision, context={**decision.context, **named})


def _original_decision(ctx: RouteContext, decision: Decision) -> Decision | None:
    """Return what follows a completed slice that hands back to the requirement waiting on it.

    The designer re-triages under the original requirement, so what follows
    its refactor is the original's own decision: one record, where the
    named-start gate reads it, and a halt of the original when it holds one.
    Nothing else of one requirement decides for another.
    """
    original = ctx.waiting_original
    if decision.rule != REFACTOR_RESUME or original is None:
        return None
    return route_slice(_requirement_context(ctx, original))


def _requirement_context(ctx: RouteContext, req_id: str) -> RouteContext:
    """Return a context of its own for another requirement of the same ledger."""
    owner = refactor_owner(ctx.log, req_id, _refactor_closed(ctx))
    return _slice_context(ctx, ctx.log, req_id, owner)


def _refactor_closed(ctx: RouteContext) -> RefactorClosed:
    """Return the reading of a ledger prefix that says whether a slice had closed as a requirement's refactor."""

    def closed(prefix: Sequence[Entry], refactor: str, original: str) -> bool:
        before = _slice_context(ctx, tuple(prefix), refactor, original)
        return route_slice(before).rule == REFACTOR_RESUME

    return closed


def _slice_context(
    ctx: RouteContext, log: tuple[Entry, ...], req_id: str, waiting_original: str | None
) -> RouteContext:
    """Return a context for one slice of a ledger under the same roster, layout and gate.

    The memo and the split walk are per context: both hold results that
    depend on the requirement.
    """
    return RouteContext(
        log=log,
        records=tuple(entry for entry in log if entry.req_id == req_id),
        req_id=req_id,
        roster=ctx.roster,
        layout=ctx.layout,
        non_goal_delta=ctx.non_goal_delta,
        waiting_original=waiting_original,
        gate=ctx.gate,
    )


def route_context(request: RouteInput, gate: GateChecker) -> RouteContext | Decision:
    """Parse the log once and narrow it to the routed slice, or decide why that fails."""
    entries = request.entries
    if not entries:
        return escalate(
            "no-active-slice",
            "handoff log has no records; classify the request per the Agent Selection table",
        )
    log = typed_log(entries)
    # A halt holds its own requirement only: the human may open or resume
    # another one while it stands.
    req_id = request.req_id or entries[-1].raw.get("req_id")
    if not isinstance(req_id, str) or not req_id:
        return blocked(
            "missing-req-id", f"latest record (line {entries[-1].no}) carries no req_id"
        )
    records = tuple(entry for entry in log if entry.req_id == req_id)
    if not records:
        return blocked("unknown-req-id", f"no records for {req_id}", req_id)
    roster = reviewer_roster(request.layout)
    if roster.error or roster.roster is None:
        return blocked("layout-invalid", roster.error or "", req_id)
    unowned = RouteContext(
        log=log,
        records=records,
        req_id=req_id,
        roster=roster.roster,
        layout=request.layout,
        non_goal_delta=request.non_goal_delta,
        waiting_original=None,
        gate=gate,
    )
    owner = refactor_owner(log, req_id, _refactor_closed(unowned))
    return dataclasses.replace(unowned, waiting_original=owner)


def route_slice(ctx: RouteContext) -> Decision:
    """Route one slice through its rows in precedence order."""
    standing = _standing_halt_row(ctx)
    if standing is not None:
        return standing
    decision = (
        _human_pause(ctx)
        or _budget_row(ctx)
        or _escalate_row(ctx)
        or _last_record_row(ctx)
        or _truncation_row(ctx)
        or _pending_request_row(ctx)
        or _substantive_row(ctx)
    )
    return _answered_halt(ctx, decision) or _silent_repeat(ctx, decision) or decision


# --- the rows ---------------------------------------------------------------------

# One requirement's ceilings. Each recovery ladder is bounded on its own;
# these bound what the ladders compose into. Each counts from the human's
# latest answer to its own halt, so an answered ceiling lets the run go on.
DISPATCH_BUDGET = 150
BOUNCE_CAP = 3
RETRIAGE_CAP = 3
CONSULTATION_CAP = 5
SILENT_REPEATS = 3


def _standing_halt_row(ctx: RouteContext) -> Decision | None:
    """Hold a recorded halt until a human-decision record lets the run continue."""
    # Only a slice that records its decisions has a halt to hold. Whatever
    # an agent or root appends after the halt, the human's recorded answer
    # is what lifts it; the rows below then decide from the ledger as it stands.
    halt = unanswered_halt(ctx.records)
    if halt is None:
        return None
    record = halt.record
    assert isinstance(record, RouteDecision)
    return ctx.blocked(
        "halt-standing",
        f"the {record.rule} halt recorded at line {halt.no} stands until a "
        "human-decision record with outcome continue names that line; no agent "
        "record and no override lifts it",
        halt_line=halt.no,
        halt_rule=record.rule,
    )


def _answered_halt(ctx: RouteContext, decision: Decision) -> Decision | None:
    """Name a halt the human answered while no record has changed the state since."""
    # The answer lifts the halt once. Re-deciding the same halt from the same
    # ledger would make it stand again and ask the human twice, so the router
    # hands the answer to root instead: root records the dispatch the human
    # ordered. Any agent record or override after the answer is a new state.
    if decision.kind != "blocked" or decision.rule not in STANDING_HALTS:
        return None
    answered = latest_answered(ctx.records, decision.rule)
    if answered is None:
        return None
    halt, reply = answered
    if any(entry.no > halt.no and _changes_state(entry, halt) for entry in ctx.records):
        # A record after the halt is a state the human was not asked about.
        return None
    answer = reply.no
    return ctx.blocked(
        "halt-answered",
        f"the human answered the {decision.rule} halt at line {answer} and no record "
        "has changed the state since; root carries out the answer with route-override, "
        "or the run stays halted",
        answer_line=answer,
        halt_rule=decision.rule,
    )


def _changes_state(entry: Entry, halt: Entry) -> bool:
    """Return whether a record after a halt is a state the human's answer did not cover."""
    record = entry.record
    if isinstance(record, RouteDecision):
        return entry.author != ROUTE_ENGINE
    if isinstance(record, HumanDecision):
        # The human's own answers to this halt, a stop before the continue included.
        return record.halt_line != halt.no
    # A record that closes no dispatch is no new state.
    return not isinstance(record, DesignDocAutofix | PrdAutofix | UnknownRecord)


def _silent_repeat(ctx: RouteContext, decision: Decision) -> Decision | None:
    """Halt a dispatch decided again and again with no record between."""
    # An agent that returns without any record leaves the ledger as it was,
    # and the same decision follows. The recorded repeats are the only trace,
    # so the bound holds for a slice that records its decisions.
    if decision.kind != "dispatch":
        return None
    repeats = 0
    for entry in reversed(ctx.records):
        record = entry.record
        if isinstance(record, DesignDocAutofix | PrdAutofix | UnknownRecord):
            # A record that closes no dispatch does not make the agent heard.
            continue
        if not (
            isinstance(record, RouteDecision)
            and entry.author == ROUTE_ENGINE
            and record.decision == "dispatch"
            and record.rule == decision.rule
            and record.next == decision.next
        ):
            break
        repeats += 1
    if repeats < SILENT_REPEATS:
        return None
    return ctx.blocked(
        "dispatch-silent",
        f"{decision.rule} was decided {repeats} times in a row and no record followed; "
        "the dispatched agent returns nothing, so the human decides",
        silent=list(decision.next),
        repeated_rule=decision.rule,
    )


def _budget_row(ctx: RouteContext) -> Decision | None:
    """Halt a requirement whose dispatches passed the budget; valid progress without end is still a stop."""
    since = _counted_from(ctx, "dispatch-budget")
    dispatches = sum(
        1 for e in ctx.records if e.no > since and isinstance(e.record, DispatchStart)
    )
    if dispatches <= DISPATCH_BUDGET:
        return None
    return ctx.blocked(
        "dispatch-budget",
        f"{dispatches} dispatches recorded for this slice, past the budget of "
        f"{DISPATCH_BUDGET}; the human decides whether it continues",
        dispatches=dispatches,
    )


def _counted_from(ctx: RouteContext, rule: str) -> int:
    """Return the line a per-slice ceiling counts from: the slice's opening entry, or the human's answer to it."""
    return max(_slice_opening(ctx), answered_line(ctx.records, rule))


def _slice_opening(ctx: RouteContext) -> int:
    """Return the line of the first accepted prd-entry of the split slice in work, or 0 for an unsplit requirement."""
    # Only entries Gate 1 accepted open a slice: a bounced entry with
    # another index restarts no count.
    accepted = _accepted_entries(ctx, ctx.records[-1].no + 1)
    if not accepted:
        return 0
    index = _index_of(accepted[-1][1])
    return next(entry.no for entry, record in accepted if _index_of(record) == index)


def _human_pause(ctx: RouteContext) -> Decision | None:
    """Hold the sticky pause of an unanswered human consultation anywhere on the log."""
    # An owner-absent request holds no pause and never masks another's; a
    # request raised under a present owner holds until the human replies.
    pending = next(
        (
            entry
            for entry in pending_human_requests(ctx.log)
            if isinstance(entry.req_id, str)
            and owner_present_for(ctx.log, entry.req_id, entry.no)
        ),
        None,
    )
    if pending is None or pending is ctx.records[-1]:
        return None
    request = pending.record
    assert isinstance(request, ConsultationRequest)
    req_id = pending.req_id
    reason = (
        f"consultation-request at line {pending.no} targets the human and "
        "has no response; the pause resolves only through the human's "
        'reply transcribed as the consultation-response (author "human") '
        "— a later record never supersedes it"
    )
    context: dict[str, object] = {
        "requester": request.author,
        "question": request.question,
    }
    answered = answered_elsewhere(ctx.log, pending)
    if answered is not None:
        reason += (
            f"; the human's later response answered the question at line {answered.no}, "
            f"and the question at line {pending.no} is a separate one still open"
        )
        context["answered_line"] = answered.no
    errors: list[str] = []
    unmatched = unmatched_human_replies(ctx.log, pending)
    if unmatched:
        # A reply was recorded and closed nothing: the halt names why, so
        # the transcription is redone and not the conversation.
        reply = unmatched[-1]
        named = reply.raw.get("in_response_to")
        errors.append(
            f"consultation-response at line {reply.no}: in_response_to ({named}) "
            "does not point at a consultation-request put to the human; the "
            f"question at line {pending.no} is still open"
        )
        reason += (
            f"; the response at line {reply.no} names no such question and is "
            f"re-recorded with in_response_to {pending.no}"
        )
        context["unmatched_response_line"] = reply.no
    return blocked(
        "human-consultation",
        reason,
        req_id if isinstance(req_id, str) else None,
        errors,
        **context,
    )


# Records that close no dispatch and state nothing an agent decided: the
# engine's decision, the human's answer, a root-applied autofix, an unknown
# type. A grader or consultation record before them still decides.
_INERT_RECORDS = (
    RouteDecision,
    HumanDecision,
    DesignDocAutofix,
    PrdAutofix,
    UnknownRecord,
)


def _last_record_row(ctx: RouteContext) -> Decision | None:
    """Route on the slice's last agent record when its type alone decides."""
    # The engine's own decision and the human's answer are not the state
    # they were written about: recording a decision never changes the next.
    last = next(
        entry
        for entry in reversed(ctx.records)
        if not isinstance(entry.record, _INERT_RECORDS) or entry is ctx.records[0]
    )
    match last.record:
        case ConsultationRequest() as request:
            return _consultation_dispatch(ctx, last, request)
        case ConsultationResponse() as response:
            return _consultation_return(ctx, last, response)
        # A grader record closes or continues only a slice whose review
        # earned the grading; any other is no decision, and the rows below
        # route on what the slice still owes.
        case GraderVerdict(verdict=verdict):
            return _graded_row(ctx, verdict) if _grading_earned(ctx, last.no) else None
        case GraderFeatures():
            return _features_row(ctx) if _grading_earned(ctx, last.no) else None
        case (
            BuildPass()
            | BuildFailure()
            | ReviewFeedback()
            | ReviewPlan()
            | DesignBlock()
            | PrdEntry()
            | IntakeDecision()
            | DispatchStart()
            | DesignDocAutofix()
            | PrdAutofix()
            | RouteDecision()
            | HumanDecision()
            | UnknownRecord()
        ):
            return None
        case _ as unreachable:
            assert_never(unreachable)


def _features_row(ctx: RouteContext) -> Decision:
    """Send the grader back for its verdict, or halt one that keeps stopping at its features."""
    return _grader_stall(ctx) or ctx.dispatch(
        [GRADER],
        "grade-continue",
        "grader-features recorded without a grader-verdict; re-dispatch the change-grader",
    )


def _grader_stall(ctx: RouteContext) -> Decision | None:
    """Halt a grader that keeps recording features and never its verdict."""
    build = ctx.latest(BuildPass)
    since = max(
        build[0].no if build is not None else 0,
        answered_line(ctx.records, "grader-stalled"),
    )
    partial = sum(
        1 for e in ctx.records if e.no > since and isinstance(e.record, GraderFeatures)
    )
    if partial <= BOUNCE_CAP:
        return None
    return ctx.blocked(
        "grader-stalled",
        f"the change-grader recorded its features {partial} times and no verdict; "
        "append the escalation and stop",
        stalled=[GRADER],
    )


def _grading_earned(ctx: RouteContext, line: int) -> bool:
    """Return whether the slice, read up to a grader record, had reached grading or completion."""
    truncated = dataclasses.replace(
        ctx,
        log=tuple(entry for entry in ctx.log if entry.no < line),
        records=tuple(entry for entry in ctx.records if entry.no < line),
    )
    if not truncated.records:
        return False
    return (
        _grading_ordered(truncated) or _review_state(truncated).rule in _GRADING_RULES
    )


# The review states an order to grade may overrule: the roster reported, or
# a reviewer stalled, and what is open is dissent or a finding. An escalate
# halt is not one: its answer comes first.
_OVERRULED_RULES = frozenset(
    {
        "process-findings",
        "autofix-only-round",
        "outstanding-dissent",
        "reviewer-empty-findings",
        "review-non-convergence",
        "reviewer-stalled",
    }
)


def _grading_ordered(ctx: RouteContext) -> bool:
    """Return whether a recorded override sent the grader past the reviews of the slice's latest build-pass."""
    # The record form of a human overruling the reviews: root records the
    # override on the human's order, and the verdict that follows closes.
    # The order is for the build it followed, so a newer requirement, design
    # or failure voids it. It overrules reviews; it does not replace them.
    build = ctx.latest(BuildPass)
    if build is None or _stale_inputs(ctx, build[0].no) is not None:
        return False
    for entry in ctx.records:
        record = entry.record
        if (
            entry.no > build[0].no
            and isinstance(record, RouteDecision)
            and record.rule == OVERRIDE_RULE
            and GRADER in record.next
        ):
            before = dataclasses.replace(
                ctx,
                log=tuple(e for e in ctx.log if e.no < entry.no),
                records=tuple(e for e in ctx.records if e.no < entry.no),
            )
            if _review_state(before).rule in _OVERRULED_RULES:
                return True
    return False


def _graded_row(ctx: RouteContext, verdict: str | None) -> Decision:
    """Close the slice on its grader verdict, or resume the refactor it unblocked."""
    if ctx.waiting_original is not None:
        return ctx.dispatch(
            [DESIGNER],
            "refactor-resume",
            "refactor slice complete; re-triage the original slice with supersedes_record_at",
            original_req_id=ctx.waiting_original,
            verdict=verdict,
        )
    reason = "change-grader recorded its advisory verdict; human merge decision"
    if not _built_since_latest_entry(ctx):
        # A verdict with no build-pass behind it grades nothing; it never
        # continues a split.
        return ctx.blocked("feature-complete", reason, verdict=verdict)
    return _slice_closed(ctx, reason, verdict=verdict)


def _built_since_latest_entry(ctx: RouteContext) -> bool:
    """Return whether a build-pass follows the slice's latest prd-entry."""
    latest = ctx.latest(PrdEntry)
    since = latest[0].no if latest is not None else 0
    return any(
        entry.no > since and isinstance(entry.record, BuildPass)
        for entry in ctx.records
    )


def _slice_closed(
    ctx: RouteContext, reason: str, verdict: str | None = None
) -> Decision:
    """Dispatch the planned next slice of a re-split, or close the feature for the human."""
    plan = _slice_plan(ctx)
    context: dict[str, Any] = {}
    if verdict is not None:
        context["verdict"] = verdict
    if plan is not None:
        index, count = plan
        return ctx.dispatch(
            [PRODUCT],
            "next-slice",
            f"slice {index} of {count} is graded; the product expert authors slice "
            f"{index + 1} on the working tree, same req_id",
            slice_index=index,
            slice_count=count,
            **context,
        )
    return ctx.blocked("feature-complete", reason, **context)


# The most slices one requirement may be split into; the prd-entry schema
# caps the field the same way, and the walk re-checks it so a raw write
# cannot plan past it.
SLICE_CAP = 9

# The rules under which a truncated ledger reads as a closed slice: the
# roster approved (grading on, awaiting or holding the verdict), or the
# router already moved past the slice.
_CLOSED_RULES = frozenset({"grade", "grade-continue", "feature-complete", "next-slice"})
# The review-state rules that mean every roster reviewer approved the latest build.
_GRADING_RULES = frozenset({"grade", "feature-complete", "next-slice", REFACTOR_RESUME})


def _slice_plan(ctx: RouteContext) -> tuple[int, int] | None:
    """Return (index, count) when the slice's accepted entries plan a next slice, else None."""
    accepted = _accepted_entries(ctx, ctx.records[-1].no + 1)
    latest = ctx.latest(PrdEntry)
    if not accepted or latest is None or latest[0] is not accepted[-1][0]:
        return None
    last = accepted[-1][1].slice_of
    assert last is not None and isinstance(last.index, int) and isinstance(last.of, int)
    return (last.index, last.of) if last.index < last.of else None


def _accepted_entries(ctx: RouteContext, before: int) -> list[tuple[Entry, PrdEntry]]:
    """Return the slice's split entries Gate 1 accepted, in order, before a line.

    An entry the gate bounced never binds a later one: the walk re-derives
    the accepted sequence, so a correction after a bounce is judged against
    the entries that stood, not against the mistake.
    """
    # The accepted sequence before a line depends on the records before that
    # line alone, so every context cut from this ledger shares one walk.
    walk = ctx.split_walk
    for entry in ctx.records:
        if entry.no >= before:
            break
        if entry.no < walk.scanned:
            continue
        # Marked before the entry is judged: judging it routes a prefix of
        # the ledger, which reads the entries already walked.
        walk.scanned = entry.no + 1
        record = entry.record
        if not isinstance(record, PrdEntry) or record.slice_of is None:
            continue
        if _slice_sequence_defect(ctx, [*walk.accepted, (entry, record)]) is None:
            walk.accepted.append((entry, record))
    return [pair for pair in walk.accepted if pair[0].no < before]


def _slice_sequence_defect(
    ctx: RouteContext, planned: Sequence[tuple[Entry, PrdEntry]]
) -> str | None:
    """Name the defect the last entry of a split sequence introduces, or None.

    The product expert authors every planned entry, the indexes climb by
    exactly one from 1, and the count never grows: a split can end early
    by shrinking `of` to the current index, never widen. An entry may
    repeat the current index while that slice is still open, the PRD fix
    round, never once the slice has closed.
    """
    if not planned:
        return None
    entry, record = planned[-1]
    shape = _slice_shape_defect(entry, record)
    if shape is not None or len(planned) == 1:
        return shape or _index_defect(entry, _index_of(record), 1)
    previous_entry, previous = planned[-2]
    previous_index, count = _index_of(previous), _count_of(previous)
    index, of = _index_of(record), _count_of(record)
    if of > count:
        return (
            f"prd-entry at line {entry.no} widens the slice count from {count} to {of}"
        )
    if index != previous_index:
        return _index_defect(entry, index, previous_index + 1)
    closed = _slice_closed_between(ctx, previous_entry.no, entry.no)
    return (
        f"prd-entry at line {entry.no} declares slice {index} again after it closed"
        if closed
        else None
    )


def _index_defect(entry: Entry, index: int, expected: int) -> str | None:
    """Name an index that is not the one the sequence expects, or None."""
    if index != expected:
        return f"prd-entry at line {entry.no} declares slice {index}; slice {expected} was expected"
    return None


def _index_of(record: PrdEntry) -> int:
    """Return a well-formed planned entry's slice index."""
    assert record.slice_of is not None and isinstance(record.slice_of.index, int)
    return record.slice_of.index


def _count_of(record: PrdEntry) -> int:
    """Return a well-formed planned entry's slice count."""
    assert record.slice_of is not None and isinstance(record.slice_of.of, int)
    return record.slice_of.of


def _slice_shape_defect(entry: Entry, record: PrdEntry) -> str | None:
    """Name a planned entry's author or field defect, or None when its slice_of is well formed."""
    slice_of = record.slice_of
    assert slice_of is not None
    index, of = slice_of.index, slice_of.of
    if record.author != PRODUCT:
        return f"prd-entry at line {entry.no} carries slice_of but is not product-expert authored"
    if (
        not isinstance(index, int)
        or not isinstance(of, int)
        or of < 1
        or index > of
        or of > SLICE_CAP
    ):
        return f"prd-entry at line {entry.no} carries a malformed slice_of"
    return None


def _slice_closed_between(ctx: RouteContext, start: int, end: int) -> bool:
    """Return whether the slice closed strictly between two lines, by the router's own completion rule."""
    window = [entry for entry in ctx.records if start < entry.no < end]
    if any(isinstance(entry.record, GraderVerdict) for entry in window):
        return True
    if not any(isinstance(entry.record, BuildPass) for entry in window):
        return False
    key = ("closed", start, min(end, ctx.records[-1].no + 1))
    cached = ctx.memo.get(key)
    if cached is not None:
        return bool(cached)
    truncated = dataclasses.replace(
        ctx,
        log=tuple(entry for entry in ctx.log if entry.no < end),
        records=tuple(entry for entry in ctx.records if entry.no < end),
    )
    closed = _review_state(truncated).rule in _CLOSED_RULES
    ctx.memo[key] = closed
    return closed


def _truncation_row(ctx: RouteContext) -> Decision | None:
    """Recover a dispatch-start that no substantive record followed."""
    latest_start = ctx.latest(DispatchStart)
    if latest_start is None:
        return None
    grader_line = max(
        (
            e.no
            for e in ctx.records
            if isinstance(e.record, GraderVerdict | GraderFeatures)
        ),
        default=0,
    )
    followed = max(
        _line_of_entry(_latest_substantive(ctx)),
        _line_of_entry(_entry_of(ctx.latest(ConsultationRequest))),
        _line_of_entry(_entry_of(ctx.latest(ConsultationResponse))),
        grader_line,
    )
    if latest_start[0].no <= followed:
        return None
    author = latest_start[1].author
    if author == IMPLEMENTER:
        return _truncation_state(ctx)
    if author in ctx.roster or author == PLANNER:
        return _review_state(ctx)
    if author in (PRODUCT, DESIGNER):
        return _expert_stall(ctx, author, followed)
    return ctx.escalate(
        "truncation-undefined",
        f"dispatch-start from {author} with no subsequent substantive record; no recovery row is defined for this agent",
        author=author,
    )


def _expert_stall(ctx: RouteContext, author: str, followed: int) -> Decision:
    """Re-dispatch an expert that started and closed nothing, once; halt when the retry closed nothing either."""
    # The same single retry a silent reviewer earns. Without it the owners
    # that wait behind a product-first findings round would never run.
    since = max(followed, answered_line(ctx.records, "expert-stalled"))
    if truncation_run(ctx.records, since, author) > 1:
        return ctx.blocked(
            "expert-stalled",
            f"{author} appended no record after a retry; append the escalation and stop",
            stalled=[author],
        )
    note = (
        "Your previous run returned without appending its closing record. "
        "Append it in this dispatch."
    )
    # The retry is the dispatch the expert was sent on: the decision the
    # ledger yields without the silent start, with its context kept.
    sent = _pending_request_row(ctx) or _substantive_row(ctx)
    if sent.kind == "dispatch" and sent.next == (author,):
        earlier = sent.context.get("prompt_note")
        context = {
            **sent.context,
            "prompt_note": f"{earlier} {note}" if isinstance(earlier, str) else note,
            "retry_of": sent.rule,
        }
        return dataclasses.replace(
            sent,
            rule="expert-stall-retry",
            reason=f"{author} started and appended no record; re-dispatch it once",
            context=context,
        )
    return ctx.dispatch(
        [author],
        "expert-stall-retry",
        f"{author} started and appended no record; re-dispatch it once",
        prompt_note=note,
    )


def _pending_request_row(ctx: RouteContext) -> Decision | None:
    """Dispatch the latest consultation-request that no response answers and its author has not moved past."""
    latest = _latest_substantive(ctx)
    answered_through = _line_of_entry(latest)
    returning = latest is not None and isinstance(latest.record, ConsultationResponse)
    for entry in reversed(ctx.records):
        request = entry.record
        if not isinstance(request, ConsultationRequest):
            continue
        if (request.target == HUMAN or returning) and entry.no < answered_through:
            # The human pause and its owner-absent release are the rows above;
            # a later response returns to its own requester first.
            continue
        if _request_open(ctx, entry):
            return _consultation_dispatch(ctx, entry, request)
    return None


def _request_open(ctx: RouteContext, request: Entry) -> bool:
    """Return whether a consultation-request still waits for its target."""
    # Another agent's record landing after the request does not answer it:
    # agents dispatched together write in any order.
    for later in ctx.records:
        if later.no <= request.no:
            continue
        record = later.record
        if later.author == request.author and isinstance(record, SUBSTANTIVE_CLASSES):
            return False
        if not isinstance(record, ConsultationResponse):
            continue
        if record.in_response_to == request.no:
            return False
        named = ctx.entry_at(record.in_response_to)
        if not (
            named is not None
            and isinstance(named.record, ConsultationRequest)
            and named.author != request.author
        ):
            # An older request under a later response belongs to a closed
            # exchange, unless that response answers another author's question.
            return False
    return True


def _substantive_row(ctx: RouteContext) -> Decision:
    """Route on the latest substantive record of the slice."""
    entry = _latest_substantive(ctx)
    if entry is None:
        return ctx.escalate(
            "no-substantive-record",
            "records exist but none is substantive; classify the state manually",
        )
    decision: Decision
    match entry.record:
        case BuildPass() | ReviewFeedback() | ReviewPlan():
            decision = _review_state(ctx)
        case BuildFailure():
            decision = _build_failure_state(ctx)
        case DesignBlock() as block:
            decision = _product_entry_gate(ctx) or _design_block_row(ctx, entry, block)
        case PrdEntry() as prd_entry:
            decision = _prd_entry_row(ctx, entry, prd_entry)
        case ConsultationResponse() as response:
            decision = _consultation_return(ctx, entry, response)
        case IntakeDecision():
            decision = _intake_row(ctx, entry)
        case (
            DispatchStart()
            | ConsultationRequest()
            | GraderVerdict()
            | GraderFeatures()
            | DesignDocAutofix()
            | PrdAutofix()
            | RouteDecision()
            | HumanDecision()
            | UnknownRecord()
        ):
            # Unreachable through the substantive selection; the arm keeps the
            # match exhaustive and the runtime fallback closed.
            decision = ctx.escalate(
                "unroutable-state",
                f"latest substantive record type '{entry.type_name}' matched no table row",
            )
        case _ as unreachable:
            assert_never(unreachable)
    return decision


def _latest_substantive(ctx: RouteContext) -> Entry | None:
    return next(
        (e for e in reversed(ctx.records) if isinstance(e.record, SUBSTANTIVE_CLASSES)),
        None,
    )


def _line_of_entry(entry: Entry | None) -> int:
    return entry.no if entry else 0


def _entry_of(found: tuple[Entry, HandoffRecord] | None) -> Entry | None:
    return found[0] if found else None


# --- the review phase -------------------------------------------------------------


def _review_state(ctx: RouteContext) -> Decision:
    """Route the phase after a build-pass: reviews, findings, grading, completion."""
    build_pass = ctx.latest(BuildPass)
    if build_pass is None:
        return ctx.escalate(
            "review-without-build-pass",
            "review activity with no build-pass record for this slice",
        )
    build_pass_line = build_pass[0].no
    unfit = (
        _escalate_row(ctx)
        or _stale_inputs(ctx, build_pass_line)
        or _build_pass_gate(ctx, build_pass[0])
    )
    if unfit is not None:
        return unfit
    roster = pass_roster(ctx.records, build_pass_line, ctx.roster, ctx.layout)
    if isinstance(roster, PlannerStep):
        return _planner_decision(ctx, roster)
    review = _review_pass(ctx, build_pass_line, roster)
    ladder = reviewer_ladder(review)
    decision = _ladder_decision(ctx, review, ladder) or _feedback_gate(
        ctx, review, ladder.feedback
    )
    if decision is not None:
        return decision
    verdicts = {
        reviewer: entry.record
        for reviewer, entry in ladder.feedback.items()
        if isinstance(entry.record, ReviewFeedback)
    }
    return (
        _ceiling_decision(ctx, review, verdicts)
        or _findings_dispatch(ctx, review, verdicts)
        or _outstanding_dissent_decision(ctx, review)
        or _completion(ctx, review)
    )


def _build_pass_gate(ctx: RouteContext, entry: Entry) -> Decision | None:
    """Bounce a build-pass that fails its gate; None when it passes."""
    errors = ctx.gate_errors(entry, "build-pass")
    if not errors:
        return None
    return _bounce_cap(ctx, entry, "build-record-invalid", errors) or ctx.bounce(
        IMPLEMENTER,
        "build-record-invalid",
        f"build-pass at line {entry.no} failed its gate; re-dispatch the implementer",
        errors,
    )


def _stale_inputs(ctx: RouteContext, build_pass_line: int) -> Decision | None:
    """Return the decision of an upstream record the build under review does not answer, or None."""
    # A late review record must not revive a build that a newer requirement,
    # a newer or rejected design, or a later failure has overtaken. Each such
    # record routes as it would have as the latest one.
    prd = ctx.latest(PrdEntry)
    design = ctx.latest(DesignBlock)
    design_line = design[0].no if design is not None else 0
    # A human intake after the latest entry is an instruction no entry has
    # taken up: it routes as the intake it is, whatever landed after it.
    intake = ctx.latest(IntakeDecision)
    if intake is not None and intake[0].no > (prd[0].no if prd is not None else 0):
        return _intake_row(ctx, intake[0])
    # A designer-authored entry opens a refactor sibling, which has no
    # triage of its own to wait for.
    if prd is not None and prd[0].no > design_line and prd[1].author != DESIGNER:
        return _prd_entry_row(ctx, prd[0], prd[1])
    stood = _product_entry_gate(ctx)
    if stood is not None:
        return stood
    if design is not None:
        gated = _design_block_row(ctx, design[0], design[1])
        # Gate 2 sends every design-block to the implementer, so a block
        # after the build is one the build does not carry.
        if gated.rule != "design-approved" or design_line > build_pass_line:
            return gated
    failure = ctx.latest(BuildFailure)
    if failure is not None and failure[0].no > build_pass_line:
        return _build_failure_state(ctx)
    return None


def _product_entry_gate(ctx: RouteContext) -> Decision | None:
    """Return the Gate 1 bounce of the latest product-authored prd-entry, or None when it passes or none exists.

    The gate holds wherever the entry sits: a design, a build, or a
    consultation recorded after it never carries it past its gate.
    """
    latest = next(
        (
            entry
            for entry in reversed(ctx.records)
            if isinstance(entry.record, PrdEntry) and entry.record.author != DESIGNER
        ),
        None,
    )
    if latest is None or not isinstance(latest.record, PrdEntry):
        return None
    # The scope lock compares the working tree with the last commit. Its
    # check of each override holds only while the entry is the latest
    # record: once the change is committed, a re-run would bounce a slice
    # that passed. A changed row no override names is refused wherever the
    # entry sits, and a committed change leaves no such row. The rows are
    # the working tree's, so an override on any entry of the log counts. A
    # baseline git cannot read refuses nothing here: it would bounce a slice
    # that passed its gate.
    errors = (
        ctx.gate_errors(latest, "prd-entry")
        or unrecorded_row_errors(_overridden_rows(ctx), ctx.non_goal_delta or ())
        or _slice_continuity_errors(ctx, latest, latest.record)
    )
    if not errors:
        return None
    return _bounce_cap(ctx, latest, "prd-gate-failed", errors) or ctx.bounce(
        PRODUCT,
        "prd-gate-failed",
        f"prd-entry at line {latest.no} failed its gate; re-dispatch upstream",
        errors,
    )


def _overridden_rows(ctx: RouteContext) -> set[str]:
    """Return the Non-Goals rows a scope override on the log names."""
    return {
        override.non_goal_id
        for entry in ctx.log
        if isinstance(entry.record, PrdEntry)
        for override in entry.record.scope_overrides or ()
        if override.non_goal_id
    }


def _bounce_cap(
    ctx: RouteContext, entry: Entry, rule: str, errors: list[str]
) -> Decision | None:
    """Halt when the record's author has failed the same gate past the cap; None while a bounce may still settle it."""
    # A bounce is a re-dispatch: a record counts when a fresh start of its
    # author, or a recorded decision naming the author, separates it from
    # the one before. Several entries appended in one dispatch, a split's
    # slices say, are one attempt. The engine's review-plan follows every
    # build-pass and breaks no run.
    # An earlier record counts as bounced unless the record says otherwise:
    # the engine recorded decisions after it, and none carries this gate's
    # rule. Such a record passed its gate, and the run ends before it. With
    # no engine decision after it, nothing is known and it counts.
    floor = answered_line(ctx.records, "bounce-non-convergence")
    run, fresh = 0, True
    decided: set[str | None] = set()
    # The run is the bounced record's: a late record after it ends nothing,
    # and nothing at or before an answered halt counts.
    within = (e for e in reversed(ctx.records) if floor < e.no <= entry.no)
    for earlier in within:
        record = earlier.record
        if type(record) is type(entry.record):
            if not fresh or (decided and rule not in decided):
                break
            run, fresh = run + 1, False
            decided = set()
        elif isinstance(record, DispatchStart):
            fresh = fresh or earlier.author == entry.author
        elif isinstance(record, RouteDecision):
            fresh = fresh or _names(record, entry.author)
            if earlier.author == ROUTE_ENGINE:
                decided.add(record.rule)
        elif isinstance(record, SUBSTANTIVE_CLASSES) and not isinstance(
            record, ReviewPlan
        ):
            break
    if run <= BOUNCE_CAP:
        return None
    return ctx.blocked(
        "bounce-non-convergence",
        f"{rule}: {run} records of this type in a row, each bounced at its gate; "
        "append the escalation and stop",
        errors,
    )


def _names(decision: RouteDecision, author: object) -> bool:
    """Return whether a recorded dispatch names an author; the routine variant writes as the implementer."""
    return decision.decision == "dispatch" and any(
        agent == author or (author == IMPLEMENTER and agent == ROUTINE_IMPLEMENTER)
        for agent in decision.next
    )


def _review_pass(
    ctx: RouteContext, build_pass_line: int, roster: PassRoster
) -> ReviewPass:
    """Assemble the current pass from the slice's cycle and the resolved roster."""
    start = _cycle_start(ctx)
    return ReviewPass(
        ctx.records,
        build_pass_line,
        start,
        cycle_round(ctx.records, start, build_pass_line, ctx.roster),
        roster.reviewers,
        roster.gap,
        ctx.roster,
    )


def _cycle_start(ctx: RouteContext) -> int:
    """Return the line the slice's review cycle counts from, with only the entries Gate 1 accepted opening a slice."""
    accepted = _accepted_entries(ctx, ctx.records[-1].no + 1)
    return cycle_start(ctx.records, {entry.no for entry, _ in accepted})


def _planner_decision(ctx: RouteContext, step: PlannerStep) -> Decision:
    """Turn the planner's ladder step into its dispatch, bounce, or halt."""
    match step.kind:
        case "plan-gray-invalid":
            return ctx.bounce(
                PLANNER,
                "plan-gray-invalid",
                f"review-plan at line {step.plan_line} is gray but not engine-authored; only the engine defers",
                ["review-planner emitted risk 'gray'; it must resolve to low or high"],
            )
        case "plan-gray":
            return ctx.dispatch(
                [PLANNER],
                "plan-gray",
                "review-plan is gray; dispatch the review-planner to resolve the roster",
            )
        case "planner-stall-retry":
            return ctx.dispatch(
                [PLANNER],
                "planner-stall-retry",
                "review-planner returned without a plan; re-dispatch once",
            )
        case "planner-stalled":
            return ctx.blocked(
                "planner-stalled",
                "review-planner produced no plan after the stall retry; resolve manually",
            )
        case "plan-roster-invalid":
            return ctx.bounce(
                PLANNER,
                "plan-roster-invalid",
                f"review-plan at line {step.plan_line} from the planner names no roster; "
                "it must name a non-empty subset of the full roster",
                ["review-planner emitted a plan with no roster field"],
            )
        case _ as unreachable:
            assert_never(unreachable)


def _ladder_decision(
    ctx: RouteContext, review: ReviewPass, ladder: ReviewerLadder
) -> Decision | None:
    """Dispatch or block on the reviewer ladder; None when every reviewer has current feedback."""
    if ladder.stalled:
        return ctx.blocked(
            "reviewer-stalled",
            "reviewer(s) produced no current review-feedback record after the stall retry; append the escalation and stop",
            stalled=list(ladder.stalled),
        )
    round_context = review.round_context()
    if ladder.undispatched and not ladder.feedback and not ladder.retry_once:
        return ctx.dispatch(
            review.reviewers,
            "reviews-needed",
            _reviews_needed_reason(review.roster_gap),
            **round_context,
        )
    if ladder.retry_once:
        return ctx.dispatch(
            [*ladder.retry_once, *ladder.undispatched],
            "reviewer-stall-retry",
            "reviewer(s) returned without a current review-feedback record; re-dispatch once per the Reviewer Stall Check",
            **round_context,
        )
    if ladder.undispatched:
        return ctx.dispatch(
            ladder.undispatched,
            "reviews-needed",
            "roster reviewer(s) have not been dispatched since build-pass",
            **round_context,
        )
    return None


def _reviews_needed_reason(gap: RosterGap | None) -> str:
    """Name the fail-closed gap so a full battery is never mistaken for a deliberate one."""
    match gap:
        case "no-plan":
            return "build-pass gated with no review-plan on record; fail-closed to the full battery"
        case "invalid-plan":
            return (
                "build-pass gated on a review-plan with an empty or unknown "
                "roster; fail-closed to the full battery"
            )
        case "unauthored-plan":
            return (
                "build-pass gated on a review-plan neither the engine nor a "
                "dispatched planner authored; fail-closed to the full battery"
            )
        case None:
            return "build-pass gated; dispatch the resolved pass roster in parallel"
        case _ as unreachable:
            assert_never(unreachable)


def _feedback_gate(
    ctx: RouteContext, review: ReviewPass, feedback: Mapping[str, Entry]
) -> Decision | None:
    """Bounce the first reviewer whose feedback fails Gate 4; block a repeated below-bar dissent."""
    for reviewer, entry in feedback.items():
        errors = ctx.gate_errors(entry, "review-feedback")
        findings = raw_findings(entry)
        errors.extend(finding_shape_errors(entry, findings))
        if dissents_below_bar(review, entry, findings):
            if prior_below_bar_dissent(review, reviewer, entry):
                return ctx.blocked(
                    "review-non-convergence",
                    "reviewer re-dissented below the critical-only bar after its "
                    "bounce; the human settles the severity disagreement",
                    cause="bounce-repeat",
                    reviewer=reviewer,
                    round=review.round_no,
                )
            errors.append(
                f"non-critical dissent on a critical-only round (round {review.round_no}): a "
                "defect that must not merge is severity critical; residual polish "
                "rides recommendations on an approved verdict; a question rides "
                "clarify, a human decision rides escalate"
            )
        if errors:
            return ctx.bounce(
                reviewer,
                "review-record-invalid",
                f"review-feedback at line {entry.no} failed its gate; re-dispatch the reviewer",
                errors,
                **review.round_context(),
            )
    return None


def _ceiling_decision(
    ctx: RouteContext, review: ReviewPass, verdicts: Mapping[str, ReviewFeedback]
) -> Decision | None:
    """Stop a pass that is not converging, naming the cause the ladder found."""
    ceiling = dissent_ceiling(review, verdicts)
    if ceiling is None:
        return None
    match ceiling.cause:
        case "empty-findings":
            return ctx.dispatch(
                list(ceiling.reviewers),
                "reviewer-empty-findings",
                "non-approved verdict with no findings is not actionable; re-dispatch the reviewer",
                **review.round_context(),
            )
        case "pass-churn":
            return ctx.blocked(
                "review-non-convergence",
                "a reviewer dissented three times within one pass; the within-pass "
                "loop is not converging and the human decides",
                cause="pass-churn",
                round=review.round_no,
                dissenters=list(ceiling.reviewers),
            )
        case "round-cap":
            return _round_cap_block(ctx, review, ceiling)
        case "truncation-run":
            return ctx.blocked(
                "review-non-convergence",
                "three consecutive passes carried truncation-only dissent; the "
                "reviewer budget does not fit this surface — the human "
                "re-sizes the slice or re-triages",
                cause="truncation-run",
                round=review.round_no,
                dissenters=list(ceiling.reviewers),
            )
        case _ as unreachable:
            assert_never(unreachable)


def _round_cap_block(
    ctx: RouteContext, review: ReviewPass, ceiling: Ceiling
) -> Decision:
    """Block for the human once substantive dissent outlives the fix rounds a cycle buys."""
    context: dict[str, Any] = {
        "cause": "round-cap",
        "round": review.round_no,
        "dissenters": list(ceiling.reviewers),
    }
    if ceiling.escalate_findings:
        context["escalate_findings"] = ceiling.escalate_findings
    return ctx.blocked(
        "review-non-convergence",
        f"substantive dissent after {REVIEW_ROUND_CAP} fix rounds in this "
        "review cycle; the human decides — overrule, fix by hand, or "
        "order a re-triage (a superseding design-block resets the cycle)",
        **context,
    )


def _findings_dispatch(
    ctx: RouteContext, review: ReviewPass, verdicts: Mapping[str, ReviewFeedback]
) -> Decision | None:
    """Dispatch dissenting findings to their artifact owners; None when every verdict approves cleanly."""
    non_approved = {r: fb for r, fb in verdicts.items() if fb.verdict != APPROVED}
    escalate_tags = escalate_count(verdicts)
    carriers = _escalate_carriers(ctx, review.build_pass_line)
    answer = _escalate_answer(ctx, review.build_pass_line)
    if not non_approved:
        return None
    split = owner_split(verdicts, non_approved)
    owners = [o for o in OWNER_ORDER if o in split.owners]
    if not owners:
        return ctx.escalate(
            "autofix-only-round",
            "every finding is a root-applied doc autofix; root applies them and the coordinator decides the re-review",
            root_autofix=split.root_autofix,
        )
    context: dict[str, Any] = {
        "reviewers": sorted({*non_approved, *carriers}),
        "escalate_findings": escalate_tags,
        "root_autofix": split.root_autofix,
        "round": review.round_no,
    }
    if answer:
        # The owners act on the human's recorded words, relayed verbatim.
        context["answer_line"] = answer
    if len(owners) > 1:
        # The owners depend on one another in pipeline order: a requirement
        # fix closes in a prd-entry that Gate 1 sends to triage, and the
        # implementer's gate audits the design docs the designer edits. The
        # most upstream owner therefore goes first and alone, and the others
        # resolve their findings as Gates 1 and 2 reach them.
        first = PRODUCT if PRODUCT in owners else DESIGNER
        context["then"] = [o for o in owners if o != first]
        owners = [first]
    if IMPLEMENTER in owners:
        tier = implementer_tier(review.records)
        owners[owners.index(IMPLEMENTER)] = tier.agent
        context["tier_reason"] = tier.reason
    return ctx.dispatch(
        owners,
        "process-findings",
        "findings dispatch to their artifact owners, the most upstream owner first",
        **context,
    )


def _escalate_carriers(ctx: RouteContext, build_pass_line: int) -> dict[str, Entry]:
    """Return the roster reviewers whose current verdict on the build carries an escalate finding."""
    # Every roster reviewer counts, the pass plan's or not: a dissenter the
    # plan dropped is re-dispatched and its finding is the human's as well.
    current: dict[str, Entry] = {}
    for entry in ctx.records:
        if (
            entry.no > build_pass_line
            and isinstance(entry.record, ReviewFeedback)
            and isinstance(entry.author, str)
            and entry.author in ctx.roster
        ):
            current[entry.author] = entry
    # Gate 4 bounces a pass-roster record for its schema or shape, and the
    # re-recorded one halts: the human is asked once, about the one that
    # stands. Gate 4 never reads a reviewer the plan dropped, so that
    # reviewer's finding halts as recorded.
    roster = pass_roster(ctx.records, build_pass_line, ctx.roster, ctx.layout)
    gated = ctx.roster if isinstance(roster, PlannerStep) else roster.reviewers
    return {
        reviewer: entry
        for reviewer, entry in current.items()
        if isinstance(entry.record, ReviewFeedback)
        and any(f.tag == ESCALATE_TAG for f in entry.record.findings)
        and not (reviewer in gated and _gate_four_bounces(ctx, entry))
    }


def _gate_four_bounces(ctx: RouteContext, entry: Entry) -> bool:
    """Return whether Gate 4 bounces a review record for its schema or its findings' shape."""
    return bool(
        ctx.gate_errors(entry, "review-feedback")
        or finding_shape_errors(entry, raw_findings(entry))
    )


_ESCALATE_RULES = ("escalate-finding-halt", "escalate-on-approved")


def _escalate_answer(ctx: RouteContext, build_pass_line: int) -> int:
    """Return the line of the human's answer to the build's open escalate findings, or 0."""
    carriers = _escalate_carriers(ctx, build_pass_line)
    if not carriers:
        return 0
    # Only an answer to a halt recorded on the latest finding passes it.
    latest = max(entry.no for entry in carriers.values())
    return max(answered_line(ctx.records, rule, latest) for rule in _ESCALATE_RULES)


def _escalate_row(ctx: RouteContext) -> Decision | None:
    """Halt on an escalate finding in a current verdict on the latest build; None once the human answered."""
    # The human decides first. The row reads the verdicts and nothing else,
    # so no later record of an agent, no arrival order and no stalled
    # reviewer moves the router past the finding.
    build = ctx.latest(BuildPass)
    if build is None or build[0].no < _cycle_start(ctx):
        # A later slice or a re-triage opened a cycle of its own: an earlier
        # cycle's finding is not this build's.
        return None
    line = build[0].no
    carriers = _escalate_carriers(ctx, line)
    if not carriers or _escalate_answer(ctx, line):
        return None
    found = sum(
        1
        for entry in carriers.values()
        if isinstance(entry.record, ReviewFeedback)
        for finding in entry.record.findings
        if finding.tag == ESCALATE_TAG
    )
    roster = pass_roster(ctx.records, line, ctx.roster, ctx.layout)
    reviewers = ctx.roster if isinstance(roster, PlannerStep) else roster.reviewers
    reported = {
        entry.author: entry.record
        for entry in ctx.records
        if entry.no > line
        and isinstance(entry.record, ReviewFeedback)
        and isinstance(entry.author, str)
    }
    approved = all(
        isinstance(verdict := reported.get(reviewer), ReviewFeedback)
        and verdict.verdict == APPROVED
        for reviewer in {*reviewers, *carriers}
    )
    if approved:
        return ctx.blocked(
            "escalate-on-approved",
            "approved verdicts carry escalate-tagged finding(s); root appends the escalation entry and halts",
            escalate_findings=found,
            reviewers=sorted(carriers),
        )
    return ctx.blocked(
        "escalate-finding-halt",
        "a review finding is tagged escalate; root appends the escalation "
        "entry and the human decides before any owner processes the round",
        escalate_findings=found,
        reviewers=sorted(carriers),
    )


def _outstanding_dissent_decision(
    ctx: RouteContext, review: ReviewPass
) -> Decision | None:
    """Re-dispatch a cycle reviewer whose latest verdict dissents and whom the pass roster dropped."""
    outstanding = outstanding_dissent(review)
    if outstanding is None:
        return None
    if outstanding.stalled:
        return ctx.blocked(
            "reviewer-stalled",
            "outstanding dissenter(s) produced no fresh review-feedback after "
            "re-dispatch; append the escalation and stop",
            stalled=list(outstanding.stalled),
        )
    # No finding bar rides this dispatch: Gate 4 never checks this path's
    # records, so an advertised bar would go unenforced.
    return ctx.dispatch(
        list(outstanding.reviewers),
        "outstanding-dissent",
        "prior reviewer(s) dissented and the plan did not re-include them; "
        "dispatch them to resolve before completion",
        round=review.round_no,
        prompt_note=f"Review round {review.round_no}.",
    )


def _completion(ctx: RouteContext, review: ReviewPass) -> Decision:
    """Grade an approved pass, or close the slice when grading is done or disabled."""
    original = ctx.waiting_original
    graded = ctx.latest(GraderVerdict)
    if graded is not None and graded[0].no > review.build_pass_line:
        if original is not None:
            return ctx.dispatch(
                [DESIGNER],
                "refactor-resume",
                "refactor slice complete; re-triage the original slice with supersedes_record_at",
                original_req_id=original,
                verdict=graded[1].verdict,
            )
        return _slice_closed(
            ctx,
            "all roster reviewers approved and the change-grader recorded its advisory verdict; human merge decision",
            verdict=graded[1].verdict,
        )
    if not auto_grade(ctx.layout):
        if original is not None:
            return ctx.dispatch(
                [DESIGNER],
                "refactor-resume",
                "refactor slice complete (grading disabled); re-triage the original slice with supersedes_record_at",
                original_req_id=original,
            )
        return _slice_closed(
            ctx,
            "all roster reviewers approved; change grading disabled (auto_grade = false) — "
            "run the change-grading skill by hand if wanted; human merge decision",
        )
    return ctx.dispatch(
        [GRADER],
        "grade",
        "all roster reviewers approved; dispatch the terminal advisory change-grader",
    )


# --- consultations ----------------------------------------------------------------


def _consultation_dispatch(
    ctx: RouteContext, entry: Entry, request: ConsultationRequest
) -> Decision:
    """Dispatch a consultation-request's target, or halt for the human."""
    errors = ctx.gate_errors(entry, "consultation-request")
    target = request.target
    if not isinstance(target, str) or not target:
        errors.append("consultation-request names no target specialist")
    if errors:
        return _request_invalid(
            ctx,
            request,
            errors,
            f"consultation-request at line {entry.no} failed its gate",
        )
    assert isinstance(target, str)
    if targets_human(target):
        return _human_consultation(ctx, entry, request, target)
    if not AGENT_NAME.fullmatch(target):
        message = f"consultation-request at line {entry.no} targets no agent name"
        return _request_invalid(ctx, request, [message], message)
    design = ctx.latest(DesignBlock)
    since = max(
        design[0].no if design is not None else 0,
        answered_line(ctx.records, "consultation-non-convergence"),
    )
    asked = sum(
        1
        for earlier in ctx.records
        if earlier.no > since
        and isinstance(earlier.record, ConsultationRequest)
        and earlier.author == entry.author
    )
    if asked > CONSULTATION_CAP:
        return ctx.blocked(
            "consultation-non-convergence",
            f"{entry.author} raised {asked} consultation-requests on one design-block; "
            "append the escalation and stop",
            requester=request.author,
        )
    return ctx.dispatch(
        [target],
        "consultation-dispatch",
        "pending consultation-request; dispatch the target in consultation mode",
        requester=request.author,
    )


def _request_invalid(
    ctx: RouteContext, request: ConsultationRequest, errors: list[str], reason: str
) -> Decision:
    """Bounce the author of an invalid consultation-request, or block when it names none."""
    author = request.author
    if isinstance(author, str) and author:
        return ctx.bounce(
            author, "consultation-invalid", reason + "; re-dispatch its author", errors
        )
    return ctx.blocked("consultation-invalid", reason, errors)


def _human_consultation(
    ctx: RouteContext, entry: Entry, request: ConsultationRequest, target: str
) -> Decision:
    """Halt for the human's reply; the contract wants the exact target spelling."""
    if request.author == HUMAN:
        return ctx.blocked(
            "consultation-invalid",
            f'consultation-request at line {entry.no} is authored by "human"; no agent to resume',
        )
    if target != HUMAN:
        message = (
            f'consultation-request at line {entry.no} target must be exactly "human"'
        )
        return _request_invalid(ctx, request, [message], message)
    if not owner_present_for(ctx.log, ctx.req_id, entry.no):
        return _owner_absent(ctx, entry, request)
    return ctx.blocked(
        "human-consultation",
        f"consultation-request at line {entry.no} targets the human; converse, then append "
        'the consultation-response (author "human") transcribing the reply; '
        "absent a reply the halt stands — root never answers on the human's behalf",
        requester=request.author,
        question=request.question,
    )


def _owner_absent(
    ctx: RouteContext, entry: Entry, request: ConsultationRequest
) -> Decision:
    """Resume the requester on the recorded decisions when the intake says the owner is absent."""
    author = request.author
    if not isinstance(author, str) or not author:
        message = f"consultation-request at line {entry.no} names no author to resume"
        return _request_invalid(ctx, request, [message], message)
    intake = latest_of(
        tuple(record for record in ctx.records if record.no < entry.no), IntakeDecision
    )
    assert intake is not None
    # The resume runs once per slice: a specialist request between two human
    # questions earns no second one.
    earlier = [
        pending
        for pending in pending_human_requests(ctx.records, superseding=False)
        if pending.no < entry.no
        # A question put while the owner was present was answered by a halt,
        # never by a resume.
        and not owner_present_for(ctx.log, ctx.req_id, pending.no)
    ]
    if earlier:
        return ctx.blocked(
            "owner-absent-repeat",
            f"consultation-request at line {entry.no} targets the human again after the "
            f"owner-absent resume of line {earlier[-1].no}; the recorded decisions did not "
            "settle it, and no further resume can — the run ends here for the human",
            requester=author,
            question=request.question,
            first_request_line=earlier[0].no,
        )
    return ctx.dispatch(
        [author],
        "owner-absent",
        f"consultation-request at line {entry.no} targets the human, but the "
        f"intake-decision at line {intake[0].no} records the owner absent; resume the "
        "requester on the recorded decisions: the narrowest reading consistent with them, "
        "the open question recorded where the requester's contract puts it, no pause",
        requester=author,
        question=request.question,
        intake_line=intake[0].no,
        standing_decisions=list(intake[1].decisions),
        resume=True,
    )


def _consultation_return(
    ctx: RouteContext, entry: Entry, response: ConsultationResponse
) -> Decision:
    """Route control back to the specialist whose request the response answers."""
    request_entry = ctx.entry_at(response.in_response_to)
    request = request_entry.record if request_entry is not None else None
    stood = _product_entry_gate(ctx)
    if stood is not None:
        if isinstance(request, ConsultationRequest) and request.author == PRODUCT:
            # The bounce returns to the expert that asked, so it names the
            # answer: the entry it owes may wait for that decision.
            answer = {"answered_request": response.in_response_to, "answer": entry.no}
            return dataclasses.replace(stood, context={**stood.context, **answer})
        return stood
    errors = ctx.gate_errors(entry, "consultation-response")
    if not isinstance(request, ConsultationRequest):
        errors.append(
            f"in_response_to ({response.in_response_to}) does not point at a consultation-request line"
        )
    elif response.author != (
        HUMAN if targets_human(request.target) else request.target
    ):
        errors.append(
            "consultation-response author does not match the request's target"
        )
    elif not isinstance(request.author, str) or not request.author:
        errors.append(
            "the corresponding consultation-request names no author to return to"
        )
    if errors:
        return _response_invalid(ctx, entry, request_entry, errors)
    assert isinstance(request, ConsultationRequest)
    assert isinstance(request.author, str)
    if request.author == HUMAN:
        return ctx.blocked(
            "consultation-invalid",
            f"consultation-request at line {response.in_response_to} is authored by "
            '"human"; no agent to resume',
        )
    return ctx.dispatch(
        [request.author],
        "consultation-return",
        "route control back to the requesting specialist; do not advance the pipeline",
        resume=True,
    )


def _response_invalid(
    ctx: RouteContext, entry: Entry, request_entry: Entry | None, errors: list[str]
) -> Decision:
    """Bounce the responder the pointed-at line names, else the response's own author, else block."""
    # The pointed-at record need not be a request, yet its raw target still
    # names the responder to re-dispatch. A response that points at no
    # request at all, a review record say, still names its author, and a
    # bounce lets that agent append the record its contract wanted.
    responder = request_entry.raw.get("target") if request_entry is not None else None
    if targets_human(responder):
        # No agent answers for the human: root re-records the reply.
        return ctx.blocked(
            "consultation-invalid",
            f"consultation-response at line {entry.no} failed its gate; the human's "
            "reply is re-recorded",
            errors,
        )
    if not (isinstance(responder, str) and responder):
        author = entry.raw.get("author")
        responder = author if isinstance(author, str) and author != HUMAN else None
    reason = f"consultation-response at line {entry.no} failed its gate"
    if isinstance(responder, str) and responder:
        return ctx.bounce(
            responder,
            "consultation-invalid",
            reason + "; re-dispatch the responder",
            errors,
        )
    return ctx.blocked("consultation-invalid", reason, errors)


# --- recovery states ---------------------------------------------------------------


def _build_failure_state(ctx: RouteContext) -> Decision:
    """Route after a build-failure: abort, retry, or re-triage."""
    found = ctx.latest(BuildFailure)
    assert found is not None
    entry, failure = found
    errors = ctx.gate_errors(entry, "build-failure")
    if errors:
        return _bounce_cap(ctx, entry, "build-record-invalid", errors) or ctx.bounce(
            IMPLEMENTER,
            "build-record-invalid",
            f"build-failure at line {entry.no} failed its gate; re-dispatch the implementer",
            errors,
        )
    if failure.abort_reason:
        since = _counted_from(ctx, "abort-repeat")
        repeats = sum(
            1
            for earlier in ctx.records
            if earlier.no > since
            and isinstance(earlier.record, BuildFailure)
            and earlier.record.abort_reason == failure.abort_reason
        )
        if repeats > 1 and failure.abort_reason != "prerequisite-missing":
            return ctx.blocked(
                "abort-repeat",
                f"the implementer aborted with '{failure.abort_reason}' {repeats} "
                "times on this slice; the owner's rework did not settle it, "
                "so the human decides",
                abort_reason=failure.abort_reason,
            )
        return _abort_decision(ctx, failure.abort_reason)
    design = ctx.latest(DesignBlock)
    if design is None:
        return ctx.escalate(
            "failure-without-design",
            "build-failure exists but no design-block precedes it",
        )
    failures = failures_since(ctx.records, design[0].no)
    if failures < RETRY_CAP:
        tier = implementer_tier(ctx.records)
        return ctx.dispatch(
            [tier.agent],
            "build-retry",
            f"quality gate failed; re-dispatch with error context (this is retry {failures} of {RETRY_CAP})",
            retry=failures,
            partial=bool(failure.partial),
            tier_reason=tier.reason,
            **_open_findings_context(ctx, IMPLEMENTER),
        )
    return ctx.dispatch(
        [DESIGNER],
        "build-non-convergence",
        "three gate failures since the latest design-block; re-triage with supersedes_record_at",
        failures=failures,
    )


def _abort_decision(ctx: RouteContext, abort_reason: str) -> Decision:
    """Route an implementer abort to the owner of the mismatch it names."""
    if abort_reason == "wrong-shape-slice":
        return ctx.dispatch(
            [PRODUCT],
            "abort-wrong-shape",
            "implementer aborted: slice cannot be implemented as scoped; re-split",
        )
    if abort_reason == "design-mismatch":
        return ctx.dispatch(
            [DESIGNER],
            "abort-design-mismatch",
            "implementer aborted: design does not match reality; re-triage with supersedes_record_at",
        )
    if abort_reason == "prd-mismatch":
        return ctx.dispatch(
            [PRODUCT],
            "abort-prd-mismatch",
            "autofix audit failed on a prd-autofix record; the PRD owner reconciles and a superseding prd-entry restarts the gate",
        )
    if abort_reason == "prerequisite-missing":
        return ctx.blocked(
            "abort-prerequisite",
            "implementer aborted on a missing external prerequisite; root appends the escalation and halts",
        )
    return ctx.escalate(
        "abort-unknown",
        f"build-failure carries unrecognized abort_reason '{abort_reason}'",
    )


def _truncation_state(ctx: RouteContext) -> Decision:
    """Continue a truncated implementer dispatch, or re-triage after a run of them."""
    design = ctx.latest(DesignBlock)
    if design is None:
        return ctx.escalate(
            "truncation-before-design",
            "implementer dispatch-start with no design-block on record",
        )
    run = truncation_run(ctx.records, design[0].no, IMPLEMENTER)
    if run < RETRY_CAP:
        # Recovery always runs the base pin: a truncation is a budget signal.
        return ctx.dispatch(
            [IMPLEMENTER],
            "truncation-continue",
            f"dispatch truncated before a substantive record; continue the same slice (continuation {run} of {RETRY_CAP})",
            continuation=run,
            tier_reason="recovery",
            **_open_findings_context(ctx, IMPLEMENTER),
        )
    return ctx.dispatch(
        [DESIGNER],
        "truncation-non-convergence",
        "three consecutive truncated dispatches with no implementer record; re-triage per Truncation Recovery",
        continuations=run,
    )


# --- the gates --------------------------------------------------------------------


def _intake_row(ctx: RouteContext, entry: Entry) -> Decision:
    """Gate the intake decision; its author is the human, so a failure halts for the owner."""
    errors = ctx.gate_errors(entry, "intake-decision")
    if errors:
        return ctx.blocked(
            "intake-record-invalid",
            f"intake-decision at line {entry.no} failed its gate; the owner re-records the intake",
            errors=errors,
        )
    return ctx.dispatch(
        [PRODUCT],
        "intake-ready",
        "intake decisions recorded; author the slice grounded in the "
        "quoted intake. A request conflicting with recorded non-goals "
        "still dispatches: the expert's recorded consultation-request "
        "is the only refusal exit",
    )


def _design_block_row(ctx: RouteContext, entry: Entry, block: DesignBlock) -> Decision:
    """Gate 2: dispatch the implementer on an implementable verdict, else bounce or halt."""
    verdict = block.verdict
    if verdict == CONFLICTING_VERDICT:
        escalations = entry.raw.get("escalations", [])
        gap = (
            None
            if escalations
            else [
                "conflicting design-block carries no escalations (Gate 2 requires a non-empty array)"
            ]
        )
        return ctx.blocked(
            "design-conflict",
            "design-block verdict is conflicting; halt and surface the escalations to the user",
            errors=gap,
            escalations=escalations,
        )
    if verdict == REFACTOR_FIRST_VERDICT:
        return _refactor_resume(ctx) or ctx.escalate(
            "refactor-first",
            "refactor-first verdict: the coordinator orders the refactor slice ahead of this one",
        )
    errors = ctx.gate_errors(entry, "design-block")
    errors.extend(_supersedes_errors(ctx, entry, block))
    if not errors and not (
        isinstance(verdict, str) and verdict in IMPLEMENTABLE_VERDICTS
    ):
        errors = [f"unknown design-block verdict '{verdict}'"]
    if errors:
        return _bounce_cap(ctx, entry, "design-gate-failed", errors) or ctx.bounce(
            DESIGNER,
            "design-gate-failed",
            f"design-block at line {entry.no} failed its gate; re-dispatch upstream",
            errors,
        )
    if block.supersedes_record_at is not None and _retriages(ctx) > RETRIAGE_CAP:
        return ctx.blocked(
            "retriage-non-convergence",
            f"design-block at line {entry.no} is re-triage {_retriages(ctx)} of this "
            "requirement entry; each resets the review and retry counters, so the "
            "human decides",
        )
    tier = implementer_tier(ctx.records)
    return ctx.dispatch(
        [tier.agent],
        "design-approved",
        f"design-block verdict '{verdict}' passed its gate; dispatch the implementer",
        verdict=verdict,
        tier_reason=tier.reason,
        **_open_findings_context(ctx, IMPLEMENTER),
    )


def _refactor_resume(ctx: RouteContext) -> Decision | None:
    """Dispatch the designer to re-triage this requirement once a refactor it waits on has closed.

    A sibling has closed when its own routing hands back to this requirement.
    """
    for sibling in refactor_siblings(ctx.log, ctx.req_id, _refactor_closed(ctx)):
        closed = route_slice(_requirement_context(ctx, sibling))
        if closed.rule != REFACTOR_RESUME:
            continue
        graded = {k: v for k, v in closed.context.items() if k == "verdict"}
        return ctx.dispatch(
            [DESIGNER],
            "refactor-resume",
            f"refactor slice {sibling} complete; re-triage this slice with supersedes_record_at",
            original_req_id=ctx.req_id,
            refactor_req_id=sibling,
            **graded,
        )
    return None


def _retriages(ctx: RouteContext) -> int:
    """Count the superseding design-blocks since the slice's latest prd-entry."""
    prd = ctx.latest(PrdEntry)
    since = max(
        prd[0].no if prd is not None else 0,
        answered_line(ctx.records, "retriage-non-convergence"),
    )
    by_line = ctx.by_line
    return sum(
        1
        for entry in ctx.records
        if entry.no > since and superseded_design_block(entry, by_line) is not None
    )


def _supersedes_errors(
    ctx: RouteContext, entry: Entry, block: DesignBlock
) -> list[str]:
    """Require a supersedes pointer to name a prior design-block line of this slice."""
    superseded = block.supersedes_record_at
    if superseded is None or superseded_design_block(entry, ctx.by_line) is not None:
        return []
    return [
        f"supersedes_record_at ({superseded!r}) does not point "
        "at a prior design-block line for this slice"
    ]


def _prd_entry_row(ctx: RouteContext, entry: Entry, prd_entry: PrdEntry) -> Decision:
    """Gate 1: dispatch the designer on a passing prd-entry, else bounce the product expert."""
    if prd_entry.author == DESIGNER:
        return ctx.escalate(
            "refactor-first",
            "designer-authored sibling prd-entry: the coordinator orders the refactor slice ahead of the original",
        )
    errors = (
        ctx.gate_errors(entry, "prd-entry")
        or _scope_lock_errors(ctx, entry)
        or _slice_continuity_errors(ctx, entry, prd_entry)
    )
    if errors:
        return _bounce_cap(ctx, entry, "prd-gate-failed", errors) or ctx.bounce(
            PRODUCT,
            "prd-gate-failed",
            f"prd-entry at line {entry.no} failed its gate; re-dispatch upstream",
            errors,
        )
    return ctx.dispatch(
        [DESIGNER],
        "prd-approved",
        "prd-entry passed its gate; dispatch the system-design-expert for triage",
        **_open_findings_context(ctx, DESIGNER),
    )


def _open_findings_context(ctx: RouteContext, owner: str) -> dict[str, object]:
    """Name the roster reviewers whose dissent on the latest build still holds findings this owner resolves."""
    # A fix round that starts at the product expert reaches the other owners
    # through Gates 1 and 2; their dispatch carries the findings they owe.
    # Only the current review cycle counts: a later slice never inherits an
    # earlier slice's dissent.
    build_pass = ctx.latest(BuildPass)
    if build_pass is None or build_pass[0].no < _cycle_start(ctx):
        return {}
    latest: dict[str, Entry] = {}
    for entry in ctx.records:
        record = entry.record
        if (
            entry.no > build_pass[0].no
            and isinstance(record, ReviewFeedback)
            and isinstance(record.author, str)
            and record.author in ctx.roster
        ):
            latest[record.author] = entry
    reviewers = sorted(
        reviewer for reviewer, entry in latest.items() if _owes(ctx, entry, owner)
    )
    context: dict[str, object] = {}
    answer = _escalate_answer(ctx, build_pass[0].no)
    if answer:
        # The human's answer to the round's escalate finding, for root to
        # relay to every owner the round reaches.
        context["answer_line"] = answer
    if reviewers:
        context["open_findings"] = reviewers
        context["prompt_note"] = (
            "Resolve in this same dispatch the open review findings on the "
            "artifacts you own, from: " + ", ".join(reviewers) + "."
        )
    return context


def _owes(ctx: RouteContext, feedback: Entry, owner: str) -> bool:
    """Return whether a feedback record holds a finding the owner has not yet closed a record after."""
    record = feedback.record
    if not isinstance(record, ReviewFeedback) or record.verdict == APPROVED:
        return False
    if not any(
        # A checkpoint is no fix for an owner. An escalate finding is: the
        # human answered it before any owner of the round was dispatched.
        finding.tag != TRUNCATION_TAG and finding_owner(finding) == owner
        for finding in record.findings
    ):
        return False
    closing = DesignBlock if owner == DESIGNER else BuildPass
    return not any(
        entry.no > feedback.no and isinstance(entry.record, closing)
        for entry in ctx.records
    )


def _slice_continuity_errors(
    ctx: RouteContext, entry: Entry, prd_entry: PrdEntry
) -> list[str]:
    """Check a prd-entry continues the slice's accepted split, when one is open."""
    accepted = _accepted_entries(ctx, entry.no)
    if prd_entry.slice_of is None:
        if not accepted:
            return []
        previous = accepted[-1][1].slice_of
        assert previous is not None
        assert isinstance(previous.index, int) and isinstance(previous.of, int)
        if previous.index < previous.of:
            return [
                f"prd-entry at line {entry.no} follows slice {previous.index} of {previous.of} "
                f"but carries no slice_of; the next entry declares slice {previous.index + 1}"
            ]
        return []
    defect = _slice_sequence_defect(ctx, [*accepted, (entry, prd_entry)])
    return [defect] if defect is not None else []


def _scope_lock_errors(ctx: RouteContext, entry: Entry) -> list[str]:
    """Check the prd-entry's scope overrides against the Non-Goals delta and the log's sources."""
    has_intake = any(
        isinstance(e.record, IntakeDecision) and e.record.author == HUMAN
        for e in ctx.log
    )
    sources = OverrideSources(ctx.req_id, has_intake, ctx.by_line)
    return scope_lock_errors(
        entry.raw.get("scope_overrides"), ctx.non_goal_delta, sources
    )
