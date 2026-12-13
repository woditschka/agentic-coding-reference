#!/usr/bin/env python3
"""Give every agent one deterministic tool over the ledger: append, validate, query, route, show, view.

The composition root of the handoff package; it imports the package in submodule
form only. Every command works on the project of the working directory, but a
reader given its ledger and each file it reads by their options, which needs
none. Exit codes: 0 success, 1 a validation, parse, or I/O failure, 2 usage, no
project, or a refused default ledger, 3 no matching record. Route and view
report their state in the output, not the code.
"""

import sys

# This check runs on an interpreter older than the code targets. Everything
# down to the exit stays within what such an interpreter parses and imports.
if sys.version_info < (3, 11):  # noqa: UP036  # pragma: no cover
    sys.stderr.write(
        "handoff.py: needs Python 3.11 or later, found "
        f"{sys.version.split()[0]} at {sys.executable}. "
        "Install Python 3.11 or later and put it first on the PATH.\n"
    )
    raise SystemExit(2)

import argparse
import dataclasses
import json
import os
import re
import stat
import time
import tomllib
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any, TypeAlias

# Bytecode beside the engines is an entry the plugin's checksum list does not
# name, and a stale file can load in place of its source. The assignment sits
# in a block, which keeps the imports below it lint-clean.
if not sys.dont_write_bytecode:
    sys.dont_write_bytecode = True

# A load by path from another working directory has no entry for this
# directory on sys.path; the package imports below need one.
if (_HERE := str(Path(__file__).resolve().parent)) not in sys.path:
    sys.path.insert(0, _HERE)

from handoff.autofix import audit_log
from handoff.board import BoardOptions
from handoff.cost import build_cost_lookup
from handoff.gates import (
    answer_names_no_halt,
    criteria_over_maximum,
    design_block_uncovered,
    design_sync_missing,
    owes_coverage_trace,
    responding_to_dangling,
    review_anchor_missing,
    start_unnamed,
)
from handoff.grading_engine import (
    ENGINE_TIMEOUT_SECONDS,
    EngineTimeoutError,
    run_grading_engine,
)
from handoff.ledger import (
    STANDING_HALTS,
    STANDING_RULE,
    Entry,
    failures_since,
    latest_of,
    typed_log,
    unanswered_halt,
    unstarted_substantive,
)
from handoff.non_goals import non_goal_delta
from handoff.records import (
    HUMAN,
    IMPLEMENTER,
    OVERRIDE_RULE,
    PLAN_ENGINE,
    ROOT,
    ROSTER_FLOOR,
    ROUTE_ENGINE,
    ROUTINE_IMPLEMENTER,
    SHIPPED_AGENTS,
    BuildPass,
    DesignBlock,
    DispatchStart,
    HumanDecision,
    IntakeDecision,
    PrdEntry,
    ReviewFeedback,
    RouteDecision,
    parse_record,
)
from handoff.repository import GitRepository, head_commit, head_commit_seconds
from handoff.roster import auto_grade, reviewer_roster
from handoff.routing import (
    AGENT_NAME,
    Decision,
    RouteInput,
    blocked,
    escalate,
    route_decision,
)
from handoff.schema import (
    LogEntry,
    SchemaError,
    canonicalize,
    crlf_errors,
    decode_error,
    dumps_canonical,
    layout_lookup,
    load_schema,
    loads_strict,
    log_schema_errors,
    only_missing_log,
    parse_log,
    parse_log_lenient,
    read_layout,
    sanitize,
    ts_now,
    validate_record,
)
from handoff.tiers import implementer_tier, window_tiers
from handoff.timestamps import seconds_of
from handoff.view import render_view, render_view_md
from project import NO_PROJECT_EXIT, NoProjectError, enter_project, from_origin

# The project's own files, spelled from its root.
DEFAULT_LOG = ".scratch/handoff.jsonl"
# The doctor's manifest beside this file names where each tool keeps an
# agent's definition.
AGENT_MANIFEST = Path(__file__).resolve().parent / "doctor-expectations.toml"
DEFAULT_SCHEMAS = "schemas/scratch"
DEFAULT_LAYOUT = "scripts/layout.toml"
NO_MATCH_EXIT = 3
ENGINE_TAIL_LINES = 3
# A full trace names at most a few dozen obligations; the cap bounds a runaway child.
COVERAGE_GAP_LINES = 60
# The grading engine's exit code for a trace with gaps; any other failure is a check that could not run.
TRACE_GAPS_EXIT = 3
# One bounded re-read outlasts a concurrent append caught before its newline landed.
ROUTE_REREAD_DELAY_SECONDS = 0.05


# The subparser action is generic in the stubs only; the string form keeps
# the annotation unevaluated at definition on every supported Python.
Subcommands: TypeAlias = "argparse._SubParsersAction[argparse.ArgumentParser]"


ROUTE_DECISION = "route-decision"
GRADER_FEATURES = "grader-features"
REVIEW_PLAN = "review-plan"
# Decisions about the ledger or the call, not about a slice's state: a
# record of one would open a slice that has no agent record.
UNRECORDED_RULES = frozenset({STANDING_RULE, "unknown-req-id", "dirty-log"})


def report(message: str) -> None:
    """Print one message on the tool's stderr channel."""
    print(f"handoff.py: {message}", file=sys.stderr)


def fail(message: str) -> int:
    """Report the message and return the failure exit code."""
    report(message)
    return 1


class AppendRefusedError(Exception):
    """An append the gates refuse; the messages name the fix."""

    def __init__(self, *messages: str) -> None:
        """Carry one message per problem, in the order the gate found them."""
        super().__init__(messages[0] if messages else "")
        self.messages = list(messages)


def require_clean_log(path: str) -> list[LogEntry] | None:
    """Parse the log, or report every problem and return None."""
    entries, errors = parse_log(path)
    if errors:
        for error in errors:
            report(error)
        report("log is not clean — run validate")
        return None
    return entries


# --- append ------------------------------------------------------------------


def _line_count(path: Path) -> int:
    """Count the log's lines; a last line missing its newline is still a line."""
    if not path.exists():
        return 0
    data = path.read_bytes()
    return data.count(b"\n") + (0 if not data or data.endswith(b"\n") else 1)


def _clean_log(file_arg: str) -> tuple[Entry, ...]:
    """Type the whole log, or refuse the append while the log is not clean."""
    entries, parse_errors = parse_log(file_arg)
    if not only_missing_log(parse_errors):
        raise AppendRefusedError(*parse_errors, "log is not clean — run validate")
    return typed_log(entries)


def _append_gates(args: argparse.Namespace, raw: dict[str, Any]) -> None:
    """Run the append-time gate of the record's type; a refusal raises."""
    path = Path(args.file)
    record = parse_record(raw)
    refusal: str | None = None
    if isinstance(record, ReviewFeedback) and path.exists():
        refusal = review_anchor_missing(typed_log(parse_log_lenient(args.file)), record)
    elif isinstance(record, BuildPass) and path.exists():
        log = typed_log(parse_log_lenient(args.file))
        refusal = design_sync_missing(log, record)
        if refusal is None and owes_coverage_trace(log, record):
            _coverage_trace_gate(args, raw)
    elif isinstance(record, DispatchStart):
        refusal = responding_to_dangling(record, _line_count(path)) or start_unnamed(
            typed_log(parse_log_lenient(args.file)), record
        )
    elif isinstance(record, HumanDecision):
        refusal = answer_names_no_halt(typed_log(parse_log_lenient(args.file)), record)
    elif isinstance(record, PrdEntry):
        refusal = criteria_over_maximum(record)
    elif isinstance(record, DesignBlock):
        log = _clean_log(args.file)
        candidate = Entry(len(log) + 1, raw, record)
        refusal = design_block_uncovered(log, candidate, GitRepository())
    if refusal:
        raise AppendRefusedError(refusal)


def _coverage_trace_gate(args: argparse.Namespace, record: dict[str, Any]) -> None:
    """Refuse a build-pass whose coverage trace the grading engine finds incomplete or cannot check."""
    req_id = record.get("req_id")
    if not isinstance(req_id, str) or not _REQ_ID_ARGV.fullmatch(req_id):
        raise AppendRefusedError(
            "build-pass req_id is not a clean REQ-XX-NNN token — its coverage "
            "trace cannot be checked"
        )
    ledger = str(Path(args.file).resolve())
    try:
        result = run_grading_engine(
            ["coverage-check", "--feature", req_id, "--ledger", ledger],
            stdin=json.dumps(record),
        )
    except EngineTimeoutError as exc:
        raise AppendRefusedError(
            _check_not_run(f"timed out after {ENGINE_TIMEOUT_SECONDS} seconds")
        ) from exc
    except OSError as exc:
        raise AppendRefusedError(_check_not_run(str(exc))) from exc
    if result.returncode == 0:
        return
    lines = [
        sanitize(line) for line in (result.stderr or result.stdout).strip().splitlines()
    ]
    if result.returncode != TRACE_GAPS_EXIT:
        raise AppendRefusedError(
            *lines[-ENGINE_TAIL_LINES:],
            _check_not_run(f"grading.py coverage-check exited {result.returncode}"),
        )
    raise AppendRefusedError(
        *lines[-COVERAGE_GAP_LINES:],
        "build-pass refused: its coverage trace is incomplete — run `python3 "
        f"scripts/agent-team/grading.py coverage-map --feature {req_id}`, name the tests "
        "for every criterion and edge case marked owed in the `coverage` field "
        "(handoff-append skill § Build-Pass Coverage Trace), and re-append",
    )


def _check_not_run(cause: str) -> str:
    return (
        f"build-pass refused: the coverage check could not run: {sanitize(cause)} "
        "— nothing appended; the trace itself was not judged"
    )


def _validated_record(
    args: argparse.Namespace,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Read the record from stdin, stamp its time, and validate it against its schema."""
    try:
        record = loads_strict(sys.stdin.read())
    except UnicodeDecodeError as exc:
        raise AppendRefusedError(f"stdin is not valid UTF-8: {exc.reason}") from exc
    except ValueError as exc:
        raise AppendRefusedError(
            f"stdin is not valid JSON: {decode_error(exc)}"
        ) from exc
    if not isinstance(record, dict):
        raise AppendRefusedError("record must be a JSON object")
    if record.get("type") != args.type:
        raise AppendRefusedError(
            f"record type {json.dumps(record.get('type'))} does not match argument '{args.type}'"
        )
    if args.type == ROUTE_DECISION:
        raise AppendRefusedError(
            "route-decision is the engine's record: `route --record` and "
            "`route-override` write it, and no agent appends one"
        )
    if args.type == GRADER_FEATURES:
        raise AppendRefusedError(
            "grader-features is the engine's record: `grading.py extract` "
            "writes it, and no agent appends one"
        )
    if args.type == REVIEW_PLAN and record.get("author") == PLAN_ENGINE:
        raise AppendRefusedError(
            "a review-plan authored review-plan-engine is the engine's record: "
            "`grading.py review-plan` writes it; the review-planner appends its "
            "own plan under its own name"
        )
    record["ts"] = ts_now()
    try:
        schema = load_schema(args.schemas, args.type, read_layout(args.layout))
    except SchemaError as exc:
        raise AppendRefusedError(str(exc)) from exc
    errors = validate_record(record, schema)
    if errors:
        raise AppendRefusedError(*errors)
    return record, schema


def _append_line(path: Path, line: str) -> int:
    """Append one canonical line and return its line number, exact under concurrent appends."""
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = line.encode("utf-8") + b"\n"
    # One write on an append-only descriptor lands atomically at the end; a
    # pre-write tail check could mistake a concurrent write for damage.
    flags = (
        os.O_WRONLY
        | os.O_CREAT
        | os.O_APPEND
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_BINARY", 0)
    )
    try:
        descriptor = os.open(path, flags, 0o644)
        try:
            written = os.write(descriptor, payload)
            end = os.lseek(descriptor, 0, os.SEEK_CUR)
        finally:
            os.close(descriptor)
    except OSError as exc:
        raise AppendRefusedError(f"cannot append to {path}: {exc}") from exc
    if written != len(payload):
        raise AppendRefusedError(
            f"short write ({written} of {len(payload)} bytes) — the record is "
            "damaged; run validate before appending further"
        )
    # Bytes before this descriptor's end never change in an append-only log,
    # so the newline count of that prefix is this record's line number.
    prefix = path.read_bytes()[:end]
    start = end - len(payload)
    if start > 0 and prefix[start - 1 : start] != b"\n":
        report(
            "prior record was truncated — this record landed on the same line; "
            "run validate and repair"
        )
    return prefix.count(b"\n")


def _after_build_pass(args: argparse.Namespace, record: dict[str, Any]) -> None:
    """Run the review-plan engine after a build-pass on the default ledger."""
    if _targets_default_log(args.file):
        _run_review_plan_engine(record)
    else:
        report(
            "build-pass appended to a redirected ledger — no review-plan appended; "
            "route falls back to the full battery"
        )


def _canonical_line(record: dict[str, Any], schema: dict[str, Any]) -> str:
    """Return the record's canonical line, refusing one that cannot be written as UTF-8 or walked."""
    try:
        line = dumps_canonical(canonicalize(record, schema, schema))
        line.encode("utf-8")
    except RecursionError:
        raise AppendRefusedError("record nests too deep to write") from None
    except UnicodeEncodeError as exc:
        raise AppendRefusedError(
            f"record carries a character UTF-8 cannot encode ({exc.reason})"
        ) from None
    return line


def cmd_append(args: argparse.Namespace) -> int:
    """Validate a record from stdin and append it in canonical form."""
    try:
        record, schema = _validated_record(args)
        _append_gates(args, record)
        line = _canonical_line(record, schema)
        line_no = _append_line(Path(args.file), line)
    except AppendRefusedError as refused:
        for message in refused.messages:
            report(message)
        return 1
    print(f"appended {args.type} at line {line_no}")
    if args.type == "build-pass":
        _after_build_pass(args, record)
    return 0


_REQ_ID_ARGV = re.compile(r"REQ-[A-Z]+-[0-9]{3}")


def _targets_default_log(file_arg: str) -> bool:
    """Return whether the append landed on the default ledger, however spelled."""
    if file_arg == DEFAULT_LOG:
        return True
    try:
        return Path(file_arg).resolve() == Path(DEFAULT_LOG).resolve()
    except OSError:
        return False


def _run_review_plan_engine(record: dict[str, Any]) -> None:
    """Run the review-plan engine as a child; every defect degrades to the full battery."""
    engine = Path(__file__).resolve().parent / "grading.py"
    if not engine.is_file():
        report(
            "scripts/agent-team/grading.py not found — no review-plan appended; "
            "route falls back to the full battery"
        )
        return
    req_id = record.get("req_id")
    # The one variable argv element is re-checked here: a caller-supplied
    # schema may be permissive, and fullmatch rejects the trailing newline.
    if not isinstance(req_id, str) or not _REQ_ID_ARGV.fullmatch(req_id):
        report(
            "build-pass req_id is not a clean REQ-XX-NNN token — "
            "no review-plan appended; route falls back to the full battery"
        )
        return
    try:
        result = run_grading_engine(["review-plan", "--feature", req_id])
    except (OSError, EngineTimeoutError) as exc:
        report(
            f"review-plan engine did not run ({exc}) — route falls back to the full battery"
        )
        return
    if result.returncode != 0:
        tail = (
            (result.stderr or result.stdout).strip().splitlines()[-ENGINE_TAIL_LINES:]
        )
        for line in tail:
            report(sanitize(line))
        report(
            "review-plan engine failed — no plan appended; route falls back to the full battery"
        )
        return
    summary = result.stdout.strip()
    if summary:
        print(sanitize(summary))


# --- validate ----------------------------------------------------------------


def _schema_errors(entries: list[LogEntry], args: argparse.Namespace) -> list[str]:
    """Check every record against its schema."""
    try:
        layout = read_layout(args.layout)
    except SchemaError as exc:
        return [str(exc)]
    return log_schema_errors(entries, args.schemas, layout)


def _dispatch_start_warnings(entries: list[LogEntry]) -> list[str]:
    """Warn about a substantive record whose author never appended a dispatch-start for its slice."""
    return [
        f"warning: line {entry.no}: {sanitize(str(entry.type_name))} by "
        f"{sanitize(str(entry.author))} has no prior dispatch-start for "
        f"{sanitize(str(entry.req_id))} — truncation detection is blind to that dispatch"
        for entry in unstarted_substantive(typed_log(entries))
    ]


def cmd_validate(args: argparse.Namespace) -> int:
    """Parse and schema-check every record in the log."""
    entries, errors = parse_log(args.file)
    errors += crlf_errors(args.file)
    errors += _schema_errors(entries, args)
    if errors:
        for error in errors:
            report(error)
        return 1
    for warning in _dispatch_start_warnings(entries):
        report(warning)
    print(f"{len(entries)} records valid")
    return 0


# --- the autofix audit -------------------------------------------------------


def cmd_audit_autofix(args: argparse.Namespace) -> int:
    """Re-validate the open autofix records and detect uncovered design-doc edits, log-wide."""
    entries, parse_errors = parse_log(args.file)
    if not only_missing_log(parse_errors):
        for error in parse_errors:
            report(error)
        return fail("log is not clean — run validate")
    audit = audit_log(typed_log(entries), GitRepository())
    for failure in audit.failures:
        report(sanitize(failure))
    if audit.note is None:
        return fail("cannot read the git worktree state; the audit fails closed")
    if audit.failures:
        return 1
    print(f"autofix audit clean: {audit.validated} record(s) validated, {audit.note}")
    return 0


# --- queries -----------------------------------------------------------------


def _terminal_json(record: dict[str, Any], indent: int | None = None) -> str:
    """Serialize a record for a terminal: the same JSON value, every non-ASCII and control character escaped.

    The canonical ledger form keeps its characters; only what is printed is
    escaped. ASCII escaping leaves DEL raw, so it is escaped here.
    """
    text = json.dumps(
        record,
        ensure_ascii=True,
        indent=indent,
        separators=None if indent else (", ", ": "),
    )
    return text.replace("\x7f", "\\u007f")


def cmd_latest(args: argparse.Namespace) -> int:
    """Print the latest record matching the type and, when given, the slice."""
    entries = require_clean_log(args.file)
    if entries is None:
        return 1
    match: LogEntry | None = None
    for no, record in entries:
        if record.get("type") != args.type:
            continue
        if args.req_id and record.get("req_id") != args.req_id:
            continue
        match = LogEntry(no, record)
    if match is None:
        scope = f" for {args.req_id}" if args.req_id else ""
        report(f"no {args.type} record{scope}")
        return NO_MATCH_EXIT
    no, record = match
    if args.pretty:
        print(f"line {no}:")
        print(_terminal_json(record, indent=2))
    else:
        prefix = f"{no}\t" if args.with_line else ""
        print(prefix + _terminal_json(record))
    return 0


def _retry_maximum(schemas_dir: str) -> int | None:
    """Return the build-failure schema's retry maximum, or None when it cannot be read."""
    try:
        schema = load_schema(schemas_dir, "build-failure")
    except SchemaError:
        return None
    maximum = schema.get("properties", {}).get("retry", {}).get("maximum")
    return maximum if isinstance(maximum, int) else None


def cmd_next_retry(args: argparse.Namespace) -> int:
    """Print the next build-failure retry value for the slice."""
    entries = require_clean_log(args.file)
    if entries is None:
        return 1
    records = [entry for entry in typed_log(entries) if entry.req_id == args.req_id]
    design = latest_of(records, DesignBlock)
    if design is None:
        report(f"no design-block record for {args.req_id}")
        return NO_MATCH_EXIT
    failures = failures_since(records, design[0].no)
    value = failures + 1
    maximum = _retry_maximum(args.schemas)
    if maximum is not None and value > maximum:
        report(
            f"retry {value} exceeds the schema maximum ({maximum})"
            " — escalate per Build-Failure Recovery instead of appending"
        )
    print(value)
    return 0


def _route_layout(layout_arg: str) -> tuple[dict[str, Any], Decision | None]:
    """Read the layout for routing; an unparseable file blocks the roster gate closed."""
    try:
        return read_layout(layout_arg), None
    except SchemaError as exc:
        return {}, blocked("layout-unreadable", f"{exc}; the roster gate fails closed")


def _decide(args: argparse.Namespace) -> Decision:
    """Compute the routing decision for the log, including the two states routing never sees."""
    entries, errors = parse_log(args.file)
    if not only_missing_log(errors):
        time.sleep(ROUTE_REREAD_DELAY_SECONDS)
        entries, errors = parse_log(args.file)
    if errors and not entries and only_missing_log(errors):
        return escalate(
            "no-active-slice",
            "no handoff log; classify the request per the Agent Selection table",
        )
    if errors:
        return blocked(
            "dirty-log",
            "handoff log failed strict parse; run validate and repair upstream",
            errors=errors,
        )
    layout, unreadable = _route_layout(args.layout)
    if unreadable is not None:
        return unreadable
    # Any prd-entry in the log computes the delta: the over-approximation
    # keeps a degraded record from suppressing the input Gate 1 reads.
    delta: tuple[str, ...] | None = ()
    if any(r.get("type") == "prd-entry" for _, r in entries):
        delta = non_goal_delta(GitRepository())
    return route_decision(RouteInput(entries, args.req_id, args.schemas, layout, delta))


def cmd_route(args: argparse.Namespace) -> int:
    """Print the routing decision as one JSON object; the exit code is always 0."""
    decision = _decide(args)
    if args.record:
        line = _record_decision(args, decision)
        if line is not None and decision.rule in STANDING_HALTS:
            # The line the human's answer has to name.
            decision = dataclasses.replace(
                decision, context={**decision.context, "halt_line": line}
            )
    # ASCII escaping keeps agent-authored text from reaching the terminal raw.
    print(json.dumps(decision.as_json()))
    return 0


def _record_decision(args: argparse.Namespace, decision: Decision) -> int | None:
    """Append the decision as a route-decision record and return its line, or None when none is written."""
    # A defect here never costs the decision itself: route still prints it.
    if not decision.req_id or decision.rule in UNRECORDED_RULES:
        return None
    log = typed_log(parse_log_lenient(args.file))
    record: dict[str, Any] = {
        "type": ROUTE_DECISION,
        "req_id": decision.req_id,
        "ts": ts_now(),
        "author": ROUTE_ENGINE,
        "decision": decision.kind,
        "rule": decision.rule,
        "basis": len(log),
    }
    if decision.kind == "dispatch":
        record["next"] = list(decision.next)
    then = decision.context.get("then")
    if isinstance(then, list) and then:
        record["then"] = [str(owner) for owner in then]
    # A halt or a judgment decided twice is one decision. A dispatch decided
    # twice is recorded twice: the repeats are how the router counts an
    # agent that returns nothing.
    if decision.kind != "dispatch" and _repeats_latest_decision(log, record):
        return None
    start = _slice_start(args, log, decision.req_id)
    if start is not None:
        record["start"] = start
    return _append_engine_record(args, record)


def _slice_start(
    args: argparse.Namespace, log: Sequence[Entry], req_id: str
) -> dict[str, Any] | None:
    """Return the commits a slice starts from, when the ledger proves no work precedes this decision; None otherwise.

    The review of the whole slice compares against these commits. The proof
    has two parts: the requirement holds its intake and nothing else, and
    HEAD was committed no later than the requirement's first record. Without
    it no start is written, and the review fails closed to the full roster.
    """
    records = [entry for entry in log if entry.req_id == req_id]
    untouched = all(isinstance(entry.record, IntakeDecision) for entry in records)
    if not records or not untouched or not _targets_default_log(args.file):
        return None
    opened = seconds_of(records[0].ts)
    commit = head_commit()
    if opened is None or commit is None or not _committed_by(opened, None):
        return None
    start: dict[str, Any] = {"commit": commit}
    members = _member_starts(args.layout, opened)
    if members:
        start["members"] = members
    return start


def _committed_by(moment: float, directory: str | None) -> bool:
    """Return whether the repository's HEAD was committed no later than a moment; an unreadable time is not."""
    committed = head_commit_seconds(directory)
    # Commit times carry whole seconds, so the record's second counts as a whole.
    return committed is not None and committed <= int(moment)


def _member_starts(layout_arg: str, opened: float) -> dict[str, str]:
    """Return the HEAD commit of every declared workspace member committed by the slice's opening, by member key."""
    try:
        declared = layout_lookup(read_layout(layout_arg), "workspace.members")
    except SchemaError:
        return {}
    starts: dict[str, str] = {}
    if not isinstance(declared, dict):
        return starts
    for key, entry in declared.items():
        path = entry.get("path") if isinstance(entry, dict) else None
        if not isinstance(path, str) or not path:
            continue
        commit = head_commit(path)
        if commit is not None and _committed_by(opened, path):
            starts[key] = commit
    return starts


def _repeats_latest_decision(log: Sequence[Entry], record: dict[str, Any]) -> bool:
    """Return whether the slice's last record is a route-decision that says the same."""
    slice_records = [entry for entry in log if entry.req_id == record["req_id"]]
    if not slice_records:
        return False
    last = slice_records[-1].record
    return (
        isinstance(last, RouteDecision)
        and last.decision == record["decision"]
        and last.rule == record["rule"]
    )


def _append_engine_record(
    args: argparse.Namespace, record: dict[str, Any]
) -> int | None:
    """Validate and append a record the engine authored; report any defect and return None."""
    try:
        schema = load_schema(args.schemas, ROUTE_DECISION, read_layout(args.layout))
    except SchemaError as exc:
        report(f"route-decision not recorded: {exc}")
        return None
    errors = validate_record(record, schema)
    if errors:
        report("route-decision not recorded: " + "; ".join(errors))
        return None
    line = dumps_canonical(canonicalize(record, schema, schema))
    try:
        return _append_line(Path(args.file), line)
    except AppendRefusedError as exc:
        report("route-decision not recorded: " + "; ".join(exc.args))
        return None


def _next_refusal(args: argparse.Namespace) -> str | None:
    """Name why the override's agents cannot be dispatched, or None when each is an agent of the project."""
    unnamed = [
        agent
        for agent in args.next
        if agent == HUMAN or not AGENT_NAME.fullmatch(agent)
    ]
    if unnamed:
        return "--next names no agent: " + ", ".join(sanitize(a) for a in unnamed)
    # The project's own layout, whatever layout the command was given: the
    # question is who the project's agents are.
    try:
        roster = reviewer_roster(read_layout(DEFAULT_LAYOUT))
    except SchemaError as exc:
        return f"{exc}, so the agents of the project cannot be told"
    if roster.roster is None:
        return f"{roster.error}, so the agents of the project cannot be told"
    unknown = _unknown_agents(args.next, roster.roster)
    if unknown:
        return (
            "--next names no agent of the project: "
            + ", ".join(unknown)
            + ". An agent is one the harness ships, a reviewer the layout "
            "adds, or one with a definition file in a tool's agents folder"
        )
    return None


def _override_refusal(args: argparse.Namespace) -> str | None:
    """Name why an override cannot be recorded, or None when it may."""
    if not _REQ_ID_ARGV.fullmatch(args.req_id):
        return "--req-id is not a requirement id"
    if refusal := _next_refusal(args):
        return refusal
    if not args.reason.strip():
        return "--reason is empty"
    log = typed_log(parse_log_lenient(args.file))
    records = [entry for entry in log if entry.req_id == args.req_id]
    if not records:
        return f"no records for {args.req_id}"
    halt = unanswered_halt(records)
    if halt is not None:
        return (
            f"the halt recorded at line {halt.no} has no answer; an override never "
            "lifts a halt. The human's answer is a human-decision record naming that line"
        )
    return None


def _unknown_agents(names: list[str], roster: tuple[str, ...]) -> list[str]:
    """Return the plain agent names that are none of the project's agents."""
    known = SHIPPED_AGENTS | frozenset(roster)
    definitions = _agent_definition_paths()
    return [
        name
        for name in names
        if name not in known
        and not any(
            _is_definition(path.replace("{name}", name)) for path in definitions
        )
    ]


def _is_definition(rel: str) -> bool:
    """Tell whether the project holds a regular file under exactly this name."""
    path = Path(rel)
    try:
        # A file system that folds case answers for README.md when asked for
        # readme.md, so the name is compared as the folder lists it.
        listed = any(child.name == path.name for child in path.parent.iterdir())
        # A link anywhere on the way, the tool's folder included, leads to
        # files the project does not hold.
        linked = path.is_symlink() or any(p.is_symlink() for p in path.parents)
        return listed and path.is_file() and not linked
    except OSError:
        return False


def _agent_definition_paths() -> tuple[str, ...]:
    """Return each tool's path of an agent's definition, with {name} for the agent; none when the manifest cannot be read."""
    try:
        manifest = tomllib.loads(AGENT_MANIFEST.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ()
    paths = layout_lookup(manifest, "reviewers.tool_dirs")
    if not isinstance(paths, dict):
        return ()
    return tuple(
        path for path in paths.values() if isinstance(path, str) and "{name}" in path
    )


def cmd_route_override(args: argparse.Namespace) -> int:
    """Record a dispatch ordered off the table; exit 1 when it cannot be recorded."""
    refusal = _override_refusal(args)
    if refusal is not None:
        return fail(f"override not recorded: {refusal}")
    record: dict[str, Any] = {
        "type": ROUTE_DECISION,
        "req_id": args.req_id,
        "ts": ts_now(),
        "author": ROOT,
        "decision": "dispatch",
        "rule": OVERRIDE_RULE,
        "next": list(args.next),
        "basis": _line_count(Path(args.file)),
        "reason": sanitize(args.reason),
    }
    if _append_engine_record(args, record) is None:
        return 1
    print(f"recorded override: dispatch {', '.join(args.next)} for {args.req_id}")
    return 0


def cmd_tier(args: argparse.Namespace) -> int:
    """Print the tier ladder's implementer tier for a slice as JSON, failing closed to the base."""
    entries, errors = parse_log(args.file)
    req_id = args.req_id
    if req_id is None and entries:
        latest = entries[-1][1].get("req_id")
        req_id = latest if isinstance(latest, str) and latest else None
    out = {"req_id": req_id, "agent": IMPLEMENTER, "reason": "no-records"}
    if not only_missing_log(errors):
        out["reason"] = "dirty-log"
    elif req_id is not None:
        records = [entry for entry in typed_log(entries) if entry.req_id == req_id]
        if records:
            tier = implementer_tier(records)
            out["agent"], out["reason"] = tier.agent, tier.reason
    print(json.dumps(out))
    return 0


def _show_rows(raw: str) -> list[tuple[int, dict[str, Any] | None, str]]:
    """Pair every raw line with its parsed object, None when the line does not parse."""
    lines = raw.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    rows: list[tuple[int, dict[str, Any] | None, str]] = []
    for no, line in enumerate(lines, 1):
        record: dict[str, Any] | None = None
        if line.strip():
            try:
                parsed = loads_strict(line)
            except ValueError:
                parsed = None
            record = parsed if isinstance(parsed, dict) else None
        rows.append((no, record, line))
    return rows


def _print_row(no: int, record: dict[str, Any] | None, line: str) -> None:
    """Print one record for human inspection; plain text is sanitized, JSON escapes itself."""
    if record is None:
        print(f"-- line {no}: UNPARSEABLE")
        print(f"   {sanitize(line)}")
        return
    header = " · ".join(
        sanitize(str(record[k]))
        for k in ("type", "req_id", "ts")
        if record.get(k) is not None
    )
    print(f"-- line {no}: {header}")
    print(_terminal_json(record, indent=2))


def cmd_show(args: argparse.Namespace) -> int:
    """Pretty-print recent records for human inspection."""
    try:
        with Path(args.file).open(encoding="utf-8", newline="") as handle:
            raw = handle.read()
    except FileNotFoundError:
        return fail(f"no handoff log at {args.file}")
    except UnicodeDecodeError as exc:
        return fail(f"log is not valid UTF-8: {exc}")
    except OSError as exc:
        return fail(f"cannot read {args.file}: {exc}")
    rows = _show_rows(raw)
    if args.type:
        rows = [r for r in rows if r[1] is not None and r[1].get("type") == args.type]
    if args.req_id:
        rows = [
            r for r in rows if r[1] is not None and r[1].get("req_id") == args.req_id
        ]
    if args.last > 0:
        rows = rows[-args.last :]
    for no, record, line in rows:
        _print_row(no, record, line)
    if not rows:
        print("no matching records")
    return 0


WINDOW_TIER_AGENTS = frozenset({IMPLEMENTER, ROUTINE_IMPLEMENTER})
MAX_WINDOW_TIER_ENTRIES = 10_000


def _recorded_window_tiers(path: str) -> dict[int, str]:
    """Read a recorded line-to-tier map: the agent type a transcript says ran each window."""
    # A record of what ran outranks the ladder's derivation: a page rendered
    # from an archived ledger states the tier that ran, never a prediction.
    try:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError) as exc:
        raise SchemaError(f"window tiers unreadable at {path}: {exc}") from exc
    if not isinstance(raw, dict) or len(raw) > MAX_WINDOW_TIER_ENTRIES:
        raise SchemaError(f"window tiers at {path} must be a small JSON object")
    tiers: dict[int, str] = {}
    for line, agent in raw.items():
        if (
            not (isinstance(line, str) and line.isdigit())
            or agent not in WINDOW_TIER_AGENTS
        ):
            raise SchemaError(
                f"window tiers at {path}: each key is a ledger line, each value "
                f"one of {sorted(WINDOW_TIER_AGENTS)}"
            )
        tiers[int(line)] = agent
    return tiers


def _window_tiers(log: Sequence[Entry]) -> dict[int, str]:
    """Map each implementer dispatch-start line to the tier the router derives for it."""
    by_req: dict[str, list[Entry]] = {}
    for entry in log:
        if isinstance(entry.req_id, str) and entry.req_id:
            by_req.setdefault(entry.req_id, []).append(entry)
    tiers: dict[int, str] = {}
    for records in by_req.values():
        tiers.update(window_tiers(records))
    return tiers


def cmd_view(args: argparse.Namespace) -> int:
    """Render the slice boards to the terminal or as Markdown."""
    # A non-UTF-8 stdout degrades to replacement characters; the glyphs are
    # cosmetic and the log content is what matters.
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(errors="replace")
        except (ValueError, OSError):
            pass
    entries, errors = parse_log(args.file)
    if (
        not entries
        and any("no handoff log" in e for e in errors)
        and args.req_id is None
    ):
        print(f"no handoff log at {args.file}")
        return 0
    log = typed_log(entries)
    try:
        layout = read_layout(args.layout)
        window_tiers = (
            _recorded_window_tiers(args.window_tiers)
            if args.window_tiers is not None
            else _window_tiers(log)
        )
    except SchemaError as exc:
        return fail(str(exc))
    roster = reviewer_roster(layout).roster
    # An explicit --color beats the NO_COLOR environment, per its spec.
    color = args.color or (
        not args.no_color and os.environ.get("NO_COLOR") is None and sys.stdout.isatty()
    )
    options = BoardOptions(
        req_id=args.req_id,
        roster=roster if roster is not None else list(ROSTER_FLOOR),
        color=color,
        verbose=args.verbose,
        auto_grade=auto_grade(layout),
        cost_lookup=build_cost_lookup(log),
        window_tiers=window_tiers,
    )
    render = render_view_md if args.markdown else render_view
    lines, code = render(log, errors, options)
    print("\n".join(lines))
    return code


# --- the command line --------------------------------------------------------


def _common_options() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "--file",
        default=None,
        help=f"handoff log path (default: {DEFAULT_LOG} in the project)",
    )
    common.add_argument(
        "--schemas",
        default=None,
        help=f"schema directory (default: {DEFAULT_SCHEMAS} in the project)",
    )
    common.add_argument(
        "--layout",
        default=None,
        help=f"project data file backing patternFrom (default: {DEFAULT_LAYOUT} in the project)",
    )
    return common


def _add_write_commands(
    sub: Subcommands,
    common: argparse.ArgumentParser,
) -> None:
    append = sub.add_parser(
        "append",
        parents=[common],
        help="stamp ts, validate a record from stdin, and append it in canonical form",
    )
    append.add_argument(
        "type", help="record type; selects schemas/scratch/<type>.schema.json"
    )
    append.set_defaults(func=cmd_append)
    validate = sub.add_parser(
        "validate",
        parents=[common],
        help="parse and schema-check every record in the log",
    )
    validate.set_defaults(func=cmd_validate)
    audit = sub.add_parser(
        "audit-autofix",
        parents=[common],
        help="re-validate design-doc-autofix and prd-autofix records and detect "
        "uncovered design-doc edits (the quality gate's autofix audit; log-global)",
    )
    audit.set_defaults(func=cmd_audit_autofix)


def _add_query_commands(
    sub: Subcommands,
    common: argparse.ArgumentParser,
) -> None:
    latest = sub.add_parser(
        "latest",
        parents=[common],
        help="print the latest record matching --type (and --req-id)",
    )
    latest.add_argument("--type", required=True)
    latest.add_argument("--req-id")
    latest.add_argument("--pretty", action="store_true")
    latest.add_argument(
        "--with-line", action="store_true", help="prefix output with '<line>\\t'"
    )
    latest.set_defaults(func=cmd_latest)
    next_retry = sub.add_parser(
        "next-retry",
        parents=[common],
        help="print the next build-failure retry value for --req-id",
    )
    next_retry.add_argument("--req-id", required=True)
    next_retry.set_defaults(func=cmd_next_retry)
    route = sub.add_parser(
        "route",
        parents=[common],
        help="execute the Handoff Conditions table; print the decision as JSON",
    )
    route.add_argument(
        "--req-id", help="route this slice (default: the latest record's req_id)"
    )
    route.add_argument(
        "--record",
        action="store_true",
        help="append the decision as a route-decision record (the pipeline loop's form)",
    )
    route.set_defaults(func=cmd_route)
    override = sub.add_parser(
        "route-override",
        parents=[common],
        help="record a dispatch ordered off the table",
    )
    override.add_argument(
        "--req-id", required=True, help="the slice the dispatch is for"
    )
    override.add_argument(
        "--next", required=True, nargs="+", help="the agent(s) to dispatch"
    )
    override.add_argument("--reason", required=True, help="who ordered it and why")
    override.set_defaults(func=cmd_route_override)
    tier = sub.add_parser(
        "tier",
        parents=[common],
        help="print the tier ladder's implementer tier for a slice as JSON",
    )
    tier.add_argument(
        "--req-id", help="derive this slice (default: the latest record's req_id)"
    )
    tier.set_defaults(func=cmd_tier)


def _add_reader_commands(
    sub: Subcommands,
    common: argparse.ArgumentParser,
) -> None:
    show = sub.add_parser(
        "show",
        parents=[common],
        help="pretty-print recent records for human inspection",
    )
    show.add_argument("--last", type=int, default=10)
    show.add_argument("--type")
    show.add_argument("--req-id")
    show.set_defaults(func=cmd_show)
    view = sub.add_parser(
        "view",
        parents=[common],
        help="render slice boards: header, review matrix, timeline",
    )
    view.add_argument(
        "--req-id",
        help="render just this slice (default: every slice, oldest to newest)",
    )
    view.add_argument(
        "--verbose", action="store_true", help="full finding descriptions and fixes"
    )
    view.add_argument(
        "--window-tiers",
        metavar="FILE",
        help="mark implement sessions from this recorded line-to-agent JSON map "
        "instead of the ladder's derivation (an archived run's record of what ran)",
    )
    color_group = view.add_mutually_exclusive_group()
    color_group.add_argument(
        "--color",
        action="store_true",
        help="force ANSI output even when stdout is not a TTY "
        "(e.g. an agent rendering the view into a conversation)",
    )
    color_group.add_argument(
        "--no-color",
        action="store_true",
        help="force plain output (automatic when stdout is not a TTY or NO_COLOR is set)",
    )
    color_group.add_argument(
        "--markdown",
        action="store_true",
        help="render the same board as Markdown (for transcripts that strip "
        "ANSI but render Markdown)",
    )
    view.set_defaults(func=cmd_view)


def build_parser() -> argparse.ArgumentParser:
    """Build the command line: the shared options and the nine subcommands."""
    common = _common_options()
    parser = argparse.ArgumentParser(
        prog="handoff.py",
        description="Deterministic access to the .scratch/handoff.jsonl handoff log.",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    _add_write_commands(sub, common)
    _add_query_commands(sub, common)
    _add_reader_commands(sub, common)
    return parser


# The commands that answer with no project above the working directory, each
# with the path options it must be given. Validate and next-retry read the
# record schemas, and validate the layout their patterns come from. A missing
# layout reads as an empty one, so view then shows the reviewer floor.
NO_PROJECT_OPTIONS: dict[str, tuple[str, ...]] = {
    "show": ("file",),
    "latest": ("file",),
    "tier": ("file",),
    "view": ("file",),
    "validate": ("file", "schemas", "layout"),
    "next-retry": ("file", "schemas"),
}
# The exit code of a refused default ledger.
LEDGER_REFUSED_EXIT = 2


def _settle_paths(args: argparse.Namespace, origin: Path) -> None:
    """Give every path option its default, or the path it named from the origin."""
    defaults = {
        "file": DEFAULT_LOG,
        "schemas": DEFAULT_SCHEMAS,
        "layout": DEFAULT_LAYOUT,
    }
    for option, default in defaults.items():
        given = getattr(args, option)
        setattr(args, option, default if given is None else from_origin(given, origin))
    if getattr(args, "window_tiers", None) is not None:
        args.window_tiers = from_origin(args.window_tiers, origin)


def _needs_no_project(args: argparse.Namespace) -> bool:
    options = NO_PROJECT_OPTIONS.get(args.command)
    return options is not None and all(
        getattr(args, option) is not None for option in options
    )


def _ledger_refusal(root: Path) -> str | None:
    """Return why the default ledger is refused: a name that leads out of the project, or a second name."""
    # The approval hook runs a command on the default ledger without a prompt.
    # The check covers a symlink at the file or at its folder, and a regular
    # file with a second hard link. A swap between this check and the open is
    # not covered.
    ledger = root / DEFAULT_LOG
    if outside := _ledger_outside_project(ledger, root):
        return (
            f"the handoff log leads outside the project, to {sanitize(str(outside))}, "
            "so it was not read or written. Remove the link at .scratch or "
            ".scratch/handoff.jsonl, then run the command again."
        )
    try:
        status = ledger.stat()
    except OSError:
        return None
    if stat.S_ISREG(status.st_mode) and status.st_nlink > 1:
        return (
            f"the handoff log {sanitize(str(ledger))} also has another name "
            "elsewhere, so it was not read or written. Replace it with a copy "
            "of itself, or remove the other name, then run the command again."
        )
    return None


def _ledger_outside_project(ledger: Path, root: Path) -> Path | None:
    """Return where the ledger resolves when it, or the folder holding it, leads out of the project."""
    try:
        places = (ledger.resolve(), ledger.parent.resolve())
    except (OSError, RuntimeError):
        # A link loop leads nowhere inside the project either.
        return ledger
    return next((place for place in places if not place.is_relative_to(root)), None)


def main(argv: list[str] | None = None) -> int:
    """Parse the command line and run the chosen subcommand in the project of the working directory."""
    args = build_parser().parse_args(argv)
    origin = Path.cwd()
    try:
        enter_project()
    except NoProjectError as exc:
        if not _needs_no_project(args):
            report(str(exc))
            return NO_PROJECT_EXIT
    if args.file is None and (refusal := _ledger_refusal(Path.cwd().resolve())):
        report(refusal)
        return LEDGER_REFUSED_EXIT
    _settle_paths(args, origin)
    func: Callable[[argparse.Namespace], int] = args.func
    return func(args)


if __name__ == "__main__":
    raise SystemExit(main())
