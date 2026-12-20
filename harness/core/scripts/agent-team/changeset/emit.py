"""Resolve the change set the arguments name and emit it.

The verb layer: the base-ref rule the grading commands share, the tree
override a fix-delta review reads, and the emit verb changeset.py launches.
"""

import argparse
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path

import gitcall

from .baseline import (
    GIT_FAILED,
    LEDGER,
    NO_START,
    START_NOT_ANCESTOR,
    START_UNREACHABLE,
    Baseline,
    Ledger,
    RecordedStart,
    baseline_for,
    read_ledger,
)
from .config import ChangeSetError
from .git_facts import (
    LAYOUT_FILES,
    WORKTREE,
    ChangeSet,
    head_kind,
    local_overrides,
    prefix_listing,
    resolve_changeset,
    resolve_ref,
    resolve_tree,
    snapshot_worktree,
)
from .workspace import Member, unreached_globs

# The ledger's place under the project root, for the entry script.
LEDGER_PATH = LEDGER

# A tree override names the project's tree bare, or one member's as key=sha.
_MEMBER_TREE_SEPARATOR = "="


_TAB = 9
_DELETE = 127
_CONTROL = {code: None for code in range(32) if code != _TAB} | {_DELETE: None}

LAYOUT_CHANGED = "layout-changed"
LOCAL_OVERRIDE = "local-git-override"
OUTSIDE_PROJECT = "outside-project"
# The reasons a working-tree set compares against the fallback base.
FALLBACK_REASONS = frozenset(
    {NO_START, START_UNREACHABLE, START_NOT_ANCESTOR, GIT_FAILED}
)


def default_base(args: argparse.Namespace) -> str | None:
    """Return the base the arguments name, or None for a working-tree head that takes the slice's baseline.

    A committed head with no base would diff a commit against itself and
    emit an empty range, so it is refused.
    """
    if args.base is not None:
        return str(args.base)
    if args.head == WORKTREE:
        return None
    raise ChangeSetError(
        "a committed --head needs an explicit --base (the start of the range to grade)"
    )


def _feature_of(args: argparse.Namespace) -> str | None:
    """Return the requirement the arguments name, or None when they name none."""
    feature = getattr(args, "feature", None)
    return feature if isinstance(feature, str) and feature else None


def _start_of(args: argparse.Namespace, ledger: Ledger) -> RecordedStart | None:
    """Return the recorded start of the requirement the arguments name, or of the ledger's default one."""
    return ledger.start_of(_feature_of(args) or ledger.default_requirement())


def _reads_the_slice_start(args: argparse.Namespace) -> bool:
    """Return whether the arguments leave the base, or the layout guard's base, to the recorded start."""
    return args.head == WORKTREE and args.base is None


def unnamed_slice(args: argparse.Namespace, ledger: Ledger) -> str | None:
    """Name why the arguments do not identify one requirement of the ledger, or None when they do.

    A requirement the ledger does not hold has no start to read. Without a
    name, more than one open requirement leaves the start to chance: each
    began at a commit of its own.
    """
    feature = _feature_of(args)
    if feature is not None:
        if ledger.holds(feature):
            return None
        return f"--feature {feature!r} names no requirement of the ledger"
    still_open = ledger.open_requirements()
    if len(still_open) > 1 and _reads_the_slice_start(args):
        return (
            f"the ledger holds {len(still_open)} open requirements "
            f"({', '.join(still_open)}); name the one under review with --feature <req_id>"
        )
    return None


@dataclass(frozen=True, slots=True)
class _Request:
    """What every repository's set of one call resolves from: the arguments, the filter, the slice's start."""

    args: argparse.Namespace
    exclude_globs: Sequence[str]
    start: RecordedStart | None

    def baseline(self, member: Member | None) -> Baseline:
        """Return the baseline one repository's working tree compares against."""
        recorded: object = None
        if self.start is not None:
            recorded = (
                self.start.commit
                if member is None
                else self.start.members.get(member.key)
            )
        root = None if member is None else Path(member.path)
        return baseline_for(recorded, root)

    def resolve(
        self, member: Member | None, base_tree: str | None
    ) -> tuple[ChangeSet, Baseline | None]:
        """Return one repository's change set, from the tree override when one names it, with the baseline it read."""
        args = self.args
        member_path = None if member is None else member.path
        root = None if member_path is None else Path(member_path)
        if base_tree is None:
            base = default_base(args)
            baseline: Baseline | None = None
            if base is None:
                baseline = self.baseline(member)
                base = baseline.ref
            resolved = resolve_changeset(
                base, args.head, self.exclude_globs, member_path
            )
            reason = None if baseline is None else baseline.reason
            forced = () if reason is None else (reason,)
            return replace(resolved, forced=forced), baseline
        tree = resolve_tree(base_tree, root)
        if tree is None:
            raise ChangeSetError(
                f"--base-tree {base_tree!r} is not a valid tree object"
            )
        head = (
            snapshot_worktree(root)
            if args.head == WORKTREE
            else resolve_ref(args.head, root)
        )
        override = ChangeSet(
            base=tree,
            head=head,
            tip=None,
            head_kind=head_kind(args.head),
            merge_base=None,
            exclude_globs=tuple(self.exclude_globs),
            member_path=member_path,
        )
        return override, None


def changesets_for(
    args: argparse.Namespace,
    exclude_globs: Sequence[str],
    members: Sequence[Member] = (),
    ledger: Ledger | None = None,
) -> tuple[ChangeSet, ...]:
    """Return the project's change set followed by one per present member; an absent member has none.

    The slice's start is read from the given ledger, or from the ledger of
    the working directory when none is given.

    A project below its repository's top holds its own folder alone. A change
    outside the folder is counted and forces the full roster, with the
    exclude filter kept.

    An exclude glob under a parent step that reaches no declared member, and a
    tree override naming no declared member, are refused: each would silently
    widen what a review reads. A change set whose layout files changed, or
    could not be compared, drops the exclude filter: the filter is part of
    what is under review.
    """
    dead = unreached_globs(exclude_globs, members)
    if dead:
        raise ChangeSetError(
            f"layout.toml: exclude_globs {list(dead)!r} reach no declared workspace member"
        )
    trees = base_trees(args, members)
    project = Path.cwd()
    present = [m for m in members if m.is_present(project)]
    start = _start_of(args, read_ledger() if ledger is None else ledger)
    request = _Request(args, exclude_globs, start)
    own, baseline = request.resolve(None, trees.get(None))
    sets = (own, *(request.resolve(m, trees.get(m.key))[0] for m in present))
    forced = _project_guards(request, own, baseline)
    if forced:
        sets = tuple(replace(s, exclude_globs=()) for s in sets)
    overridden = any(local_overrides(s.root) for s in sets)
    if overridden:
        forced = (*forced, LOCAL_OVERRIDE)
    outside = _paths_outside_project(own)
    if outside is None:
        forced = (*forced, GIT_FAILED)
    elif outside:
        forced = (*forced, OUTSIDE_PROJECT)
    reasons = tuple(dict.fromkeys((*sets[0].forced, *forced)))
    return (replace(sets[0], forced=reasons, outside_paths=outside or 0), *sets[1:])


def _paths_outside_project(project: ChangeSet) -> int | None:
    """Count the changed paths outside the project folder, which the project's set leaves out; None when git fails.

    A project at its repository's top has none and costs one read. One below
    the top is compared once more from the top: its set holds the project
    folder alone, and a change beside it would otherwise reach no review.
    """
    if not project.resolved:
        return 0
    folder = gitcall.path_prefix()
    if folder is None:
        return None
    if not folder:
        return 0
    try:
        names = gitcall.changed_paths(
            str(project.base), str(project.head), gitcall.top_level()
        )
    except RuntimeError:
        return None
    return sum(1 for name in names if not name.startswith(folder))


def outside_project_note(changeset: ChangeSet) -> str | None:
    """Return the line that says how many changed paths the set leaves out; None when it leaves out none."""
    count = changeset.outside_paths
    if not count:
        return None
    folder = (gitcall.path_prefix() or "").translate(_CONTROL)
    paths, verb = ("path", "is") if count == 1 else ("paths", "are")
    return (
        f"{count} changed {paths} outside the project folder {folder} {verb} "
        f"not in this change set ({OUTSIDE_PROJECT})"
    )


def _project_guards(
    request: _Request, project: ChangeSet, baseline: Baseline | None
) -> tuple[str, ...]:
    """Name the layout change the project's set carries, read with no exclude filter; a failed read is named as git's.

    A fix-delta set is checked over the whole slice as well: a layout edit of
    an earlier round still governs the filter of this one.
    """
    if project.head is None:
        return ()
    bases = [project.base]
    if project.tip is None and request.args.head == WORKTREE:
        whole_slice = baseline or request.baseline(None)
        bases.append(resolve_ref(whole_slice.ref))
    for base in bases:
        if base is None:
            continue
        try:
            names = gitcall.changed_paths(base, project.head)
        except RuntimeError:
            return (GIT_FAILED,)
        if any(name in LAYOUT_FILES for name in names):
            return (LAYOUT_CHANGED,)
    return ()


def base_trees(
    args: argparse.Namespace, members: Sequence[Member]
) -> Mapping[str | None, str]:
    """Return the tree overrides by member key, the project's under None; a malformed or unknown one is refused."""
    given = getattr(args, "base_tree", None)
    values = [given] if isinstance(given, str) else list(given or ())
    declared = {m.key for m in members}
    trees: dict[str | None, str] = {}
    for value in values:
        key, separator, tree = value.rpartition(_MEMBER_TREE_SEPARATOR)
        owner = key if separator else None
        if separator and key not in declared:
            raise ChangeSetError(
                f"--base-tree {value!r} names no declared workspace member"
            )
        if not tree or owner in trees:
            raise ChangeSetError(f"--base-tree {value!r} is malformed or repeated")
        trees[owner] = tree
    return trees


def cmd_changeset(
    args: argparse.Namespace,
    exclude_globs: Sequence[str],
    members: Sequence[Member] = (),
    ledger: Path = LEDGER,
) -> int:
    """Print the change set's unified diff, or its changed paths, and return the exit code."""
    recorded = read_ledger(ledger)
    refusal = unnamed_slice(args, recorded)
    if refusal is not None:
        report(refusal)
        return 1
    try:
        changesets = changesets_for(args, exclude_globs, members, recorded)
    except ChangeSetError as exc:
        report(str(exc))
        return 1
    unresolved = [c for c in changesets if not c.resolved]
    if unresolved:
        where = unresolved[0].member_path
        location = "" if where is None else f" in {where!r}"
        report(
            f"base ref or working-tree snapshot unresolved{location}; no diff emitted"
        )
        return 1
    try:
        out = "".join(
            _emit(changeset, name_only=args.name_only) for changeset in changesets
        )
    except RuntimeError as exc:
        report(f"git command failed: {exc}")
        return 1
    for changeset in changesets:
        _report_fallback(changeset)
    left_out = outside_project_note(changesets[0])
    if left_out is not None:
        report(left_out)
    sys.stdout.write(out)
    return 0


def _report_fallback(changeset: ChangeSet) -> None:
    """Say on stderr that a set does not start at the recorded commit, and why."""
    reasons = [reason for reason in changeset.forced if reason in FALLBACK_REASONS]
    if not reasons:
        return
    where = "" if changeset.member_path is None else f" in {changeset.member_path!r}"
    report(
        f"recorded slice start not used{where} ({', '.join(reasons)}); "
        f"comparing against {changeset.base}"
    )


def _emit(changeset: ChangeSet, *, name_only: bool) -> str:
    """Return one repository's diff or listing, its paths spelled from the project."""
    if name_only:
        listing = gitcall.changed_path_listing(changeset.span, pair_renames=True)
        return prefix_listing(listing, changeset.prefix)
    return gitcall.patch(changeset.span, prefix=changeset.prefix, zero_context=False)


def report(message: str) -> None:
    """Write one changeset message to stderr, control characters dropped.

    A message quotes the ledger, the arguments and git: none of them may
    drive the terminal that reads it.
    """
    print(f"changeset: {message.translate(_CONTROL)}", file=sys.stderr)
