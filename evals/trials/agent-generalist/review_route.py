#!/usr/bin/env python3
"""Say who is next in the review of a finished build, and write the reviewer's prompt.

It answers in the form of the team's router, so the stop guard and the eval
runner read it as they read the router.

Usage: python3 scripts/agent-team/review_route.py route
"""

import json
import re
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import NamedTuple

# In a block, as in handoff.py: the plugin's checksum list names no bytecode.
if not sys.dont_write_bytecode:
    sys.dont_write_bytecode = True
if (_HERE := str(Path(__file__).resolve().parent)) not in sys.path:
    sys.path.insert(0, _HERE)

from handoff.ledger import Entry, pending_human_request, typed_log
from handoff.non_goals import non_goal_delta
from handoff.records import (
    HUMAN,
    BuildFailure,
    BuildPass,
    ConsultationResponse,
    DesignBlock,
    HumanDecision,
    IntakeDecision,
    PrdEntry,
    ReviewFeedback,
)
from handoff.repository import GitRepository
from handoff.schema import (
    LogEntry,
    SchemaError,
    log_schema_errors,
    only_missing_log,
    parse_log,
    read_layout,
)
from handoff.scope_lock import OverrideSources, scope_lock_errors
from project import NO_PROJECT_EXIT, NoProjectError, enter_project

USAGE = "usage: review_route.py route"
USAGE_EXIT = 2
LEDGER = ".scratch/handoff.jsonl"
SCHEMAS = "schemas/scratch"
LAYOUT = "scripts/layout.toml"
GENERALIST = "generalist"
REVIEWER = "generalist-reviewer"
APPROVED = "approved"
# The team's bounds: a round is one reviewed build, three fix rounds follow the
# first, and from the third round on only a defect that must not merge dissents.
MAX_FIX_ROUNDS = 3
CRITICAL_ONLY_ROUND = 3
# An approval that carries one of these contradicts itself.
OPEN_TAGS = frozenset(("autofix", "blocked", "truncation"))
ESCALATE = "escalate"
TRUNCATION = "truncation"
# A second review of one build that stops early is a limit, not an accident.
MAX_INCOMPLETE_REVIEWS = 2
# The id goes into the reviewer's prompt, so it may hold nothing but an id.
REQ_ID = re.compile(r"REQ-[A-Z]+-[0-9]{3}")


class Decision(NamedTuple):
    """Who is next and why, in the shape the team's router answers in."""

    decision: str
    next: tuple[str, ...]
    rule: str
    reason: str
    prompt: str | None = None

    def as_json(self) -> str:
        """Return the decision as one JSON object, the prompt only where there is one."""
        fields = {k: v for k, v in self._asdict().items() if v is not None}
        # A reason quotes the ledger: escaped, it can neither drive a terminal
        # nor fail to print.
        return json.dumps(fields, indent=2)


class Round(NamedTuple):
    """One recorded build and the reviewer's answers to it, in order."""

    build: Entry
    reviews: tuple[Entry, ...] = ()

    @property
    def answered(self) -> bool:
        """Tell whether the reviewer judged this build to the end."""
        return bool(self.reviews) and not _is_incomplete(self.reviews[-1])


def _tags(review: Entry) -> set[str | None]:
    record = review.record
    if not isinstance(record, ReviewFeedback):
        return set()
    return {finding.tag for finding in record.findings}


def _is_approval(review: Entry) -> bool:
    record = review.record
    return isinstance(record, ReviewFeedback) and record.verdict == APPROVED


def _is_incomplete(review: Entry) -> bool:
    """Tell whether a review stopped early or dissents without a finding: nothing in it can be fixed."""
    tags = _tags(review)
    return tags == {TRUNCATION} or (not tags and not _is_approval(review))


def rounds_of(records: Sequence[Entry]) -> list[Round]:
    """Return a slice's builds in order, each with the reviews recorded before the next."""
    rounds: list[Round] = []
    for entry in records:
        if isinstance(entry.record, BuildPass):
            rounds.append(Round(entry))
        elif (
            rounds
            and isinstance(entry.record, ReviewFeedback)
            and entry.record.author == REVIEWER
        ):
            last = rounds[-1]
            rounds[-1] = last._replace(reviews=(*last.reviews, entry))
    return rounds


def decide(log: Sequence[Entry], delta: tuple[str, ...] | None) -> Decision:
    """Return who is next for the slice of the latest record."""
    if not log:
        return Decision("escalate", (), "no-active-slice", "the ledger holds no record")
    question = pending_human_request(log)
    if question is not None:
        return Decision(
            "blocked",
            (),
            "human-consultation",
            f"the question at line {question.no} waits for the owner's answer",
        )
    req_id = str(log[-1].req_id)
    if not REQ_ID.fullmatch(req_id):
        return Decision(
            "blocked",
            (),
            "dirty-log",
            "the latest record's req_id is no requirement id",
        )
    records = [entry for entry in log if entry.req_id == log[-1].req_id]
    rounds = rounds_of(records)
    if not rounds:
        return Decision(
            "escalate", (), "nothing-to-review", f"{req_id} has no build-pass yet"
        )
    # The scope lock holds before a review and after an approval alike: no
    # reading of the change stands in for the owner's decision.
    errors = _scope_errors(log, records, delta)
    if errors:
        return Decision("dispatch", (GENERALIST,), "scope-lock", "; ".join(errors))
    return _build_owed(records, rounds) or _review_decision(req_id, records, rounds)


def _build_owed(records: Sequence[Entry], rounds: Sequence[Round]) -> Decision | None:
    """Return the decision that asks for a new build when a later record overtook the latest one."""
    # An approval stands for the requirement and the design its build carried.
    # A late review of an overtaken build must not revive it.
    later = [e for e in records if e.no > rounds[-1].build.no]
    red = _latest(later, BuildFailure)
    if red is not None:
        rule, cause = "build-red", red
    else:
        inputs = (IntakeDecision, PrdEntry, DesignBlock)
        changed = [e for e in later if isinstance(e.record, inputs)]
        if not changed:
            return None
        rule, cause = "build-overtaken", changed[-1]
    return Decision(
        "dispatch",
        (GENERALIST,),
        rule,
        f"the record at line {cause.no} has no build-pass after it",
    )


def _review_decision(
    req_id: str, records: Sequence[Entry], rounds: Sequence[Round]
) -> Decision:
    latest = rounds[-1]
    if not latest.answered:
        return _review_owed(req_id, records, rounds)
    review = latest.reviews[-1]
    tags = _tags(review)
    if ESCALATE in tags and not _owner_spoke_after(records, review):
        return Decision(
            "blocked",
            (),
            "reviewer-escalation",
            f"the review at line {review.no} asks for the owner's decision",
        )
    if _is_approval(review) and not tags & OPEN_TAGS:
        return Decision(
            "blocked",
            (),
            "feature-complete",
            f"the review at line {review.no} approves the latest build",
        )
    if sum(r.answered for r in rounds) > MAX_FIX_ROUNDS:
        return Decision(
            "blocked",
            (),
            "review-non-convergence",
            f"{MAX_FIX_ROUNDS} fix rounds left findings open; the owner decides",
        )
    return Decision(
        "dispatch",
        (GENERALIST,),
        "findings-open",
        f"resolve the findings of the review at line {review.no}, then record a new build-pass",
    )


def _review_owed(
    req_id: str, records: Sequence[Entry], rounds: Sequence[Round]
) -> Decision:
    """Name the reviewer for a build nobody has judged to the end, or stop after repeated early ends."""
    latest = rounds[-1]
    if len(latest.reviews) >= MAX_INCOMPLETE_REVIEWS:
        return Decision(
            "blocked",
            (),
            "review-incomplete",
            f"{len(latest.reviews)} reviews of the build-pass at line {latest.build.no}"
            " ended without a judgment; the owner decides",
        )
    return Decision(
        "dispatch",
        (REVIEWER,),
        "review-owed",
        f"the build-pass at line {latest.build.no} has no finished review",
        reviewer_prompt(req_id, records, rounds),
    )


def _owner_spoke_after(records: Sequence[Entry], review: Entry) -> bool:
    return any(
        e.no > review.no
        and isinstance(e.record, (ConsultationResponse, HumanDecision))
        and e.record.author == HUMAN
        for e in records
    )


def _scope_errors(
    log: Sequence[Entry], records: Sequence[Entry], delta: tuple[str, ...] | None
) -> list[str]:
    """Check the slice's latest requirement against the changed Non-Goals rows, as the team's Gate 1 does."""
    entry = _latest(records, PrdEntry)
    overrides = entry.raw.get("scope_overrides") if entry is not None else None
    has_intake = any(
        isinstance(e.record, IntakeDecision) and e.record.author == HUMAN for e in log
    )
    sources = OverrideSources(
        str(records[-1].req_id), has_intake, {e.no: e for e in log}
    )
    return scope_lock_errors(overrides, delta, sources)


def _latest(records: Sequence[Entry], kind: type) -> Entry | None:
    return next((e for e in reversed(records) if isinstance(e.record, kind)), None)


def reviewer_prompt(
    req_id: str, records: Sequence[Entry], rounds: Sequence[Round]
) -> str:
    """Return the reviewer's prompt: the slice, the round, and the ledger lines to read."""
    # A build nobody reviewed is no round: counted, it would make the first
    # review critical-only.
    number = 1 + sum(r.answered for r in rounds[:-1])
    lines = [f"Review {req_id}, round {number}.", f"Ledger: {LEDGER}."]
    intake = _latest(records, IntakeDecision)
    if intake is not None:
        lines.append(f"The owner's request and decisions: line {intake.no}.")
    answers = [
        str(e.no)
        for e in records
        if isinstance(e.record, (ConsultationResponse, HumanDecision))
        and e.record.author == HUMAN
    ]
    if answers:
        lines.append(f"The owner's later answers: line {', '.join(answers)}.")
    requirement = _latest(records, PrdEntry)
    if requirement is not None:
        lines.append(f"The requirement: line {requirement.no}.")
    lines.append(f"The build: line {rounds[-1].build.no}.")
    earlier = [str(review.no) for r in rounds for review in r.reviews]
    if earlier:
        lines.append(f"Your earlier reviews: line {', '.join(earlier)}.")
    if number >= CRITICAL_ONLY_ROUND:
        lines.append(
            f"Review round {number}: critical-only. Withhold approval only for a "
            "defect that must not merge; record the rest as recommendations."
        )
    return "\n".join(lines)


def _is_foreign(ledger: Path) -> bool:
    """Tell whether the ledger leads out of the project, has a second name, or is no file."""
    # The eval runner starts this engine on the host, over what a session left.
    if not ledger.resolve().is_relative_to(Path.cwd().resolve()):
        return True
    return ledger.exists() and (not ledger.is_file() or ledger.stat().st_nlink > 1)


def _breaks_a_schema(entries: Sequence[LogEntry]) -> bool:
    """Tell whether a record was written past the append command's check."""
    try:
        return bool(log_schema_errors(entries, SCHEMAS, read_layout(LAYOUT)))
    except SchemaError:
        return True


def current_decision() -> Decision:
    """Decide on the ledger and the working tree of the current project."""
    if _is_foreign(Path(LEDGER)):
        return Decision(
            "blocked", (), "dirty-log", "the ledger is no file of this project alone"
        )
    entries, errors = parse_log(LEDGER)
    if errors and only_missing_log(errors):
        return decide([], ())
    if errors or _breaks_a_schema(entries):
        return Decision(
            "blocked", (), "dirty-log", "the ledger is not valid; run validate"
        )
    return decide(typed_log(entries), non_goal_delta(GitRepository()))


def main(argv: list[str]) -> int:
    """Print the decision for the project of the working directory."""
    # The install check starts every engine with --help and needs a clean exit.
    if argv[1:] in (["--help"], ["-h"]):
        print(USAGE)
        return 0
    if argv[1:] != ["route"]:
        print(USAGE, file=sys.stderr)
        return USAGE_EXIT
    try:
        enter_project()
    except NoProjectError as exc:
        print(f"review_route: {exc}", file=sys.stderr)
        return NO_PROJECT_EXIT
    print(current_decision().as_json())
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
