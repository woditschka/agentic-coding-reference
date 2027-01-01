"""Read what developing the harness used, from the file the maintainer keeps by hand."""

import math
import re
import tomllib
from collections.abc import Mapping

from records import bench_paths
from records.operator_notes import NotesError

_A_MONTH = re.compile(r"[0-9]{4}-(0[1-9]|1[0-2])\Z")
# The order the page names the families in.
FAMILIES = ("Fable", "Opus", "Sonnet", "Haiku")
# The list price per month and model.
DevelopmentCosts = Mapping[str, Mapping[str, float]]


def family_of(model: str) -> str:
    """Return the family a model's name opens with."""
    return model.partition(" ")[0]


def _amounts(month: str, entry: object) -> dict[str, float]:
    """Return one month's amounts, refusing a name or a figure the page cannot place."""
    where = f"{bench_paths.DEVELOPMENT_COSTS.name}: {month}"
    if not _A_MONTH.match(month):
        raise NotesError(f"{where} is no month (YYYY-MM)")
    if not isinstance(entry, dict) or not entry:
        raise NotesError(f"{where} needs an amount per model")
    amounts = {}
    for model, amount in entry.items():
        if family_of(model) not in FAMILIES:
            raise NotesError(f"{where}: {model} is of no known family {FAMILIES}")
        number = isinstance(amount, int | float) and not isinstance(amount, bool)
        if not number or not math.isfinite(amount) or amount < 0:
            raise NotesError(f"{where}: {model} needs an amount in dollars")
        amounts[model] = float(amount)
    return amounts


def load_development_costs() -> DevelopmentCosts:
    """Load the record, empty where no file is kept."""
    path = bench_paths.DEVELOPMENT_COSTS
    if not path.is_file():
        return {}
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as error:
        raise NotesError(f"{path.name}: {error}") from error
    return {month: _amounts(month, data[month]) for month in sorted(data)}
