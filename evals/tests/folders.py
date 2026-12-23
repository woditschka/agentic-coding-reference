"""The empty folder a test works in, as the harness engine's own tests build it."""

import importlib.util
from pathlib import Path

_SOURCE = (
    Path(__file__).resolve().parents[2]
    / "harness/core/scripts/agent-team/tests/folders.py"
)
_spec = importlib.util.spec_from_file_location("engine_test_folders", _SOURCE)
assert _spec is not None
assert _spec.loader is not None
_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_module)

a_folder = _module.a_folder
