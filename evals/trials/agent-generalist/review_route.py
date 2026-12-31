#!/usr/bin/env python3
"""Say who is next in the review of a finished build, and write the reviewer's prompt.

It answers in the form of the team's router, so the stop guard and the eval
runner read it as they read the router.

Usage: python3 scripts/agent-team/review_route.py route
"""

import contextlib
import hashlib
import json
import re
import sys
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import NamedTuple

# In a block, as in handoff.py: the plugin's checksum list names no bytecode.
if not sys.dont_write_bytecode:
    sys.dont_write_bytecode = True
if (_HERE := str(Path(__file__).resolve().parent)) not in sys.path:
    sys.path.insert(0, _HERE)

import gitcall
from handoff.ledger import Entry, pending_human_request, typed_log
from handoff.non_goals import non_goal_delta
from handoff.records import (
    HUMAN,
    ROSTER_FLOOR,
    BuildFailure,
    BuildPass,
    ConsultationResponse,
    DesignBlock,
    DispatchStart,
    HumanDecision,
    IntakeDecision,
    PrdEntry,
    ReviewFeedback,
)
from handoff.repository import GitRepository
from handoff.roster import reviewer_roster
from handoff.schema import (
    LogEntry,
    SchemaError,
    log_schema_errors,
    only_missing_log,
    parse_log,
    read_layout,
)
from handoff.scope_lock import OverrideSources, scope_lock_errors
from handoff.timestamps import seconds_of
from project import NO_PROJECT_EXIT, NoProjectError, enter_project

USAGE = "usage: review_route.py route"
USAGE_EXIT = 2
LEDGER = ".scratch/handoff.jsonl"
SCHEMAS = "schemas/scratch"
LAYOUT = "scripts/layout.toml"
CHANGE_SET = "python3 scripts/agent-team/changeset.py"
GENERALIST = "generalist"
REVIEWER = "generalist-reviewer"
APPROVED = "approved"
COMPLETE = "feature-complete"
REVIEW_OWED = "review-owed"
REVIEWED_STATE = ".scratch/reviewed-{}.json"
MAX_NAMED_FILES = 5
# The team's bounds: a round is one reviewed build, three fix rounds follow the
# first, and from the third round on only a defect that must not merge dissents.
MAX_FIX_ROUNDS = 3
CRITICAL_ONLY_ROUND = 3
# No sound feature needs more: a file that every build rewrites, or reviewers
# that undo each other, would otherwise ask for reviews without end.
MAX_REVIEWED_BUILDS = 6
# An approval that carries one of these contradicts itself.
ESCALATE = "escalate"
OPEN_TAGS = frozenset(("autofix", "blocked", "truncation", ESCALATE))
ROUNDS_SPENT = "review-rounds-spent"
PREREQUISITE = "prerequisite-missing"
TRUNCATION = "truncation"
# A second review of one build that stops early is a limit, not an accident.
MAX_INCOMPLETE_REVIEWS = 2
# A reviewer that ends without a record leaves only its start behind.
MAX_REVIEW_STARTS = 3
# The id goes into the reviewer's prompt, so it may hold nothing but an id.
REQ_ID = re.compile(r"REQ-[A-Z]+-[0-9]{3}")
# A name goes into the answer the main session acts on.
REVIEWER_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*-reviewer")
COMMIT_ID = re.compile(r"[0-9a-f]{40,64}")


# Names the commit a project stood on at a moment, None where nothing proves one.
StartAt = Callable[[float], str | None]


def no_start(_opened: float) -> str | None:
    """Name no commit, for a ledger read without its repository."""
    return None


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


class Project(NamedTuple):
    """What the route asks of the project beside its ledger: a slice's start, and who reviews."""

    start_at: StartAt = no_start
    # The project's own reviewers follow the one the harness brings.
    roster: tuple[str, ...] = (REVIEWER,)


ALONE = Project()


class Slice(NamedTuple):
    """One requirement under way: its records, the owner's request behind it, and where its start is asked."""

    req_id: str
    records: tuple[Entry, ...]
    request: Entry | None
    project: Project


class Round(NamedTuple):
    """One recorded build and the reviewers' answers to it, in order."""

    build: Entry
    reviews: tuple[Entry, ...] = ()

    def by(self, reviewer: str) -> tuple[Entry, ...]:
        """Return one reviewer's answers to this build."""
        return tuple(
            entry
            for entry in self.reviews
            if isinstance(entry.record, ReviewFeedback)
            and entry.record.author == reviewer
        )

    def judged_by(self, reviewer: str) -> bool:
        """Tell whether the reviewer judged this build to the end."""
        own = self.by(reviewer)
        return bool(own) and not _is_incomplete(own[-1])

    def refused_by(self, reviewer: str) -> bool:
        """Tell whether the reviewer judged this build to the end and left something open."""
        return self.judged_by(reviewer) and not _is_clean(self.by(reviewer)[-1])

    @property
    def answered(self) -> bool:
        """Tell whether any reviewer judged this build to the end."""
        return any(not _is_incomplete(review) for review in self.reviews)


def _tags(review: Entry) -> set[str | None]:
    record = review.record
    if not isinstance(record, ReviewFeedback):
        return set()
    return {finding.tag for finding in record.findings}


def _is_approval(review: Entry) -> bool:
    record = review.record
    return isinstance(record, ReviewFeedback) and record.verdict == APPROVED


def _is_clean(review: Entry) -> bool:
    """Tell whether a review approves and leaves nothing open."""
    return _is_approval(review) and not _tags(review) & OPEN_TAGS


def _is_incomplete(review: Entry) -> bool:
    """Tell whether a review stopped early or dissents without a finding: nothing in it can be fixed."""
    tags = _tags(review)
    return tags == {TRUNCATION} or (not tags and not _is_approval(review))


def rounds_of(records: Sequence[Entry], roster: Sequence[str]) -> list[Round]:
    """Return a slice's builds in order, each with the reviews recorded before the next."""
    rounds: list[Round] = []
    for entry in records:
        if isinstance(entry.record, BuildPass):
            rounds.append(Round(entry))
        elif (
            rounds
            and isinstance(entry.record, ReviewFeedback)
            and entry.record.author in roster
        ):
            last = rounds[-1]
            rounds[-1] = last._replace(reviews=(*last.reviews, entry))
    return rounds


def slice_of(log: Sequence[Entry], req_id: str, project: Project) -> Slice:
    """Return one requirement's slice of the ledger."""
    records = tuple(entry for entry in log if entry.req_id == req_id)
    # A feature split into several requirements has one request, recorded
    # under the first of them.
    earlier = [entry for entry in log if records and entry.no < records[0].no]
    request = _latest(records, IntakeDecision) or _latest(earlier, IntakeDecision)
    return Slice(req_id, records, request, project)


def decide(
    log: Sequence[Entry], delta: tuple[str, ...] | None, project: Project = ALONE
) -> Decision:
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
    return _feature_decision(log, delta, slice_of(log, req_id, project))


def _feature_decision(
    log: Sequence[Entry], delta: tuple[str, ...] | None, current: Slice
) -> Decision:
    """Return who is next for the latest slice, or for another one left open beside it."""
    req_id, project = current.req_id, current.project
    latest = _slice_decision(current)
    if latest is None:
        return _left_open(log, req_id, project) or Decision(
            "escalate", (), "nothing-to-review", f"{req_id} has no build-pass yet"
        )
    if not rounds_of(current.records, project.roster):
        return latest
    # The scope lock holds before a review and after an approval alike: no
    # reading of the change stands in for the owner's decision.
    errors = _scope_errors(log, current, delta)
    if errors:
        return Decision("dispatch", (GENERALIST,), "scope-lock", "; ".join(errors))
    if latest.rule != COMPLETE:
        return latest
    return _left_open(log, req_id, project) or latest


def _slice_decision(current: Slice) -> Decision | None:
    """Return who is next for one slice, None while it holds the request alone."""
    rounds = rounds_of(current.records, current.project.roster)
    if not rounds:
        return _first_build_owed(current)
    return _build_owed(current.records, rounds) or _review_decision(current, rounds)


def _left_open(log: Sequence[Entry], done: str, project: Project) -> Decision | None:
    """Return the decision of the first other slice that is not built and approved, None without one."""
    for req_id in dict.fromkeys(str(entry.req_id) for entry in log):
        other = slice_of(log, req_id, project)
        if req_id == done or not REQ_ID.fullmatch(req_id):
            continue
        decision = _slice_decision(other)
        if decision is not None and decision.rule != COMPLETE:
            return decision
    return None


def _first_build_owed(current: Slice) -> Decision | None:
    red = _latest(current.records, BuildFailure)
    if red is not None and (halt := _prerequisite_halt(current.records, red)):
        return halt
    owed = [
        e for e in current.records if isinstance(e.record, (PrdEntry, BuildFailure))
    ]
    if not owed:
        return None
    # An owner who answered a requirement may have dropped it. One who answered
    # a red build has released it.
    last = owed[-1]
    if isinstance(last.record, PrdEntry) and _owner_spoke_after(current.records, last):
        return None
    return Decision(
        "dispatch",
        (GENERALIST,),
        "build-owed",
        f"{current.req_id} is specified and has no build-pass",
    )


def _prerequisite_halt(records: Sequence[Entry], red: Entry) -> Decision | None:
    """Return the halt of a build that only a person can unblock, None once the owner answered."""
    record = red.record
    if not isinstance(record, BuildFailure) or record.abort_reason != PREREQUISITE:
        return None
    if _owner_spoke_after(records, red):
        return None
    return Decision(
        "blocked",
        (),
        "build-prerequisite-missing",
        f"the build-failure at line {red.no} waits for something the owner must provide",
    )


def _build_owed(records: Sequence[Entry], rounds: Sequence[Round]) -> Decision | None:
    """Return the decision that asks for a new build when a later record overtook the latest one."""
    # An approval stands for the requirement and the design its build carried.
    # A late review of an overtaken build must not revive it.
    later = [e for e in records if e.no > rounds[-1].build.no]
    red = _latest(later, BuildFailure)
    if red is not None:
        if halt := _prerequisite_halt(records, red):
            return halt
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


def _review_decision(current: Slice, rounds: Sequence[Round]) -> Decision:
    """Ask each reviewer in turn, so none reads a build that an earlier one sent back."""
    latest = rounds[-1]
    for reviewer in current.project.roster:
        if not latest.judged_by(reviewer):
            return _review_owed(current, rounds, reviewer)
        halt = _dissent(current, rounds, reviewer)
        if halt is not None:
            return halt
    return Decision(
        "blocked",
        (),
        COMPLETE,
        f"the review at line {latest.reviews[-1].no} approves the latest build",
    )


def _dissent(current: Slice, rounds: Sequence[Round], reviewer: str) -> Decision | None:
    """Return what a reviewer's finished review asks for, None for an approval with nothing open."""
    review = rounds[-1].by(reviewer)[-1]
    if ESCALATE in _tags(review) and not _owner_spoke_after(current.records, review):
        return Decision(
            "blocked",
            (),
            "reviewer-escalation",
            f"the review at line {review.no} asks for the owner's decision",
        )
    if _is_clean(review):
        return None
    since = _since_the_owner(current.records, rounds)
    if sum(r.refused_by(reviewer) for r in since) > MAX_FIX_ROUNDS:
        return Decision(
            "blocked",
            (),
            ROUNDS_SPENT,
            f"{MAX_FIX_ROUNDS} fix rounds left findings open; the owner decides",
        )
    return Decision(
        "dispatch",
        (GENERALIST,),
        "findings-open",
        f"resolve the findings of the review at line {review.no}, then record a new build-pass",
    )


def _review_owed(current: Slice, rounds: Sequence[Round], reviewer: str) -> Decision:
    """Name a reviewer that has not judged the build to the end, or stop after repeated early ends."""
    latest = rounds[-1]
    since = _since_the_owner(current.records, rounds)
    if sum(r.answered for r in since if r is not latest) >= MAX_REVIEWED_BUILDS:
        return Decision(
            "blocked",
            (),
            ROUNDS_SPENT,
            f"{MAX_REVIEWED_BUILDS} builds were reviewed and another followed;"
            " the owner decides",
        )
    asked_from = max(latest.build.no, _owner_spoke_at(current.records))
    starts = sum(
        e.no > asked_from
        and isinstance(e.record, DispatchStart)
        and e.record.author == reviewer
        for e in current.records
    )
    if (
        sum(e.no > asked_from for e in latest.by(reviewer)) >= MAX_INCOMPLETE_REVIEWS
        or starts >= MAX_REVIEW_STARTS
    ):
        return Decision(
            "blocked",
            (),
            "review-incomplete",
            f"the build-pass at line {latest.build.no} has {starts} started reviews"
            f" by {reviewer} and no finished one; the owner decides",
        )
    return Decision(
        "dispatch",
        (reviewer,),
        REVIEW_OWED,
        f"the build-pass at line {latest.build.no} has no finished review by {reviewer}",
        reviewer_prompt(current, rounds, reviewer),
    )


def _owner_spoke_at(records: Sequence[Entry]) -> int:
    """Return the line of the owner's latest answer, 0 without one."""
    return max(
        (
            e.no
            for e in records
            if isinstance(e.record, (ConsultationResponse, HumanDecision))
            and e.record.author == HUMAN
        ),
        default=0,
    )


def _owner_spoke_after(records: Sequence[Entry], entry: Entry) -> bool:
    return _owner_spoke_at(records) > entry.no


def _since_the_owner(records: Sequence[Entry], rounds: Sequence[Round]) -> list[Round]:
    """Return the rounds reviewed since the owner's latest answer, which gives each bound anew."""
    spoke = _owner_spoke_at(records)
    return [r for r in rounds if r.reviews and r.reviews[-1].no > spoke]


def _overrides_of(records: Sequence[Entry]) -> object:
    entry = _latest(records, PrdEntry)
    return entry.raw.get("scope_overrides") if entry is not None else None


def _scope_errors(
    log: Sequence[Entry], current: Slice, delta: tuple[str, ...] | None
) -> list[str]:
    """Check the slice's latest requirement against the changed Non-Goals rows, as the team's Gate 1 does."""
    has_intake = any(
        isinstance(e.record, IntakeDecision) and e.record.author == HUMAN for e in log
    )
    by_line = {e.no: e for e in log}

    def lifted_elsewhere(row: str) -> bool:
        """Tell whether another slice of the feature quotes the owner for the row."""
        for req_id in {str(e.req_id) for e in log} - {current.req_id}:
            overrides = _overrides_of([e for e in log if e.req_id == req_id])
            items = overrides if isinstance(overrides, list) else []
            own = [
                item
                for item in items
                if isinstance(item, dict) and item.get("non_goal_id") == row
            ]
            sources = OverrideSources(req_id, has_intake, by_line)
            if own and not scope_lock_errors(own, (row,), sources):
                return True
        return False

    overrides = _overrides_of(current.records)
    items = overrides if isinstance(overrides, list) else []
    named = {i.get("non_goal_id") for i in items if isinstance(i, dict)}
    if delta is not None:
        delta = tuple(r for r in delta if r in named or not lifted_elsewhere(r))
    sources = OverrideSources(current.req_id, has_intake, by_line)
    return scope_lock_errors(overrides, delta, sources)


def _latest(records: Sequence[Entry], kind: type) -> Entry | None:
    return next((e for e in reversed(records) if isinstance(e.record, kind)), None)


def _change_command(current: Slice) -> str:
    """Return the command that prints the slice's change set, from the commit it started on."""
    # The harness reads the start from its router's record, which this shape
    # does not write. Without it the command compares with the default branch,
    # and the diff holds every earlier commit, an installed harness included.
    opened = seconds_of(current.records[0].ts)
    start = None if opened is None else current.project.start_at(opened)
    if start is not None:
        return f"{CHANGE_SET} --base {start}"
    return f"{CHANGE_SET} --feature {current.req_id}"


def reviewer_prompt(current: Slice, rounds: Sequence[Round], reviewer: str) -> str:
    """Return the reviewer's prompt: the slice, the round, and the ledger lines to read."""
    # A build nobody reviewed is no round: counted, it would make the first
    # review critical-only.
    records = current.records
    number = 1 + sum(r.refused_by(reviewer) for r in rounds[:-1])
    lines = [f"Review {current.req_id}, round {number}.", f"Ledger: {LEDGER}."]
    if current.request is not None:
        lines.append(f"The owner's request and decisions: line {current.request.no}.")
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
    lines.append(f"The change: `{_change_command(current)}`")
    earlier = [str(review.no) for r in rounds for review in r.by(reviewer)]
    if earlier:
        lines.append(f"Your earlier reviews: line {', '.join(earlier)}.")
    if reviewer != REVIEWER:
        # The one reviewer's definition says this itself; a project's own was
        # written for the team.
        lines.append(
            "Before the change, read the project's own chapters of `AGENTS.md`,"
            " then the documents in `docs/` your checks rest on. Leave the"
            " `design-block` unread: it is the author's account."
        )
    if number >= CRITICAL_ONLY_ROUND:
        lines.append(
            f"Review round {number}: critical-only. Withhold approval only for a "
            "defect that must not merge; record the rest as recommendations."
        )
    return "\n".join(lines)


def _is_inside(path: Path) -> bool:
    """Tell whether a path, its links followed, lies in the project."""
    return path.resolve().is_relative_to(Path.cwd().resolve())


def _is_foreign(ledger: Path) -> bool:
    """Tell whether the ledger leads out of the project, has a second name, or is no file."""
    # The eval runner starts this engine on the host, over what a session left.
    if not all(_is_inside(path) for path in (ledger, ledger.parent)):
        return True
    return ledger.exists() and (not ledger.is_file() or ledger.stat().st_nlink > 1)


def _breaks_a_schema(entries: Sequence[LogEntry]) -> bool:
    """Tell whether a record was written past the append command's check."""
    try:
        return bool(log_schema_errors(entries, SCHEMAS, read_layout(LAYOUT)))
    except SchemaError:
        return True


def project_roster(layout: Mapping[str, object] | None) -> tuple[str, ...] | None:
    """Return the reviewer and the project's own from its layout, None for a malformed list."""
    declared = reviewer_roster(dict(layout or {})).roster
    if declared is None:
        return None
    # The team's four stand in the harness's roster; the one reviewer holds their checks.
    extras = tuple(name for name in declared if name not in ROSTER_FLOOR)
    if not all(REVIEWER_NAME.fullmatch(name) for name in extras):
        return None
    return tuple(dict.fromkeys((REVIEWER, *extras)))


def _commit_at(moment: float) -> str | None:
    """Return the last commit of HEAD's history made by a moment, so work committed since stays in the change."""
    # A base names a commit of this repository alone: a declared member would
    # be asked for it too.
    if GitRepository().member_folders() != frozenset():
        return None
    try:
        # The gateway names no commit by time in a released harness, so its own
        # hardened call is used. Commit times carry whole seconds.
        found = gitcall._answer(
            "rev-list", "-1", f"--before=@{int(moment)}", "HEAD", root=None
        )
    except OSError:
        return None
    return found if found is not None and COMMIT_ID.fullmatch(found) else None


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
    roster = project_roster(read_layout(LAYOUT))
    if roster is None:
        return Decision(
            "blocked",
            (),
            "bad-layout",
            "extra_reviewers in scripts/layout.toml is no list of *-reviewer names",
        )
    log = typed_log(entries)
    decision = decide(log, non_goal_delta(GitRepository()), Project(_commit_at, roster))
    return _held_to_files(decision, _latest(log, BuildPass))


def _held_to_files(decision: Decision, build: Entry | None) -> Decision:
    """Keep the files' state when a build goes to review, and withhold completion once they changed."""
    if build is None:
        return decision
    if decision.rule == REVIEW_OWED:
        _keep_reviewed_state(build)
    edited = _edited_since_review(build) if decision.rule == COMPLETE else []
    if not edited:
        return decision
    return Decision(
        "dispatch",
        (GENERALIST,),
        "edited-after-build",
        f"{len(edited)} files changed since the build-pass at line {build.no} went"
        f" to review: {', '.join(edited[:MAX_NAMED_FILES])}; run the gate and"
        " record a new build-pass",
    )


def _file_states() -> dict[str, str]:
    """Return a digest of each file git does not ignore; a link counts by its target's name."""
    states = {}
    for name in gitcall.unignored_files():
        path = Path(name)
        # A session can put a link in a folder's place, and the runner asks
        # this on the host.
        if not _is_inside(path.parent):
            continue
        if path.is_symlink():
            states[name] = f"link to {path.readlink()}"
        elif path.is_file():
            with path.open("rb") as handle:
                states[name] = hashlib.file_digest(handle, "sha256").hexdigest()
    return states


def _state_file(build: Entry) -> Path:
    # Line numbers start again with each cleared ledger, so the record names its file.
    record = json.dumps(build.raw, sort_keys=True).encode()
    return Path(REVIEWED_STATE.format(hashlib.sha256(record).hexdigest()[:16]))


def _keep_reviewed_state(build: Entry) -> None:
    """Keep what the files held when a build first went to review."""
    # Opened as a new file: a later call keeps the first state, and a link a
    # session left at the name is not followed.
    with contextlib.suppress(OSError, gitcall.GitError):
        states = json.dumps(_file_states())
        with _state_file(build).open("x", encoding="utf-8") as handle:
            handle.write(states)


def _edited_since_review(build: Entry) -> list[str]:
    """Return the files that differ from the state the build went to review with, none where no state was kept."""
    try:
        kept = json.loads(_state_file(build).read_text(encoding="utf-8"))
        now = _file_states()
    except (OSError, ValueError, gitcall.GitError):
        return []
    if not isinstance(kept, dict):
        return []
    return sorted(name for name in {*kept, *now} if kept.get(name) != now.get(name))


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
