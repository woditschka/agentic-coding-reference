"""Decide the commits a slice starts from, over the ledger and the heads the caller read.

The review of the whole slice compares against these commits, so they are named
only when the ledger proves that no work precedes them: the requirement holds
its intake and nothing else, and each head was committed by its first record.
Without the proof there is no start, and the review fails closed to the full
roster. A leaf: it reads no repository.
"""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Any

from .ledger import Entry
from .records import IntakeDecision
from .timestamps import seconds_of


@dataclass(frozen=True, slots=True)
class Head:
    """The commit a repository's HEAD names and its commit time; None for what could not be read."""

    commit: str | None
    seconds: float | None

    def committed_by(self, moment: float) -> bool:
        """Return whether HEAD was committed no later than a moment; an unreadable head was not."""
        # Commit times carry whole seconds, so the moment's second counts as a whole.
        return (
            self.commit is not None
            and self.seconds is not None
            and self.seconds <= int(moment)
        )


def slice_opening(log: Sequence[Entry], req_id: str) -> float | None:
    """Return the moment a requirement opened, while intakes are all it holds; None otherwise."""
    records = [entry for entry in log if entry.req_id == req_id]
    if not records or not all(isinstance(e.record, IntakeDecision) for e in records):
        return None
    return seconds_of(records[0].ts)


def starting_commits(
    opened: float, project: Head, members: Iterable[tuple[str, Head]]
) -> dict[str, Any] | None:
    """Return the project's commit and each member's by key, of the heads committed by the opening.

    None when the project's own head is not one of them; no member is read then.
    """
    if not project.committed_by(opened):
        return None
    start: dict[str, Any] = {"commit": project.commit}
    proven = {key: head.commit for key, head in members if head.committed_by(opened)}
    if proven:
        start["members"] = proven
    return start
