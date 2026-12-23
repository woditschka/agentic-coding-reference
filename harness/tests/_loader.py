"""Load the hyphenated maintainer scripts by path for the harness test suites.

Importing it also takes the developer's own git settings out of the suite's process.
"""

import importlib.util
from pathlib import Path
from types import ModuleType


def _find_root() -> Path:
    # Bounded at the repo root (.git is a dir, or a file in a worktree): if the
    # sentinel is missing, fail loudly rather than climb into an ancestor whose
    # registry.py would be exec'd from outside the repo trust boundary.
    for parent in Path(__file__).resolve().parents:
        if (parent / "registry.py").is_file():
            return parent
        if (parent / ".git").exists():
            break
    raise RuntimeError("toolbox root (dir containing registry.py) not found")


ROOT: Path = _find_root()


def load(name: str, relpath: str) -> ModuleType:
    """Load ``ROOT / relpath`` as module ``name`` and return it."""
    spec = importlib.util.spec_from_file_location(name, ROOT / relpath)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


load(
    "git_settings", "core/scripts/agent-team/tests/git_settings.py"
).leave_out_personal_git_settings()
