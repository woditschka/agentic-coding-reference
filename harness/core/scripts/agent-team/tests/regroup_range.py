"""The range the regroup suites start from: a change, a change of another file, and a fix of the first."""

from pathlib import Path

from tests.built_repository import History, Repo

A_FILE, ANOTHER_FILE = "one.txt", "two.txt"


def four_commits(top: Path) -> tuple[str, str, str, str]:
    """Return the base and the three commits of the range, oldest first."""
    repo = Repo(top / "repo").init()
    commits = []
    for name, text in (
        (A_FILE, "a\n"),
        (A_FILE, "a\nb\n"),
        (ANOTHER_FILE, "x\n"),
        (A_FILE, "a\nb\nc\n"),
    ):
        repo.write(name, text)
        commits.append(repo.commit())
    base, first, other, fix = commits
    return base, first, other, fix


FOUR_COMMITS = History(four_commits)
