"""Find the moves between versions that more reps would settle, and the ones a note has settled."""

import itertools
import re
from collections.abc import Iterator
from dataclasses import dataclass

from pages.page_text import scrub

from records.operator_notes import Note
from records.run_records import KIND_REFUSAL, Run, version_key

# The escalation rule's confirmation depth: the default single rep plus the
# two re-runs the rule adds. A pair whose cells both reach this depth is
# settled, however the reps landed.
ESCALATION_CONFIRMED_REPS = 3


def spend_bound(cell_runs: list[Run]) -> str:
    """Return the `>=` lower-bound marker when any rep's spend went unrecorded."""
    return ">=" if any(not r.spend_known for r in cell_runs) else ""


# A cost-per-pass move past this share of the earlier cell's figure is not
# believed until re-run.
ESCALATION_COST_MOVE = 0.30


@dataclass(frozen=True)
class Escalation:
    """One cell pair tripping the escalation rule, with its follow-up sweep."""

    pin: str
    task: str
    earlier: str
    later: str
    triggers: tuple[str, ...]
    command: str | None
    bar_flip: bool
    unit_cost_lost: bool
    cost_move: float | None


def _severity(candidate: Escalation) -> tuple[int, int, float]:
    """Return the sort key listing candidates most severe first."""
    # A lost unit cost outranks a bar flip, a flip outranks a cost move, a
    # rise outranks a fall, a larger move a smaller.
    tier = 0 if candidate.unit_cost_lost else 1 if candidate.bar_flip else 2
    move = candidate.cost_move if candidate.cost_move is not None else 0.0
    return (tier, 0 if move > 0 else 1, -abs(move))


def unit_cost(cell_runs: list[Run]) -> float | None:
    """Return the cell's cost per pass, or None without a clearing rep."""
    cleared = sum(1 for r in cell_runs if r.cleared)
    if not cleared:
        return None
    return sum(r.agent_spend for r in cell_runs) / cleared


def _version_spec(label: str) -> str:
    """Return the --version argument reproducing a recorded label."""
    return "dev" if label.startswith("dev-") else label


# The shape a runnable spec, task id, or pin must hold before it renders as
# executable text in a follow-up command; mirrors the runner's label rule.
_SPEC_SAFE = re.compile(r"^[A-Za-z0-9._-]+\Z")


@dataclass(frozen=True, slots=True)
class CellPair:
    """Two adjacent version cells of one task under one pin."""

    pin: str
    task: str
    earlier: str
    later: str
    cell_a: list[Run]
    cell_b: list[Run]

    @property
    def settled(self) -> bool:
        """Tell whether both arms hold the confirmation depth."""
        return min(len(self.cell_a), len(self.cell_b)) >= ESCALATION_CONFIRMED_REPS

    @property
    def touches_dev(self) -> bool:
        """Tell whether either arm is a dev row."""
        return self.earlier.startswith("dev-") or self.later.startswith("dev-")


def _follow_up_command(pair: CellPair, kind: str, *, era_contract: bool) -> str | None:
    """Render the sweep re-running both arms of a tripped pair, or None when none reproduces it."""
    # Two dev rows collapse to one spec; a label, task id, or pin outside the
    # spec shape never renders as executable text. `(default)` is not a flag
    # value and stays implicit.
    spec_a, spec_b = _version_spec(pair.earlier), _version_spec(pair.later)
    if spec_a == spec_b:
        return None
    model = [] if pair.pin == "(default)" else [pair.pin]
    if not all(_SPEC_SAFE.match(part) for part in [spec_a, spec_b, pair.task, *model]):
        return None
    command = (
        f"python3 evals/run_eval.py --version {spec_a} --version {spec_b}"
        f" --task {pair.task} --reps 2"
    )
    if model:
        command += f" --model {pair.pin}"
    if kind != KIND_REFUSAL:
        command += " --judge"
    if era_contract:
        command += " --era-contract"
    return command


def _adjacent_cells(runs: list[Run]) -> Iterator[CellPair]:
    """Yield each task's adjacent version pairs within one pin."""
    # The one pairing both the escalation queue and the settled-moves check
    # walk, so a pair can never fall between them. A task unmeasured on an
    # intervening row pairs its two nearest measured cells.
    for pin in sorted({run.model_requested for run in runs}):
        pin_runs = [run for run in runs if run.model_requested == pin]
        for task in sorted({run.task for run in pin_runs}):
            task_runs = [run for run in pin_runs if run.task == task]
            versions = sorted({run.version for run in task_runs}, key=version_key)
            for earlier, later in itertools.pairwise(versions):
                yield CellPair(
                    pin,
                    task,
                    earlier,
                    later,
                    [run for run in task_runs if run.version == earlier],
                    [run for run in task_runs if run.version == later],
                )


def _priced_move(
    cell_a: list[Run], cell_b: list[Run]
) -> tuple[float, float, float] | None:
    """Return the pair's over-threshold cost move, or None when it stays under."""
    # A cell whose spend went entirely unrecorded compares as zero and is
    # excluded; the figure measures nothing.
    cost_a, cost_b = unit_cost(cell_a), unit_cost(cell_b)
    if cost_a is None or cost_b is None or cost_a <= 0 or cost_b <= 0:
        return None
    move = (cost_b - cost_a) / cost_a
    if abs(move) <= ESCALATION_COST_MOVE:
        return None
    return cost_a, cost_b, move


def escalation_candidates(runs: list[Run]) -> list[Escalation]:
    """List the unsettled pairs tripping the escalation rule, most severe first."""
    candidates = [
        candidate
        for pair in _adjacent_cells(runs)
        if not pair.settled and (candidate := _escalation(pair)) is not None
    ]
    return sorted(candidates, key=_severity)


def _escalation(pair: CellPair) -> Escalation | None:
    """Judge one unsettled pair against the triggers, or None when none trips."""
    cell_a, cell_b = pair.cell_a, pair.cell_b
    triggers: list[str] = []
    cleared_a = sum(1 for run in cell_a if run.cleared)
    cleared_b = sum(1 for run in cell_b if run.cleared)
    flipped = (cleared_a == len(cell_a)) != (cleared_b == len(cell_b))
    if flipped:
        triggers.append(
            f"bar verdict flipped ({cleared_a}/{len(cell_a)}"
            f" → {cleared_b}/{len(cell_b)})"
        )
    cost_move: float | None = None
    priced = _priced_move(cell_a, cell_b)
    if priced is not None:
        cost_a, cost_b, cost_move = priced
        # `>=` mirrors the trend cell, so the trigger never presents a
        # lower bound as a measurement.
        triggers.append(
            f"cost per pass {spend_bound(cell_a)}${cost_a:.2f}"
            f" → {spend_bound(cell_b)}${cost_b:.2f} ({cost_move * 100:+.0f}%)"
        )
    lost = unit_cost(cell_a) is not None and unit_cost(cell_b) is None
    if lost:
        triggers.append("unit cost lost (no clearing rep)")
    if not triggers:
        return None
    latest = max(cell_a + cell_b, key=lambda run: run.started)
    return Escalation(
        pin=pair.pin,
        task=pair.task,
        earlier=pair.earlier,
        later=pair.later,
        triggers=tuple(triggers),
        command=_follow_up_command(
            pair,
            latest.task_kind,
            era_contract=any(run.era_contract for run in cell_a + cell_b),
        ),
        bar_flip=flipped,
        unit_cost_lost=lost,
        cost_move=cost_move,
    )


def provisional_cells(runs: list[Run]) -> set[tuple[str, str, str]]:
    """Return the cells of tripped, unsettled pairs still under the confirmation depth."""
    depth: dict[tuple[str, str, str], int] = {}
    for r in runs:
        key = (r.model_requested, r.version, r.task)
        depth[key] = depth.get(key, 0) + 1
    thin: set[tuple[str, str, str]] = set()
    for candidate in escalation_candidates(runs):
        for version in (candidate.earlier, candidate.later):
            key = (candidate.pin, version, candidate.task)
            if depth.get(key, 0) < ESCALATION_CONFIRMED_REPS:
                thin.add(key)
    return thin


def has_comparable_pair(runs: list[Run]) -> bool:
    """Tell whether any (pin, task) cell spans two version rows."""
    by_cell: dict[tuple[str, str], set[str]] = {}
    for r in runs:
        by_cell.setdefault((r.model_requested, r.task), set()).add(r.version)
    return any(len(versions) > 1 for versions in by_cell.values())


ESCALATION_LEGEND = (
    "Derived candidates for the escalation rule, which stays operator-applied"
    " (README § Cost accounting and statistical discipline). A pair of"
    " adjacent version rows sharing pin and task lists while a trigger trips"
    f" and either cell holds fewer than {ESCALATION_CONFIRMED_REPS} reps."
    " Each command re-runs both arms, keeping the added reps adjacent in"
    " time. A `~` row in the trend table is an arm of a listed pair still"
    " under that depth. Pairs list most severe first — a lost unit cost, then"
    " a bar flip, then cost rises, then falls, larger moves first — so the"
    " list reads as a backfill queue."
)


def escalation_section(runs: list[Run]) -> list[str]:
    """Render the trend page's escalation check, omitted without a comparable pair."""
    if not has_comparable_pair(runs):
        return []
    lines = ["### Escalation check", "", ESCALATION_LEGEND, ""]
    candidates = escalation_candidates(runs)
    if not candidates:
        lines += [
            "No pair trips a trigger, or every tripped pair already holds"
            f" {ESCALATION_CONFIRMED_REPS} reps per arm.",
            "",
        ]
        return lines
    ambiguous = ambiguous_versions(runs)
    for candidate in candidates:
        collides = candidate.earlier in ambiguous or candidate.later in ambiguous
        pin = pin_note(candidate.pin) if collides else ""
        lines.append(
            f"- `{scrub(candidate.task)}` · `{scrub(candidate.earlier)} → {scrub(candidate.later)}`"
            f"{pin}: {', '.join(candidate.triggers)}"
        )
        lines.append(
            f"  `{candidate.command}`"
            if candidate.command
            else "  (no runnable follow-up command for this pair's recorded labels)"
        )
    lines.append("")
    return lines


@dataclass(frozen=True)
class SettledMove:
    """One settled pair whose cost per pass moved past the threshold unexplained."""

    pin: str
    task: str
    earlier: str
    later: str
    cost_a: float
    cost_b: float
    bound_a: str
    bound_b: str
    move: float


def _pair_noted(pair: CellPair, notes: tuple[Note, ...]) -> bool:
    """Tell whether an operator note explains the pair's move."""
    # A note scoped to the task and either version, or task-wide, explains
    # the pair; it must be dated no earlier than the younger cell's first
    # rep, so an old note never mutes a later move, and a model-scoped note
    # explains only its own pin's pairs.
    firsts = [
        min(days)
        for cell in (pair.cell_a, pair.cell_b)
        if (days := [run.started[:10] for run in cell if run.started])
    ]
    born = max(firsts) if firsts else None
    return any(
        note.task == pair.task
        and note.model in (None, pair.pin)
        and note.version in (None, pair.earlier, pair.later)
        and (born is None or note.date >= born)
        for note in notes
    )


def settled_moves_check(
    runs: list[Run], notes: tuple[Note, ...]
) -> tuple[bool, list[SettledMove]]:
    """Return whether any settled pair exists and the settled moves no note explains."""
    # The queue stops listing a pair once both arms reach depth, so without
    # this check a believed-shift-sized move between settled cells never
    # surfaces.
    # A pair touching a dev row never lists and never counts as settled: a
    # pre-release move is resolved by the release decision, not a note.
    settled = [
        pair for pair in _adjacent_cells(runs) if pair.settled and not pair.touches_dev
    ]
    flagged = [
        move
        for pair in settled
        if not _pair_noted(pair, notes) and (move := _settled_move(pair)) is not None
    ]
    flagged.sort(key=lambda move: (0 if move.move > 0 else 1, -abs(move.move)))
    return bool(settled), flagged


def _settled_move(pair: CellPair) -> SettledMove | None:
    """Price one settled pair's move, or None when it stays under the threshold."""
    priced = _priced_move(pair.cell_a, pair.cell_b)
    if priced is None:
        return None
    cost_a, cost_b, move = priced
    return SettledMove(
        pair.pin,
        pair.task,
        pair.earlier,
        pair.later,
        cost_a,
        cost_b,
        spend_bound(pair.cell_a),
        spend_bound(pair.cell_b),
        move,
    )


SETTLED_MOVES_LEGEND = (
    "Settled pairs — both arms at the confirmation depth, so the escalation"
    " queue no longer lists them — whose cost per pass moved past"
    f" {ESCALATION_COST_MOVE:.0%} of the earlier cell with no explaining"
    " operator note: one scoped to the task and either of the pair's"
    " versions, or a task-wide condition note; dated no earlier than the"
    " younger cell's first rep (both rows existed when it was written), and"
    " matching the pair's pin when it names a model."
    " The README's rule is the reason this renders: a rise with no named"
    " mechanism is a regression at any percentage. A `>=` figure is a lower"
    " bound — a rep's spend went unrecorded. Dev rows never list: a"
    " pre-release move is resolved by the release decision, not a note."
    " Resolve a row by attributing the move from the committed ledgers and"
    " landing the note; rows list rises before falls, larger moves first."
)


def settled_moves_section(runs: list[Run], notes: tuple[Note, ...]) -> list[str]:
    """Render the settled-moves check, omitted while no settled pair exists."""
    any_settled, flagged = settled_moves_check(runs, notes)
    if not any_settled:
        return []
    lines = ["### Settled moves without a note", "", SETTLED_MOVES_LEGEND, ""]
    if not flagged:
        lines += [
            f"No settled pair moved past {ESCALATION_COST_MOVE:.0%} without"
            " an explaining operator note.",
            "",
        ]
        return lines
    ambiguous = ambiguous_versions(runs)
    for move in flagged:
        collides = move.earlier in ambiguous or move.later in ambiguous
        pin = pin_note(move.pin) if collides else ""
        lines.append(
            f"- `{scrub(move.task)}` · `{scrub(move.earlier)} → {scrub(move.later)}`"
            f"{pin}: cost per pass {move.bound_a}${move.cost_a:.2f}"
            f" → {move.bound_b}${move.cost_b:.2f}"
            f" ({move.move * 100:+.0f}%), no explaining note"
        )
    lines.append("")
    return lines


def escalation_report(runs: list[Run]) -> str:
    """Render the sweep's terminal tail: the escalation candidates as copy-ready commands."""
    if not has_comparable_pair(runs):
        return ""
    candidates = escalation_candidates(runs)
    if not candidates:
        return "escalation check: no pair trips a trigger"
    ambiguous = ambiguous_versions(runs)
    lines = [
        "Escalation candidates (operator-applied rule, README § Cost"
        " accounting and statistical discipline):"
    ]
    for candidate in candidates:
        collides = candidate.earlier in ambiguous or candidate.later in ambiguous
        pin = pin_note(candidate.pin) if collides else ""
        lines.append(
            f"  {scrub(candidate.task)} ({scrub(candidate.earlier)} → {scrub(candidate.later)}){pin}:"
            f" {', '.join(candidate.triggers)}"
        )
        lines.append(
            f"    {candidate.command}"
            if candidate.command
            else "    (no runnable follow-up command for this pair's recorded labels)"
        )
    return "\n".join(lines)


def pin_note(pin: str) -> str:
    """Render the pin note for a row whose pin deviates from the record's norm."""
    if pin == "(default)":
        return " (default pin)"
    return f" (pin {scrub(pin.removeprefix('claude-'))})"


def ambiguous_versions(runs: list[Run]) -> set[str]:
    """Return the versions the record holds under more than one requested pin."""
    pins: dict[str, set[str]] = {}
    for r in runs:
        pins.setdefault(r.version, set()).add(r.model_requested)
    return {v for v, p in pins.items() if len(p) > 1}
