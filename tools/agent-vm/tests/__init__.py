"""Suites of the VM tool; its modules and the shared policy reader come from the checkout."""

import os
import pathlib
import sys

# A suite's outcome never depends on the developer's own git settings.
os.environ.update(
    GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1", XDG_CONFIG_HOME="/dev/null"
)

TOOL = pathlib.Path(__file__).resolve().parent.parent
for folder in (TOOL / "guest", TOOL.parent / "agent-dev", TOOL):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))
