"""Read the project's repository state the ledger gates need: the PRD at HEAD and in the tree, the dirty design docs, the declared members.

A leaf over the git gateway; `git` runs against the current working directory. Every
read answers None when the repository cannot be read, and the callers fail closed on it.
"""

import re
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, Protocol, TypeAlias

import gitcall

from .timestamps import parse_iso_seconds

RepositoryState: TypeAlias = Literal["ok", "no-repo", "unborn"]

PRD_PATH = "docs/prd.md"
ADR_INDEX = "docs/adr/README.md"
AUDITED_DOCS = ("docs/system-design.md", "docs/adr/")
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

    def dirty_design_doc_paths(self) -> list[str] | None:
        """Return every uncommitted design-doc path, tracked, untracked, or ignored; None when git fails."""
        ...

    def design_docs_baseline(self) -> Baseline:
        """Return the last commit touching the audited docs."""
        ...

    def member_folders(self) -> frozenset[str] | None:
        """Return the folders of the members the layout declares, empty without one; None when it cannot be read."""
        ...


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
            return "no-repo"
        if not head:
            return "unborn"
        return "ok"

    def committed_prd_lines(self) -> list[str] | None:
        """Return the PRD's lines at HEAD, empty when HEAD holds no PRD, None when git fails or the PRD is not UTF-8."""
        # The prefix maps the cwd-relative path to its repo-relative one, so a
        # nested checkout reads the file the pipeline edits.
        try:
            prefix = gitcall.path_prefix()
            if prefix is None:
                return None
            repo_path = f"{prefix}{PRD_PATH}"
            tracked = gitcall.committed_at_head(repo_path)
            if tracked is None:
                return None
            if not tracked:
                return []
            return gitcall.lines_at_head(repo_path)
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

    def dirty_design_doc_paths(self) -> list[str] | None:
        """Return every uncommitted design-doc path, tracked, untracked, or ignored; None when git fails."""
        # The changed paths stay project-relative in a nested checkout, so
        # they can match the covering records.
        try:
            dirty = gitcall.paths_changed_since_head(AUDITED_DOCS)
            untracked = gitcall.untracked_paths(AUDITED_DOCS)
            ignored = gitcall.ignored_paths(AUDITED_DOCS)
        except OSError:
            return None
        if dirty is None or untracked is None or ignored is None:
            return None
        return sorted({p for p in dirty + untracked + ignored if p})

    def design_docs_baseline(self) -> Baseline:
        """Return the last commit touching the audited docs."""
        try:
            head_ts = gitcall.last_commit_time(AUDITED_DOCS)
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
