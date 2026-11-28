"""Resolve the change set the arguments name and emit it.

The verb layer: the base-ref rule the grading commands share, the tree
override a fix-delta review reads, and the emit verb changeset.py launches.
"""

import argparse
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path

from .baseline import SliceStart, baseline_for, slice_start
from .config import ChangeSetError
from .git_facts import (
    LAYOUT_FILES,
    WORKTREE,
    ChangeSet,
    changed_names,
    head_kind,
    local_overrides,
    prefix_listing,
    resolve_changeset,
    resolve_ref,
    resolve_tree,
    run_diff,
    snapshot_worktree,
)
from .workspace import Member, unreached_globs

# A tree override names the project's tree bare, or one member's as key=sha.
_MEMBER_TREE_SEPARATOR = "="


LAYOUT_CHANGED = "layout-changed"
LOCAL_OVERRIDE = "local-git-override"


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


def changeset_for(
    args: argparse.Namespace,
    exclude_globs: Sequence[str],
    member: Member | None = None,
) -> ChangeSet:
    """Return one repository's change set; a tree override diffs a raw tree against the head."""
    declared = () if member is None else (member,)
    tree = base_trees(args, declared).get(None if member is None else member.key)
    return _Request(args, exclude_globs, _start_of(args)).resolve(member, tree)


def _start_of(args: argparse.Namespace) -> SliceStart | None:
    """Return the recorded start of the slice the arguments name, or of the ledger's latest slice."""
    feature = getattr(args, "feature", None)
    return slice_start(feature if isinstance(feature, str) else None)


@dataclass(frozen=True, slots=True)
class _Request:
    """What every repository's set of one call resolves from: the arguments, the filter, the slice's start."""

    args: argparse.Namespace
    exclude_globs: Sequence[str]
    start: SliceStart | None

    def resolve(self, member: Member | None, base_tree: str | None) -> ChangeSet:
        """Return one repository's change set, from the tree override when one names it."""
        args = self.args
        member_path = None if member is None else member.path
        root = None if member_path is None else Path(member_path)
        if base_tree is None:
            base = default_base(args)
            forced: tuple[str, ...] = ()
            if base is None:
                baseline = baseline_for(_recorded(self.start, member), root)
                base = baseline.ref
                forced = () if baseline.reason is None else (baseline.reason,)
            resolved = resolve_changeset(
                base, args.head, self.exclude_globs, member_path
            )
            return replace(resolved, forced=forced)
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
        return ChangeSet(
            base=tree,
            head=head,
            tip=None,
            head_kind=head_kind(args.head),
            merge_base=None,
            exclude_globs=tuple(self.exclude_globs),
            member_path=member_path,
        )


def _recorded(start: SliceStart | None, member: Member | None) -> object:
    """Return the commit the slice recorded for one repository, or None when it recorded none."""
    if start is None:
        return None
    return start.commit if member is None else start.members.get(member.key)


def changesets_for(
    args: argparse.Namespace,
    exclude_globs: Sequence[str],
    members: Sequence[Member] = (),
) -> tuple[ChangeSet, ...]:
    """Return the project's change set followed by one per present member; an absent member has none.

    An exclude glob under a parent step that reaches no declared member, and a
    tree override naming no declared member, are refused: each would silently
    widen what a review reads. A change set whose layout files changed drops
    the exclude filter: the filter is part of what is under review.
    """
    dead = unreached_globs(exclude_globs, members)
    if dead:
        raise ChangeSetError(
            f"layout.toml: exclude_globs {list(dead)!r} reach no declared workspace member"
        )
    trees = base_trees(args, members)
    start = _start_of(args)
    project = Path.cwd()
    present = [m for m in members if m.is_present(project)]
    request = _Request(args, exclude_globs, start)
    sets = (
        request.resolve(None, trees.get(None)),
        *(request.resolve(m, trees.get(m.key)) for m in present),
    )
    forced = _project_guards(args, sets[0], start)
    if LAYOUT_CHANGED in forced:
        sets = tuple(replace(s, exclude_globs=()) for s in sets)
    overridden = any(local_overrides(s.root) for s in sets)
    if overridden:
        forced = (*forced, LOCAL_OVERRIDE)
    return (replace(sets[0], forced=(*sets[0].forced, *forced)), *sets[1:])


def _project_guards(
    args: argparse.Namespace, project: ChangeSet, start: SliceStart | None
) -> tuple[str, ...]:
    """Name the layout change the project's set carries, read with no exclude filter.

    A fix-delta set is checked over the whole slice as well: a layout edit of
    an earlier round still governs the filter of this one.
    """
    if project.head is None:
        return ()
    bases = [project.base]
    if project.tip is None and args.head == WORKTREE:
        bases.append(resolve_ref(baseline_for(_recorded(start, None)).ref))
    for base in bases:
        if base is None:
            continue
        try:
            names = changed_names(base, project.head)
        except RuntimeError:
            return (LAYOUT_CHANGED,)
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
) -> int:
    """Print the change set's unified diff, or its changed paths, and return the exit code."""
    try:
        changesets = changesets_for(args, exclude_globs, members)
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
    sys.stdout.write(out)
    return 0


def _emit(changeset: ChangeSet, *, name_only: bool) -> str:
    """Return one repository's diff or listing, its paths spelled from the project."""
    listing = ["--name-only"] if name_only else changeset.diff_options
    out = run_diff(
        *listing,
        "--find-renames",
        str(changeset.base),
        str(changeset.head),
        *changeset.pathspecs,
        root=changeset.root,
    )
    return prefix_listing(out, changeset.prefix) if name_only else out


def report(message: str) -> None:
    """Write one changeset message to stderr."""
    print(f"changeset: {message}", file=sys.stderr)
