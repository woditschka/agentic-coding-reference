"""Loads the test support the harness engine's own tests share."""

import importlib.util
from pathlib import Path
from types import ModuleType

_ENGINE_TESTS = (
    Path(__file__).resolve().parents[2] / "harness/core/scripts/agent-team/tests"
)


def load(name: str) -> ModuleType:
    """Return the named support module, which imports nothing but the standard library."""
    spec = importlib.util.spec_from_file_location(
        f"engine_test_{name}", _ENGINE_TESTS / f"{name}.py"
    )
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
