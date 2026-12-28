#!/usr/bin/env python3
"""Extract the structural feature row of a change and plan its review.

The composition root over the grading package: it enters the project of the
working directory, loads the layout, resolves the change set through the
changeset package, and runs one command.

  extract          append the change's grader-features record
  review-plan      append the review-plan naming the roster and read scope
  contracts-sync   check the slice's req_id is recorded in the PRD and the design doc
  coverage-map     list the slice's criteria and edge cases beside the tests its trace names
  coverage-check   check a build-pass read from stdin for a complete coverage trace
  conventions-map  list the added comments, constructions, and literals per changed file

A feature row is a pure function of pinned inputs, holds no verdict, and
records null, never a false zero, for a fact it cannot read. Stdlib only.
"""

import sys

# This check runs on an interpreter older than the code targets. Everything
# down to the exit stays within what such an interpreter parses and imports.
if sys.version_info < (3, 11):  # noqa: UP036  # pragma: no cover
    sys.stderr.write(
        "grading.py: needs Python 3.11 or later, found "
        f"{sys.version.split()[0]} at {sys.executable}. "
        "Install Python 3.11 or later and put it first on the PATH.\n"
    )
    raise SystemExit(2)

import argparse
import json
from collections.abc import Sequence
from pathlib import Path
from typing import NamedTuple

# Bytecode beside the engines is an entry the plugin's checksum list does not
# name, and a stale file can load in place of its source. The assignment sits
# in a block, which keeps the imports below it lint-clean.
if not sys.dont_write_bytecode:
    sys.dont_write_bytecode = True

# The packages resolve through this script's own directory, which python
# puts on sys.path only when the script runs as a script; a loader by path
# from another working directory needs the entry added.
if (_HERE := str(Path(__file__).resolve().parent)) not in sys.path:
    sys.path.insert(0, _HERE)

import gitcall
from changeset.config import ChangeSetError, load_exclude_globs
from changeset.emit import changesets_for, outside_project_note
from changeset.git_facts import WORKTREE, ChangeSet
from changeset.workspace import Member, WorkspaceError, load_members
from grading.config import (
    Layout,
    LayoutError,
    Raw,
    ReviewConfig,
    load_layout,
    load_runtime_roster,
)
from grading.contracts import check_contracts_sync, design_doc_absent
from grading.conventions import conventions_map, render as render_conventions
from grading.coverage import (
    Sources,
    contract_from,
    coverage_map,
    render,
    trace_gaps,
)
from grading.features import (
    basis_files,
    classify_kind,
    delta_numstat,
    diff_features,
    parse_numstat,
    tree_files,
)
from grading.handoff_facts import (
    HANDOFF,
    append_validated,
    contract_records,
    load_records,
    read_handoff,
)
from grading.planner import (
    GitReaders,
    Plan,
    PlanContext,
    PlanInputs,
    derive_plan,
    plan_context,
)
from project import NO_PROJECT_EXIT, NoProjectError, enter_project, from_origin

# The exit code that tells the ledger writer a trace has gaps, apart from a check that could not run.
TRACE_GAPS_EXIT = 3


class Install(NamedTuple):
    """What a gate command loads before it reads an argument or git: the layout, its review table, the exclude filter."""

    layout: Layout
    review: ReviewConfig
    exclude_globs: tuple[str, ...]
    members: tuple[Member, ...]

    def changesets(self, args: argparse.Namespace) -> tuple[ChangeSet, ...]:
        """Return the project's change set and one per present member, resolved from the arguments.

        A change outside the folder of a project below its repository's top
        is in no set; the command says on stderr how many paths were left out.
        """
        changesets = changesets_for(args, self.exclude_globs, self.members)
        left_out = outside_project_note(changesets[0])
        if left_out is not None:
            report(args.cmd, left_out)
        return changesets


def cmd_extract(args: argparse.Namespace) -> int:
    """Append the change's grader-features record and return the exit code."""
    req_id = args.feature
    install = load_install()
    changesets = install.changesets(args)
    changeset = changesets[0]
    if args.head == WORKTREE and any(c.head is None for c in changesets):
        report(
            "extract",
            "warning — could not snapshot the working tree; diff features are null",
        )
    if changeset.base and changeset.tip and changeset.merge_base is None:
        report(
            "extract",
            "warning — no merge-base for base/head; diffing against the raw base ref",
        )
    features: Raw = {
        "base_ref": changeset.base,
        "head_ref": changeset.head,
        "head_kind": changeset.head_kind,
    }
    try:
        features.update(
            diff_features(install.layout, install.review, changesets, churn=args.churn)
        )
    except RuntimeError as exc:
        report("extract", f"git command failed: {exc}")
        return 1
    features.update(read_handoff(req_id))
    record: Raw = {
        "type": "grader-features",
        "req_id": req_id,
        "author": "change-grader",
        "features": features,
    }
    if append_validated(record, "grader-features", "extract"):
        return 1
    print(f"extract: appended grader-features record for {req_id} to {HANDOFF}")
    print(_extract_summary(changeset, features))
    return 0


def _extract_summary(changeset: ChangeSet, features: Raw) -> str:
    if changeset.base is None:
        return "extract: base ref unresolved — diff features are null (-> scrutinize)"
    if changeset.head is None:
        return "extract: working-tree snapshot failed — diff features are null (-> scrutinize)"
    if features["files"] is None:
        # A workspace member is unresolved, or the listing counts lines the
        # diff does not show.
        return "extract: the change could not be read whole — diff features are null (-> scrutinize)"
    return (
        f"extract: {features['files_changed']} files, "
        f"{features['module_count']} modules, {features['hunks']} hunks, "
        f"build_passed={features['build_passed']}, "
        f"unknown_paths={len(features['unknown_paths'])}"
    )


def cmd_contracts_sync(args: argparse.Namespace) -> int:
    """Check the slice's req_id is recorded in the PRD and the design doc; return the exit code."""
    failures = check_contracts_sync(args.feature, Path.cwd())
    for failure in failures:
        report("contracts-sync", failure)
    if failures:
        return 1
    if design_doc_absent(Path.cwd()):
        print("contracts-sync: vacuous: design doc absent")
        return 0
    print(f"contracts-sync: {args.feature} recorded in the PRD and design doc")
    return 0


def cmd_coverage_map(args: argparse.Namespace) -> int:
    """Print the slice's coverage map and return the exit code."""
    prd_entry, build_pass = contract_records(args.feature)
    line, record = build_pass or (None, {})
    contract = contract_from(prd_entry, record.get("coverage"), line)
    print(render(coverage_map(args.feature, project_sources(), contract)))
    return 0


def cmd_coverage_check(args: argparse.Namespace) -> int:
    """Report every gap in the coverage trace of the build-pass on stdin; return TRACE_GAPS_EXIT when one exists."""
    try:
        candidate = json.loads(sys.stdin.read())
    except ValueError:
        candidate = None
    if not isinstance(candidate, dict):
        report("coverage-check", "stdin is not a JSON object")
        return 1
    ledger = None if args.ledger is None else Path(args.ledger)
    prd_entry = contract_records(args.feature, ledger).prd_entry
    contract = contract_from(prd_entry, candidate.get("coverage"))
    gaps = trace_gaps(coverage_map(args.feature, project_sources(), contract))
    for gap in gaps:
        report("coverage-check", gap)
    return TRACE_GAPS_EXIT if gaps else 0


def project_sources() -> Sources:
    """Return where the installed project's tests live: its root, its test globs, its declared members."""
    layout = load_layout(scripts_dir())
    members = tuple(member.path for member in load_members(scripts_dir()))
    return Sources(Path.cwd(), layout.test_globs, members, unignored_files)


def unignored_files(directory: Path) -> list[str] | None:
    """Return the tracked and the untracked, unignored files below the directory; None outside a repository."""
    try:
        return gitcall.unignored_files(directory)
    except (OSError, RuntimeError):
        return None


def cmd_conventions_map(args: argparse.Namespace) -> int:
    """Print the change's conventions map and return the exit code."""
    layout = load_layout(scripts_dir())
    exclude_globs = load_exclude_globs(scripts_dir())
    changesets = changesets_for(args, exclude_globs, load_members(scripts_dir()))
    unresolved = [c for c in changesets if not c.resolved]
    if unresolved:
        where = unresolved[0].member_path
        location = "" if where is None else f" in {where!r}"
        report("conventions-map", f"base or head unresolved{location} — nothing to map")
        return 1
    try:
        conventions = layout.conventions_config()
        diff = "".join(_unified_diff(c) for c in changesets)
    except (RuntimeError, ValueError) as exc:
        report("conventions-map", str(exc))
        return 1
    rows = conventions_map(diff, lambda path: classify_kind(path, layout), conventions)
    print(render_conventions(rows, str(changesets[0].base)[:7]))
    return 0


def _unified_diff(changeset: ChangeSet) -> str:
    """Return one set's zero-context diff with its paths spelled from the project."""
    return gitcall.patch(changeset.span, prefix=changeset.prefix, zero_context=True)


def cmd_review_plan(args: argparse.Namespace) -> int:
    """Append the review-plan record for the next review pass and return the exit code."""
    req_id = args.feature
    install = load_install()
    layout, review = install.layout, install.review
    changesets = install.changesets(args)
    try:
        features = diff_features(layout, review, changesets, churn=False)
    except RuntimeError as exc:
        report("review-plan", f"git command failed: {exc}")
        return 1
    context: PlanContext = plan_context(load_records(req_id))
    inputs = PlanInputs(
        features,
        read_handoff(req_id),
        context,
        layout,
        review,
        changesets[0].head,
        changesets[0].base,
        members_basis(install.members, changesets, context.prev_members),
        forced=tuple(dict.fromkeys(r for c in changesets for r in c.forced)),
        ledger_present=HANDOFF.exists(),
        runtime_paths=load_runtime_roster(scripts_dir()),
    )
    plan = derive_plan(inputs, _git_readers(install, changesets, context.prev_members))
    record: Raw = {
        "type": "review-plan",
        "req_id": req_id,
        "author": "review-plan-engine",
        "risk": plan.risk,
        "scope": plan.scope,
        "basis": plan_basis(inputs, plan),
        "rationale": plan.rationale,
    }
    if plan.roster is not None:
        record["roster"] = list(plan.roster)
    if append_validated(record, "review-plan", "review-plan"):
        return 1
    shown = "—" if plan.roster is None else ",".join(plan.roster) or "(empty)"
    print(
        f"review-plan: appended {plan.risk} plan for {req_id} "
        f"(pass={context.pass_}, scope={plan.scope}, roster={shown})"
    )
    return 0


def members_basis(
    members: Sequence[Member],
    changesets: Sequence[ChangeSet],
    prev_members: Raw | None,
) -> Raw | None:
    """Return the plan's member map: each declared member's path, presence, snapshot, and the governing plan's snapshot; None without members."""
    if not members:
        return None
    by_path = {c.member_path: c for c in changesets if c.member_path is not None}
    previous = prev_members or {}
    basis: Raw = {}
    for member in members:
        current = by_path.get(member.path)
        earlier = previous.get(member.key)
        basis[member.key] = {
            "path": member.path,
            "present": current is not None,
            "tree_sha": None if current is None else current.head,
            "prev_tree_sha": earlier.get("tree_sha")
            if isinstance(earlier, dict)
            else None,
        }
    return basis


def _git_readers(
    install: Install, changesets: Sequence[ChangeSet], prev_members: Raw | None
) -> GitReaders:
    """Bind the planner's two git-backed reads over every present repository; every agent-authored tree resolves through the gateway first, and one unreadable repository fails the read closed."""
    layout, review, exclude_globs = (
        install.layout,
        install.review,
        install.exclude_globs,
    )
    member_sets = [c for c in changesets if c.member_path is not None]
    by_path = {m.path: m for m in install.members}
    previous = prev_members or {}

    def prev_tree_of(changeset: ChangeSet) -> object:
        earlier = previous.get(by_path[str(changeset.member_path)].key)
        return earlier.get("tree_sha") if isinstance(earlier, dict) else None

    def delta(prev_tree: object, cur_tree: object) -> Raw | None:
        listings = [delta_numstat(prev_tree, cur_tree, exclude_globs)]
        listings.extend(
            delta_numstat(prev_tree_of(c), c.head, exclude_globs, c.member_path)
            for c in member_sets
        )
        if any(listing is None for listing in listings):
            return None
        return parse_numstat(
            "".join(str(listing) for listing in listings), layout, review
        )

    def reviewed(base_tree: object, tree: object) -> list[str] | None:
        listings = [tree_files(base_tree, tree, exclude_globs)]
        listings.extend(
            tree_files(c.base, prev_tree_of(c), exclude_globs, c.member_path)
            for c in member_sets
        )
        if any(listing is None for listing in listings):
            return None
        return [path for listing in listings for path in (listing or [])]

    return GitReaders(delta, reviewed)


def plan_basis(inputs: PlanInputs, plan: Plan) -> Raw:
    """Return the facts a review-plan records: the tree, the pass, the classification, the size, the history, the ladder's outputs."""
    features, history, context = inputs.features, inputs.history, inputs.context
    return {
        "tree_sha": inputs.tree_sha,
        "pass": context.pass_,
        "prev_tree_sha": context.prev_tree_sha,
        "files": basis_files(features, inputs.layout, inputs.review),
        **({} if inputs.members is None else {"members": inputs.members}),
        "size": {
            "prod_lines": features.get("prod_lines"),
            "test_lines": features.get("test_lines"),
            "hunks": features.get("hunks"),
            "module_count": features.get("module_count"),
        },
        "history": {
            "build_retries": history.get("build_retries"),
            "design_revisions": history.get("design_revisions"),
            "consultations": history.get("consultations"),
        },
        "open_findings": (
            None
            if plan.open_findings is None
            else [finding.as_dict() for finding in plan.open_findings]
        ),
        "triggers": list(plan.triggers),
        "security_surface": security_surface_basis(inputs, plan),
    }


def security_surface_basis(inputs: PlanInputs, plan: Plan) -> Raw:
    """Return the probe's result for a plan, with the pattern list in effect on a gray plan."""
    probe = inputs.review.security_surface
    # The planner alone reads the list, so a decided plan stays without it.
    patterns = {"patterns": list(probe)} if probe and plan.risk == "gray" else {}
    return {
        "declared": bool(probe),
        "paths": inputs.features.get("security_surface_paths"),
        **patterns,
    }


def load_install() -> Install:
    """Load the install first, so a broken one fails loud before any argument or git fault."""
    layout = load_layout(scripts_dir())
    return Install(
        layout,
        layout.review_config(),
        load_exclude_globs(scripts_dir()),
        load_members(scripts_dir()),
    )


def scripts_dir() -> Path:
    """Return the project's scripts directory, which holds its layout; main has entered the project."""
    return Path.cwd() / "scripts"


def report(command: str, message: str) -> None:
    """Write one command message to stderr."""
    print(f"{command}: {message}", file=sys.stderr)


def main(argv: list[str] | None = None) -> int:
    """Parse the arguments and run one grading command."""
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    base_help = (
        "base ref to diff against (default: the slice's recorded start for the live worktree; "
        "required when --head names a committed range)"
    )
    head_help = "head to diff: the default WORKTREE snapshot, or a commit ref"

    extract = sub.add_parser(
        "extract", help="compute the row and append a grader-features record"
    )
    extract.add_argument("--feature", required=True, help="req_id, e.g. REQ-CBA-108")
    extract.add_argument("--base", default=None, help=base_help)
    extract.add_argument("--head", default=WORKTREE, help=head_help)
    extract.add_argument(
        "--churn",
        action="store_true",
        help="include churn (commit/author count); slower, needs full history",
    )
    extract.set_defaults(func=cmd_extract)

    contracts = sub.add_parser(
        "contracts-sync",
        help="gate check: the slice's req_id appears in docs/prd.md and "
        "docs/system-design.md (vacuous without the design brief)",
    )
    contracts.add_argument("--feature", required=True, help="req_id, e.g. REQ-CBA-108")
    contracts.set_defaults(func=cmd_contracts_sync)

    coverage = sub.add_parser(
        "coverage-map",
        help="walk aid: the slice's Done-when bullets, its acceptance criteria and "
        "the capability group's edge cases, each beside the tests the latest "
        "build-pass trace names for it; anything uncovered is marked owed",
    )
    coverage.add_argument("--feature", required=True, help="req_id, e.g. REQ-CBA-108")
    coverage.set_defaults(func=cmd_coverage_map)

    check = sub.add_parser(
        "coverage-check",
        help="the build-pass append gate's check: read a build-pass record on stdin "
        "and name every criterion or edge case its coverage trace leaves open",
    )
    check.add_argument("--feature", required=True, help="req_id, e.g. REQ-CBA-108")
    check.add_argument(
        "--ledger",
        default=None,
        help="the ledger the build-pass is appended to (default: .scratch/handoff.jsonl)",
    )
    check.set_defaults(func=cmd_coverage_check)

    conventions = sub.add_parser(
        "conventions-map",
        help="walk aid: every added comment block per changed code file, and every "
        "raw construction and literal-bearing line per changed test file, for the "
        "Test-Conventions Walk and the reviewer checklists; a gate check whose exit "
        "code reports only resolution",
    )
    conventions.add_argument(
        "--feature",
        default=None,
        help="req_id of the slice, e.g. REQ-CBA-108; names the one under review "
        "when the ledger holds more than one open requirement",
    )
    conventions.add_argument("--base", default=None, help=base_help)
    conventions.add_argument("--head", default=WORKTREE, help=head_help)
    conventions.set_defaults(func=cmd_conventions_map)

    plan = sub.add_parser(
        "review-plan",
        help="estimate review risk and append a review-plan record naming the "
        "roster and read scope for the next review pass",
    )
    plan.add_argument("--feature", required=True, help="req_id, e.g. REQ-CBA-108")
    plan.add_argument("--base", default=None, help=base_help)
    plan.add_argument("--head", default=WORKTREE, help=head_help)
    plan.set_defaults(func=cmd_review_plan)

    args = parser.parse_args(argv)
    origin = Path.cwd()
    try:
        enter_project()
    except NoProjectError as exc:
        report(args.cmd, str(exc))
        return NO_PROJECT_EXIT
    if getattr(args, "ledger", None) is not None:
        args.ledger = from_origin(args.ledger, origin)
    try:
        exit_code: int = args.func(args)
    except (LayoutError, ChangeSetError, WorkspaceError) as exc:
        # A broken layout.toml or an argument naming no range is reported the
        # way every command reports a git failure: one stderr line, exit 1.
        report(args.cmd, str(exc))
        return 1
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
