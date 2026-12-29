"""Read the project's repository state the ledger gates need: the PRD at HEAD and in the tree, the dirty design docs, the declared members.

A leaf over the git gateway; `git` runs against the current working directory. Every
read answers None when the repository cannot be read, and the callers fail closed on it.
"""

import os
import re
import tomllib
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, Protocol, TypeAlias

import gitcall

from .timestamps import parse_iso_seconds

RepositoryState: TypeAlias = Literal["ok", "no-repo", "unborn"]

PRD_PATH = "docs/prd.md"
ADR_INDEX = "docs/adr/README.md"
AUDITED_DOCS = ("docs/system-design.md", "docs/adr/")
# A file system that folds case opens an audited doc under any case spelling,
# and git stores the one it was added under. The reads match every spelling
# and report the stored one.
_AUDITED_IN_ANY_CASE = tuple(f":(icase){spec}" for spec in AUDITED_DOCS)
GIT_ENTRY = ".git"
LAYOUT_PATH = "scripts/layout.toml"
# A member lives in one folder beside the project: `../<folder>`, no deeper
# path, no parent step, no control character.
_MEMBER_PATH_RE = re.compile(r"\.\./(?!\.\.?$)([^/\x00-\x1f\x7f]+)")
# A pathological PRD fails the route-time scope-lock closed instead of loading.
PRD_SIZE_CAP = 4_000_000


@dataclass(frozen=True, slots=True)
class Baseline:
    """The last commit touching the audited docs: whether it could be read, and its seconds."""

    readable: bool
    seconds: float | None = None


class Repository(Protocol):
    """The repository reads the append gates, the scope lock, and the autofix audit make."""

    def state(self) -> RepositoryState | None:
        """Return whether HEAD exists; None when git cannot run."""
        ...

    def committed_prd_lines(self) -> list[str] | None:
        """Return the PRD's lines at HEAD, empty when HEAD holds no PRD, None when git fails."""
        ...

    def worktree_prd_text(self) -> str | None:
        """Return the working PRD's text, empty when absent, None when unreadable or oversized."""
        ...

    def worktree_text(self, file: str) -> str | None:
        """Return a working file's text, None when it is absent, unreadable or oversized."""
        ...

    def committed_at_head(self, file: str) -> bool | None:
        """Return whether the last commit holds the file; None when git fails."""
        ...

    def staged_prd_text(self) -> str | None:
        """Return the staged PRD's text, empty when the index holds no PRD, None when git fails."""
        ...

    def dirty_design_doc_paths(self) -> list[str] | None:
        """Return every uncommitted design-doc path, tracked, untracked, or ignored; None when git fails."""
        ...

    def design_docs_baseline(self) -> Baseline:
        """Return the last commit touching the audited docs."""
        ...

    def member_folders(self) -> frozenset[str] | None:
        """Return the folders of the members the layout declares, empty without one; None when it cannot be read."""
        ...


def _git_entry_above() -> bool:
    """Report whether the working directory or a folder above it holds a `.git` entry."""
    here = Path.cwd()
    return any(os.path.lexists(folder / GIT_ENTRY) for folder in (here, *here.parents))


def stored_prd_name(spellings: Sequence[str]) -> str | None:
    """Return the one name the repository stores the PRD under, the PRD path when it stores none; None when it stores several."""
    # A file system that folds case opens one file under every spelling, and
    # git keeps the spelling the file was added under. Two stored spellings
    # leave no single old text to compare with.
    if len(spellings) > 1:
        return None
    return spellings[0] if spellings else PRD_PATH


def _stored_prd_name() -> str | None:
    """Return the PRD's stored name in the index and HEAD together; None when git fails or they hold several."""
    spellings = gitcall.stored_spellings(PRD_PATH, with_head=True)
    return None if spellings is None else stored_prd_name(spellings)


@dataclass(frozen=True, slots=True)
class GitRepository:
    """The repository read through `git` from the current working directory."""

    prd_size_cap: int = PRD_SIZE_CAP

    def state(self) -> RepositoryState | None:
        """Return "ok", "no-repo", or "unborn"; None when git cannot run."""
        try:
            repo = gitcall.inside_repository()
            head = gitcall.has_commits()
        except OSError:
            return None
        if not repo:
            # git also fails on a repository it refuses to read. Only a
            # folder with no `.git` entry above it is outside one.
            return None if _git_entry_above() else "no-repo"
        if not head:
            return "unborn"
        return "ok"

    def committed_prd_lines(self) -> list[str] | None:
        """Return the PRD's lines at HEAD, empty when HEAD holds no PRD, None when git fails or the PRD is not UTF-8."""
        # The prefix maps the cwd-relative path to its repo-relative one, so a
        # nested checkout reads the file the pipeline edits.
        try:
            prefix = gitcall.path_prefix()
            name = _stored_prd_name()
            if prefix is None or name is None:
                return None
            repo_path = f"{prefix}{name}"
            tracked = gitcall.committed_at_head(repo_path)
            if tracked is None:
                return None
            return gitcall.lines_at_head(repo_path) if tracked else []
        except (OSError, ValueError):
            # git decodes strictly, so a committed byte outside UTF-8 raises.
            return None

    def worktree_prd_text(self) -> str | None:
        """Return the working PRD's text, empty when absent, None when unreadable or oversized."""
        prd = Path(PRD_PATH)
        try:
            if prd.is_file() and prd.stat().st_size > self.prd_size_cap:
                return None
            return prd.read_text(encoding="utf-8")
        except FileNotFoundError:
            return ""
        except (OSError, ValueError):
            return None

    def committed_at_head(self, file: str) -> bool | None:
        """Return whether the last commit holds the file; None when git fails."""
        # The prefix maps the project's path to the repository's, so a project
        # below the top folder asks about its own file.
        try:
            prefix = gitcall.path_prefix()
            return None if prefix is None else gitcall.committed_at_head(prefix + file)
        except OSError:
            return None

    def worktree_text(self, file: str) -> str | None:
        """Return a working file's text, None when it is absent, unreadable or oversized."""
        path = Path(file)
        try:
            if path.stat().st_size > self.prd_size_cap:
                return None
            return path.read_text(encoding="utf-8")
        except (OSError, ValueError):
            return None

    def staged_prd_text(self) -> str | None:
        """Return the staged PRD's text, empty when the index holds no PRD, None when git fails or the text is not UTF-8."""
        try:
            staged = gitcall.stored_spellings(PRD_PATH, with_head=False)
            if staged is None or len(staged) > 1:
                return None
            return gitcall.text_in_index(staged[0]) if staged else ""
        except (OSError, ValueError):
            return None

    def dirty_design_doc_paths(self) -> list[str] | None:
        """Return every uncommitted design-doc path, tracked, staged, untracked, or ignored; None when git fails."""
        # The changed paths stay project-relative in a nested checkout, so
        # they can match the covering records. Each is spelled as stored.
        try:
            listings = (
                gitcall.paths_changed_since_head(_AUDITED_IN_ANY_CASE),
                gitcall.paths_staged_since_head(_AUDITED_IN_ANY_CASE),
                gitcall.untracked_paths(_AUDITED_IN_ANY_CASE),
                gitcall.ignored_paths(_AUDITED_IN_ANY_CASE),
            )
        except OSError:
            return None
        found: set[str] = set()
        for listing in listings:
            if listing is None:
                return None
            found.update(path for path in listing if path)
        return sorted(found)

    def design_docs_baseline(self) -> Baseline:
        """Return the last commit touching the audited docs."""
        try:
            head_ts = gitcall.last_commit_time(_AUDITED_IN_ANY_CASE)
        except OSError:
            head_ts = None
        if head_ts is None:
            return Baseline(False)
        if not head_ts.strip():
            return Baseline(True)
        since = parse_iso_seconds(head_ts)
        return Baseline(since is not None, since)

    def member_folders(self) -> frozenset[str] | None:
        """Return the folders of the members the layout declares, empty without one; None when it cannot be read or parsed."""
        try:
            with Path(LAYOUT_PATH).open("rb") as handle:
                layout = tomllib.load(handle)
        except FileNotFoundError:
            return frozenset()
        except (OSError, ValueError, RecursionError):
            # A TOML or UTF-8 decoding error is a ValueError.
            return None
        return declared_member_folders(layout)


def declared_member_folders(layout: object) -> frozenset[str]:
    """Return the folder of each `[workspace.members]` entry whose path is `../<folder>`; any other shape names none."""
    workspace = layout.get("workspace") if isinstance(layout, dict) else None
    members = workspace.get("members") if isinstance(workspace, dict) else None
    if not isinstance(members, dict):
        return frozenset()
    paths = (m.get("path") for m in members.values() if isinstance(m, dict))
    matches = (_MEMBER_PATH_RE.fullmatch(p) for p in paths if isinstance(p, str))
    return frozenset(match.group(1) for match in matches if match)


def head_commit(directory: str | None = None) -> str | None:
    """Return the commit HEAD names in the directory's repository; None when there is none or git cannot run."""
    try:
        return gitcall.head_commit(directory)
    except OSError:
        return None


def head_commit_seconds(directory: str | None = None) -> float | None:
    """Return the commit time of HEAD in the directory's repository as POSIX seconds; None when it cannot be read."""
    try:
        return gitcall.head_commit_seconds(directory)
    except OSError:
        return None
