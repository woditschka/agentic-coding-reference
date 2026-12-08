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

from .git_facts import git_exit, resolve_commit, resolve_ref, run_git

LEDGER = Path(".scratch") / "handoff.jsonl"
ROUTE_DECISION = "route-decision"
ROUTE_ENGINE = "route-engine"
# The engine's decision that ends a requirement; records after it reopen it.
CLOSING_RULE = "feature-complete"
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
# Git could not answer; nothing is proven either way.
GIT_FAILED = "git-failed"
_NOT_AN_ANCESTOR = 1


@dataclass(frozen=True, slots=True)
class RecordedStart:
    """The commits one slice started from: the project's, and each workspace member's by key."""

    commit: object
    members: Mapping[str, object] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class Baseline:
    """The ref a working-tree change set diffs against, and why the recorded start was not used."""

    ref: str
    reason: str | None = None


@dataclass(frozen=True, slots=True)
class Ledger:
    """The ledger's records in order, as the baseline reads them."""

    records: tuple[dict[str, Any], ...] = ()

    def holds(self, req_id: str) -> bool:
        """Return whether any record belongs to the requirement."""
        return any(raw.get("req_id") == req_id for raw in self.records)

    def open_requirements(self) -> tuple[str, ...]:
        """Return the requirements holding a record after their last closing decision, in first-seen order."""
        is_open: dict[str, bool] = {}
        for raw in self.records:
            req_id = raw.get("req_id")
            if isinstance(req_id, str) and req_id:
                is_open[req_id] = not _closes(raw)
        return tuple(req_id for req_id, still in is_open.items() if still)

    def default_requirement(self) -> str | None:
        """Return the one open requirement, else the requirement of the latest record, else None."""
        still_open = self.open_requirements()
        if len(still_open) == 1:
            return still_open[0]
        latest = self.records[-1].get("req_id") if self.records else None
        return latest if isinstance(latest, str) and latest else None

    def start_of(self, req_id: str | None) -> RecordedStart | None:
        """Return the start the requirement's first routing decision records; None without a decision or a start.

        Only the first decision counts: a later one cannot move the baseline.
        """
        if req_id is None:
            return None
        for raw in self.records:
            if raw.get("req_id") != req_id or raw.get("type") != ROUTE_DECISION:
                continue
            start = raw.get("start")
            if raw.get("author") != ROUTE_ENGINE or not isinstance(start, dict):
                return None
            members = start.get("members")
            return RecordedStart(
                start.get("commit"), members if isinstance(members, dict) else {}
            )
        return None


def _closes(raw: Mapping[str, Any]) -> bool:
    """Return whether the record is the engine's decision that ends its requirement."""
    return (
        raw.get("type") == ROUTE_DECISION
        and raw.get("author") == ROUTE_ENGINE
        and raw.get("rule") == CLOSING_RULE
    )


def read_ledger(ledger: Path = LEDGER) -> Ledger:
    """Return the ledger's object lines in order; a missing or unreadable ledger holds none.

    The change set imports nothing of the handoff package, so the strict line
    parser stays out of reach. A line that repeats a key is no record here
    either, which is the one rule of that parser a recorded start depends on.
    """
    try:
        text = ledger.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return Ledger()
    records: list[dict[str, Any]] = []
    for line in text.split("\n"):
        try:
            raw = json.loads(line, object_pairs_hook=_unique_keys)
        except (ValueError, RecursionError):
            continue
        if isinstance(raw, dict):
            records.append(raw)
    return Ledger(tuple(records))


def _unique_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    """Build an object from its pairs, refusing a repeated key at any depth."""
    built: dict[str, Any] = {}
    for key, value in pairs:
        if key in built:
            raise ValueError(f"duplicate key {key!r}")
        built[key] = value
    return built


def baseline_for(recorded: object, root: Path | None = None) -> Baseline:
    """Return the recorded start when it still leads to HEAD, or the fallback with the reason."""
    if recorded is None:
        return Baseline(fallback_base(root), NO_START)
    commit = resolve_commit(recorded, root)
    if commit is None:
        return Baseline(fallback_base(root), START_UNREACHABLE)
    walked = git_exit("merge-base", "--is-ancestor", commit, "HEAD", root=root)
    if walked == 0:
        return Baseline(commit)
    reason = START_NOT_ANCESTOR if walked == _NOT_AN_ANCESTOR else GIT_FAILED
    return Baseline(fallback_base(root), reason)


def fallback_base(root: Path | None = None) -> str:
    """Return the merge base of HEAD with the default branch, or HEAD when no default branch shares history."""
    for ref in DEFAULT_BRANCH_REFS:
        if resolve_ref(ref, root) is None:
            continue
        merged = run_git("merge-base", ref, "HEAD", check=False, root=root).strip()
        if merged:
            return merged
    return "HEAD"
