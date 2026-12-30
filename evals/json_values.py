"""Read values of an expected type out of decoded JSON. Stdlib-only."""

import math


def finite(value: object) -> float | None:
    """Return a usable number from an agent-influenceable record, or None."""
    # A JSON `true` is not a dollar, and json.loads accepts bare NaN and
    # Infinity, which must not poison arithmetic or abort the corpus render.
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        number = float(value)
    except OverflowError:
        return None
    return number if math.isfinite(number) else None


def str_or_none(value: object) -> str | None:
    """Return a record's string value, or None for any other type."""
    return value if isinstance(value, str) else None


def int_or_none(value: object) -> int | None:
    """Return a record's integer value, or None for a bool or any other type."""
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    return None


def bool_or_none(value: object) -> bool | None:
    """Return a record's boolean value, or None for any other type."""
    return value if isinstance(value, bool) else None


def json_table(record: dict[str, object], key: str) -> dict[str, object]:
    """Return the object under key, or {} when it is absent or not an object."""
    value = record.get(key)
    return value if isinstance(value, dict) else {}


def json_list(value: object) -> list[object]:
    """Return a record's list value, or [] when it is not a list."""
    return value if isinstance(value, list) else []
