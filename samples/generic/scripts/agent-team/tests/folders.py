"""Folders a test works in: an empty one of its own, and the process's current one."""

import os
import tempfile
import unittest
from pathlib import Path


def a_folder(test: unittest.TestCase) -> Path:
    """Return an empty folder by its physical path; it is removed after the test."""
    holder = tempfile.TemporaryDirectory()
    test.addCleanup(holder.cleanup)
    return Path(holder.name).resolve()


def work_in(test: unittest.TestCase, folder: Path) -> None:
    """Make the folder the process's own until the test ends."""
    test.addCleanup(os.chdir, Path.cwd())
    os.chdir(folder)
