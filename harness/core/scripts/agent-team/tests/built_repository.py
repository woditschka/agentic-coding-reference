"""Test cases whose git repositories are built once for the class and copied for each test."""

import os
import shutil
import subprocess
import tempfile
import unittest
from collections.abc import Mapping
from pathlib import Path

AN_IDENTITY = (
    ("user.email", "t@example.invalid"),
    ("user.name", "t"),
    ("commit.gpgsign", "false"),
)


class BuiltRepositoryCase(unittest.TestCase):
    """Each test works in a fresh copy, so nothing one test does reaches another.

    A subclass states its history in `build`. What `build` returns, such as
    commit ids, becomes attributes of every test. A path is no such fact: it
    would point into the original.
    """

    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        original, facts = self._built_once()
        self.top = Path(holder.name).resolve()
        shutil.copytree(original, self.top, symlinks=True, dirs_exist_ok=True)
        # The copies are new files to git, which would ask about each of them.
        self.git("update-index", "-q", "--refresh")
        for name, value in facts.items():
            setattr(self, name, value)

    @property
    def repo(self) -> Path:
        return self.top / "repo"

    def build(self) -> Mapping[str, str]:
        """Build the repository at `repo` and return its facts by attribute name."""
        raise NotImplementedError

    def init(self, repo: Path | None = None):
        """Start an empty repository on the branch main."""
        repo = repo or self.repo
        repo.mkdir()
        self.git("init", "-q", "-b", "main", cwd=repo)
        self.identify(repo)

    def identify(self, repo: Path | None = None):
        for key, value in AN_IDENTITY:
            self.git("config", key, value, cwd=repo or self.repo)

    def git(self, *args, **options):
        done = subprocess.run(
            ["git", *args],
            check=True,
            capture_output=True,
            text=True,
            **{"cwd": self.repo, **options},
        )
        return done.stdout.strip()

    def _built_once(self) -> tuple[Path, Mapping[str, str]]:
        case = type(self)
        if "_built" not in vars(case):
            holder = tempfile.TemporaryDirectory()
            case.addClassCleanup(holder.cleanup)
            self.top = Path(holder.name).resolve()
            case._built = (self.top, self.build())
            case.addClassCleanup(delattr, case, "_built")
        return case._built


class BuiltWorkspaceCase(BuiltRepositoryCase):
    """A project repository with a member repository beside it; the process runs in the project."""

    def setUp(self):
        super().setUp()
        self.git("update-index", "-q", "--refresh", cwd=self.member)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(self.repo)

    @property
    def repo(self) -> Path:
        return self.top / "product"

    @property
    def member(self) -> Path:
        return self.top / "product-api"

    def commit_all(self, repo: Path, message: str) -> str:
        """Commit everything in one of the two repositories and return the commit's id."""
        self.git("add", "-A", cwd=repo)
        self.git("commit", "-qm", message, cwd=repo)
        return self.git("rev-parse", "HEAD", cwd=repo)
