"""Hold what a trial, another shape of the harness, tells the bench about itself."""

import datetime
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

Records = Sequence[Mapping[str, object]]


@dataclass(frozen=True, slots=True)
class Trial:
    """One trial: its names, how it is built and routed, and what its page says."""

    name: str
    # The word its run folders carry before the rep, and its side of the page.
    word: str
    # The version it is built on when none is named.
    baseline: str
    # The day its files leave the tree when no result was recorded before.
    ends: datetime.date
    # The files that make it, as repository paths.
    sources: tuple[str, ...]
    # The engine that answers in the team router's place, in the router's form.
    engine: str
    # Changes a built marketplace into the trial's, in place.
    apply: Callable[[Path], object]
    # Changes a project that holds the harness as files into the trial's, its
    # agents on the model named, and returns a name for the content.
    apply_to_project: Callable[[Path, str | None], str]
    # What a run's ledger and session transcripts show of the trial's own
    # conditions, each held or not; None where the run says nothing of them.
    check: Callable[[Records, Sequence[Path]], dict[str, bool] | None]
    # The rules under which its engine stops for the owner. It records no halt,
    # so its answer names the cause where the team's names the standing halt.
    owner_halts: frozenset[str]
    # How the page words each condition that did not hold.
    misses: Mapping[str, str]
    # The page's opening paragraphs, and its note under the money table.
    intro: tuple[str, ...]
    money_note: str
