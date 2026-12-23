"""Values the suites of the battery's checks share."""

import sys

from _loader import ROOT

sys.path.insert(0, str(ROOT))
import registry

STACKS = registry.STACKS
SOME_MYPY_PATH = "/usr/bin/mypy"
