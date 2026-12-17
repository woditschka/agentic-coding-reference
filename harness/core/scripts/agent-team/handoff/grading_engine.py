"""The one place the handoff engine starts the grading engine: as a child, at the same tree state."""

import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path

ENGINE_TIMEOUT_SECONDS = 120
ENGINE = Path(__file__).resolve().parent.parent / "grading.py"
# What a child that outlives the timeout raises; callers name it from here.
EngineTimeoutError = subprocess.TimeoutExpired


def run_grading_engine(
    argv: Sequence[str], stdin: str | None = None
) -> subprocess.CompletedProcess[str]:
    """Run one command of the grading engine beside the handoff engine as a child."""
    # -E and -B: the child reads no interpreter variable from the caller's
    # environment and writes no bytecode into the project.
    return subprocess.run(
        [sys.executable, "-E", "-B", str(ENGINE), *argv],
        input=stdin,
        capture_output=True,
        text=True,
        timeout=ENGINE_TIMEOUT_SECONDS,
        check=False,
    )
