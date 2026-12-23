"""Git repositories for tests: one to act on, and a history built once and copied for each test."""

import shutil
import subprocess
import tempfile
import unittest
from collections.abc import Callable
from pathlib import Path
from typing import Generic, TypeVar

from tests.folders import a_folder

AN_IDENTITY = (
    ("user.email", "t@example.invalid"),
    ("user.name", "t"),
    ("commit.gpgsign", "false"),
)


class Repo:
    """A git repository at a path, and the steps a test takes on it, in the given environment."""

    def __init__(self, path: Path, env: dict[str, str] | None = None) -> None:
        self.path = path
        self.env = env

    def init(self) -> "Repo":
        """Start an empty repository on the branch main."""
        self.path.mkdir()
        self.git("init", "-q", "-b", "main")
        self.identify()
        return self

    def identify(self) -> None:
        for key, value in AN_IDENTITY:
            self.git("config", key, value)

    def git(self, *args: str, **options) -> str:
        done = subprocess.run(
            ["git", *args],
            check=True,
            capture_output=True,
            text=True,
            **{"cwd": self.path, "env": self.env, **options},
        )
        return done.stdout.strip()

    def write(self, name: str, text: str) -> None:
        file = self.path / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text, encoding="utf-8")

    def read(self, name: str) -> str:
        return (self.path / name).read_text(encoding="utf-8")

    def commit(self, message: str = "change", *extra: str) -> str:
        """Commit everything and return the commit's id."""
        self.git("add", "-A")
        self.git("commit", "-qm", message, *extra)
        return self.git("rev-parse", "HEAD")


Facts = TypeVar("Facts")


class History(Generic[Facts]):
    """A folder of repositories that `build` fills once a test class; each test gets a fresh copy.

    `build` returns what the tests need to know, such as commit ids. A path is
    no such fact: it would point into the original.
    """

    def __init__(self, build: Callable[[Path], Facts]) -> None:
        self._build = build
        self._built: tuple[Path, Facts] | None = None

    def copy_for(self, test: unittest.TestCase) -> tuple[Path, Facts]:
        """Return a copy that lives as long as the test, and the facts of the original."""
        original, facts = self._built or self._build_for(type(test))
        top = a_folder(test)
        shutil.copytree(original, top, symlinks=True, dirs_exist_ok=True)
        for repository in top.iterdir():
            if (repository / ".git").is_dir():
                # The copies are new files to git, which would ask about each of them.
                Repo(repository).git("update-index", "-q", "--refresh")
        return top, facts

    def _build_for(self, case: type[unittest.TestCase]) -> tuple[Path, Facts]:
        holder = tempfile.TemporaryDirectory()
        case.addClassCleanup(holder.cleanup)
        case.addClassCleanup(self._forget)
        top = Path(holder.name).resolve()
        self._built = (top, self._build(top))
        return self._built

    def _forget(self) -> None:
        self._built = None
