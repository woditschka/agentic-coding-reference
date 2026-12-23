"""What the suites of the battery's checks share: a quiet run of one check, and values."""

import contextlib
import io
import sys
from collections.abc import Callable

from _loader import ROOT

sys.path.insert(0, str(ROOT))
import registry
from verify_harness.battery import Battery

STACKS = registry.STACKS
SOME_MYPY_PATH = "/usr/bin/mypy"


def run_check(
    check: Callable[[Battery], None], *, quick: bool = False, strict: bool = False
) -> tuple[bool, str]:
    """Run one check on a battery of its own; return whether it failed, and what it printed."""
    b, printed = Battery(quick=quick, strict=strict), io.StringIO()
    with contextlib.redirect_stdout(printed), contextlib.redirect_stderr(printed):
        check(b)
    return b.failed, printed.getvalue()
