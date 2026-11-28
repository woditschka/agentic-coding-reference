"""Resolve the commit a slice's review compares against: the recorded start, or the fail-closed fallback.

The slice's first routing decision carries the commit the slice started from,
written by the engine. A slice without one, or whose start no longer leads to
HEAD, compares against the merge base with the default branch and names why.
"""

import json
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .git_facts import git_succeeds, resolve_commit, resolve_ref, run_git

LEDGER = Path(".scratch") / "handoff.jsonl"
ROUTE_DECISION = "route-decision"
ROUTE_ENGINE = "route-engine"
# The refs that may name the default branch, the remote's own statement first.
DEFAULT_BRANCH_REFS = (
    "refs/remotes/origin/HEAD",
    "refs/remotes/origin/main",
    "refs/remotes/origin/master",
    "refs/heads/main",
    "refs/heads/master",
)
NO_START = "no-slice-start"
START_UNREACHABLE = "slice-start-unreachable"
START_NOT_ANCESTOR = "slice-start-not-ancestor"


@dataclass(frozen=True, slots=True)
class SliceStart:
    """The commits one slice started from: the project's, and each workspace member's by key."""

    commit: object
    members: Mapping[str, object] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class Baseline:
    """The ref a working-tree change set diffs against, and why the recorded start was not used."""

    ref: str
    reason: str | None = None


def slice_start(req_id: str | None, ledger: Path = LEDGER) -> SliceStart | None:
    """Return the start the slice's first routing decision records; None without a slice, a decision, or a start.

    Only the first decision counts: a later one cannot move the baseline.
    Without a req_id the slice is the one the ledger's latest record names.
    """
    records = _records(ledger)
    if req_id is None:
        latest = records[-1].get("req_id") if records else None
        req_id = latest if isinstance(latest, str) else None
    if req_id is None:
        return None
    for raw in records:
        if raw.get("req_id") != req_id or raw.get("type") != ROUTE_DECISION:
            continue
        start = raw.get("start")
        if raw.get("author") != ROUTE_ENGINE or not isinstance(start, dict):
            return None
        members = start.get("members")
        return SliceStart(
            start.get("commit"), members if isinstance(members, dict) else {}
        )
    return None


def _records(ledger: Path) -> list[dict[str, Any]]:
    """Return the ledger's object lines in order; a missing or unreadable ledger holds none."""
    try:
        text = ledger.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    records: list[dict[str, Any]] = []
    for line in text.split("\n"):
        try:
            raw = json.loads(line)
        except (ValueError, RecursionError):
            continue
        if isinstance(raw, dict):
            records.append(raw)
    return records


def baseline_for(recorded: object, root: Path | None = None) -> Baseline:
    """Return the recorded start when it still leads to HEAD, or the fallback with the reason."""
    if recorded is None:
        return Baseline(fallback_base(root), NO_START)
    commit = resolve_commit(recorded, root)
    if commit is None:
        return Baseline(fallback_base(root), START_UNREACHABLE)
    if not git_succeeds("merge-base", "--is-ancestor", commit, "HEAD", root=root):
        return Baseline(fallback_base(root), START_NOT_ANCESTOR)
    return Baseline(commit)


def fallback_base(root: Path | None = None) -> str:
    """Return the merge base of HEAD with the default branch, or HEAD when no default branch shares history."""
    for ref in DEFAULT_BRANCH_REFS:
        if resolve_ref(ref, root) is None:
            continue
        merged = run_git("merge-base", ref, "HEAD", check=False, root=root).strip()
        if merged:
            return merged
    return "HEAD"
