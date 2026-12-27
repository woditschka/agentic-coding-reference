#!/usr/bin/env python3
"""Carry a project between this computer and its copy in the VM, treating every answer from the VM as hostile."""

import contextlib
import fcntl
import hashlib
import itertools
import json
import os
import re
import tempfile
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, replace
from pathlib import Path, PurePosixPath
from typing import IO, Protocol

import project_state as ps

# Where the staged version of a file stays when a sync moves the branch.
STAGED_REFS = "refs/claude-vm/staged"
MARK = b"claude-vm-answer "
MAX_ANSWER_BYTES = 1 << 20
# Lines a login file may print before the answer.
MAX_NOISE_LINES = 50
MAX_PACK_BYTES = 2 << 30
MAX_IGNORE_BYTES = 256 << 10
# What a side without a common state names in its place.
NO_BASE = "none"
SPOOL_BYTES = 8 << 20
COPY_CHUNK = 1 << 20
SHOWN_CHANGES = 12
SHOWN_COMMITS = 10
MAX_NAME = 100
# Files a tool on this computer runs or obeys without being asked: git hooks, CI
# workflows, agent and editor settings, build files and shell start files.
SELF_RUNNING_FOLDERS = frozenset(
    {
        ".githooks",
        ".husky",
        ".github",
        ".claude",
        ".agents",
        ".codex",
        ".opencode",
        ".vibe",
        ".cursor",
        ".vscode",
        ".idea",
        ".devcontainer",
        ".mvn",
        "gradle",
        "buildsrc",
        ".cargo",
        ".circleci",
        ".run",
        ".zed",
        ".gemini",
    }
)
SELF_RUNNING_NAMES = frozenset(
    {
        "makefile",
        "justfile",
        "rakefile",
        "package.json",
        "pom.xml",
        "mvnw",
        "gradlew",
        "conftest.py",
        "setup.py",
        "pyproject.toml",
        "noxfile.py",
        "build.rs",
        "agents.md",
        "claude.md",
        ".mcp.json",
        ".envrc",
        ".pre-commit-config.yaml",
        ".gitattributes",
        ".gitignore",
        ".gitmodules",
        ".gitlab-ci.yml",
        ".npmrc",
        ".yarnrc.yml",
        ".lfsconfig",
        "gradle.properties",
        "build.xml",
        "gnumakefile",
        "cmakelists.txt",
        "claude.local.md",
        "agents.override.md",
        "setup.cfg",
        "tox.ini",
        "pytest.ini",
        "sitecustomize.py",
        # These two make any folder a git repository with settings of its own.
        "head",
        "config",
        ".pnpmfile.cjs",
        "pnpm-workspace.yaml",
        "cargo.toml",
        "go.mod",
        "go.work",
        "gemfile",
        "package-lock.json",
        "package.swift",
        "build.sbt",
        "flake.nix",
        "gemini.md",
        ".tool-versions",
    }
)
# Up to the first dot: these come with several endings.
SELF_RUNNING_STEMS = frozenset(
    {
        "compose",
        "docker-compose",
        "dockerfile",
        "jenkinsfile",
        "lefthook",
        "mise",
        "taskfile",
    }
)
SELF_RUNNING_SUFFIXES = frozenset(
    {".sh", ".bash", ".zsh", ".command", ".gradle", ".kts", ".mk", ".bat", ".ps1"}
)

# Settings of a build tool: vite.config.js, .eslintrc.js, .bazelrc.
SETTINGS_FILE = re.compile(r".+\.config\.\w+|\..+rc|\..+rc\.\w+|\..+rules")

Say = Callable[[str], None]


class Guest(Protocol):
    """The VM's side of the sync, one connection per call."""

    def ask(self, verb: str, folder: str, out: IO[bytes]) -> None:
        """Run a verb that only answers, writing its raw output."""

    def give(self, folder: str, source: IO[bytes], out: IO[bytes]) -> None:
        """Send a request and its pack, writing the raw answer."""


@dataclass(frozen=True, slots=True)
class Copy:
    """What the VM says about its copy, each field checked for its shape."""

    commit: str | None
    # Whether it still knows the last common state. After a return to an older
    # snapshot of the VM it does not.
    continues: bool = False
    unfinished: bool = False
    other_branches: tuple[str, ...] = ()
    left_out: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class Project:
    """One project folder on this computer and the names it goes by."""

    repo: ps.Repository
    # The folder's name in the VM.
    folder: str
    # The references that remember what both sides last had in common.
    refs: str
    # The remote-tracking name under which the VM's work is kept aside.
    aside: str


def open_project(folder: Path, machine: str) -> Project:
    """Open the project a folder belongs to, under names no other project shares."""
    repo = ps.open_repository(folder)
    digest = hashlib.sha256(str(repo.root).encode("utf-8", "surrogateescape"))
    slug = re.sub(r"[^A-Za-z0-9._-]+|\.{2,}", "-", repo.root.name).strip("-._")[:40]
    name = f"{slug or 'project'}-{digest.hexdigest()[:8]}"
    return Project(
        repo,
        name,
        f"refs/claude-vm/machine/{machine}/{name}",
        f"refs/remotes/{machine}",
    )


@contextmanager
def only_session(project: Project) -> Iterator[None]:
    """Hold the project for one session, refusing a second one."""
    lock = project.repo.git_dir / "claude-vm.lock"
    # Neither following a link nor emptying the file: the folder may have come
    # from someone else.
    flags = os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_CLOEXEC
    try:
        descriptor = os.open(lock, flags, 0o600)
    except OSError as exc:
        raise ps.StateError(f"{lock} cannot be used as a lock file.") from exc
    with os.fdopen(descriptor, "r+b") as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise ps.StateError(
                "another claude-vm session has this project open. Leave it first."
            ) from exc
        yield


def read_answer(raw: IO[bytes]) -> dict[str, object]:
    """Find and parse the answer line, leaving the stream at the pack behind it."""
    for _ in range(MAX_NOISE_LINES):
        line = raw.readline(MAX_ANSWER_BYTES)
        if line.startswith(MARK) and line.endswith(b"\n"):
            try:
                answer = json.loads(line.removeprefix(MARK))
            except (ValueError, RecursionError) as exc:
                raise ps.StateError("the VM's answer could not be read.") from exc
            if isinstance(answer, dict):
                return answer
        if not line:
            break
    raise ps.StateError("the VM gave no usable answer.")


def _copy(answer: dict[str, object]) -> Copy:
    """Check the answer that describes the VM's copy."""
    if answer.get("exists") is False:
        return Copy(commit=None)
    commit = answer.get("commit")
    if not ps.is_object_id(commit):
        raise ps.StateError("the VM described its copy in a form that is not valid.")
    return Copy(
        commit=str(commit),
        continues=answer.get("continues") is True,
        unfinished=answer.get("unfinished") is not None,
        other_branches=_texts(answer.get("other_branches")),
        left_out=_texts(answer.get("left_out")),
    )


def _texts(value: object) -> tuple[str, ...]:
    """Reduce a list from the VM to a few printable texts."""
    items = value[:SHOWN_CHANGES] if isinstance(value, list) else []
    return tuple(ps.clipped(str(item)) for item in items)


@dataclass(frozen=True, slots=True)
class Sync:
    """One project and the VM that holds its copy."""

    project: Project
    guest: Guest
    say: Say
    # How the person starts this tool for this machine.
    command: str = "claude-vm"

    @property
    def repo(self) -> ps.Repository:
        """Return the project's working tree on this computer."""
        return self.project.repo

    def _ref(self, name: str) -> str:
        return f"{self.project.refs}/{name}"

    def base(self) -> str | None:
        """Return the state both sides last had in common."""
        return ps.kept(self.repo, self._ref("base"))

    def before_session(self, *, use_local: bool = False) -> None:
        """Bring both sides to one state, so the session starts from the folder as it is."""
        self._reopened()._start(use_local=use_local)

    def _reopened(self) -> "Sync":
        """Read git's settings anew: a hook or filter added since must be off as well."""
        repo = ps.open_repository(self.repo.root)
        return replace(self, project=replace(self.project, repo=repo))

    def _start(self, *, use_local: bool) -> None:
        ps.refuse_unsupported(self.repo)
        here = self._captured()
        ps.refuse_oversized(self.repo, here)
        if here.withheld:
            self.say(
                "Not sent, covered by an earlier ignore rule or mark: "
                f"{ps.some_paths(here.withheld)}. To send one as it is now: "
                "git add <file>. To send all such files from now on: "
                f"{self.command} --send-unignored"
            )
        copy, there = self._fetched()
        if self._adopts_sent(there):
            here = ps.capture(self.repo, self.base())
        if there is not None and there.is_empty and self.base() is None:
            # A first start that was cut off leaves an empty copy behind.
            there = None
        if there is not None and there.commit not in (self.base(), here.commit):
            if here.commit == self.base() and copy.continues and not use_local:
                self.say(
                    "The VM holds work from an earlier session; taking it over first."
                )
                # When it cannot be taken over, the session goes on from it: a
                # merge left open there can be finished only there.
                self._take_over(here, there, copy)
                return
            if not use_local:
                raise ps.StateError(
                    f"{self._apart(here)}, so nothing was replaced. "
                    f"{self._kept_aside(here, there)}. "
                    f"Then start again with: {self.command} --use-local"
                )
            self.say(f"The VM's version is kept in {self._set_aside(there)}.")
        self._send(here, copy)

    def _adopts_sent(self, there: ps.State | None) -> bool:
        """Take the VM's state for the common one when a send arrived and its answer was lost."""
        sent = ps.kept(self.repo, self._ref("sent"))
        if there is None or there.commit != sent or sent == self.base():
            return False
        self._remember(there)
        return True

    def after_session(self) -> bool:
        """Bring the VM's work into the folder. Returns whether the folder now has it."""
        return self._reopened()._finish()

    def _finish(self) -> bool:
        copy, there = self._fetched()
        if there is None:
            self.say("The VM holds no copy of this project.")
            return True
        self._adopts_sent(there)
        here = self._captured()
        if there.commit in (here.commit, self.base()):
            self._remember(there if there.commit == here.commit else None)
            self.say("Nothing changed in the VM.")
            self._mention_left_behind(copy)
            return True
        if here.commit != self.base() or not copy.continues:
            self.say(
                f"{self._apart(here)}, so the folder was left as it is. "
                f"{self._kept_aside(here, there)}."
            )
            return False
        return self._take_over(here, there, copy)

    def undo(self) -> None:
        """Bring the folder back to the state before the last sync from the VM."""
        self._reopened()._go_back()

    def _go_back(self) -> None:
        saved = ps.kept(self.repo, self._ref("before"))
        reached = ps.kept(self.repo, self._ref("after"))
        if saved is None or reached is None:
            raise ps.StateError("there is no sync to undo in this project.")
        before, after = (ps.read_state(self.repo, c) for c in (saved, reached))
        if ps.unfinished_operation(self.repo) is not None:
            raise ps.StateError(
                "a git operation is not finished, so nothing was undone."
            )
        # Going back replaces the folder and its branch, so it is only possible
        # while both are exactly what the sync left.
        if ps.capture(self.repo, reached).commit != reached:
            raise ps.StateError(
                "the folder changed since the last sync from the VM, so nothing was "
                f"undone. The state before it is the commit {saved}."
            )
        if before.branch and before.branch != after.branch:
            held = ps.kept(self.repo, f"refs/heads/{before.branch}")
            if held != before.head:
                raise ps.StateError(
                    f"the branch {before.branch} has moved since, so nothing was undone."
                )
        # A private file is left as it is, so it is in nobody's way.
        blocked = ps.without_private(
            self.repo, ps.blocked_paths(self.repo, after, before)
        )
        if blocked:
            raise ps.StateError(f"files are in the way: {ps.some_paths(blocked)}")
        aside = self._set_aside(after)
        self._apply(after, before, replaces=True)
        if after.branch and after.branch != before.branch:
            # The sync moved or made this branch as well.
            old = ps.kept(self.repo, self._ref("moved"))
            ps.set_refs(self.repo, {f"refs/heads/{after.branch}": old})
        self.say(
            "The folder is back in the state before the last sync. The VM's version "
            f"is kept in {aside}."
        )

    def _fetched(self) -> tuple[Copy, ps.State | None]:
        """Ask for the VM's copy and take its new objects in, checked."""
        with tempfile.SpooledTemporaryFile(max_size=SPOOL_BYTES) as raw:
            base = self.base()
            self.guest.ask(f"hand-out {base or NO_BASE}", self.project.folder, raw)
            raw.seek(0)
            copy = _copy(read_answer(raw))
            if copy.commit is None:
                return copy, None
            # A state this side held before is complete here, whatever the VM sends.
            if copy.commit != base and not any(
                ps.once_kept(self.repo, self._ref(name), copy.commit)
                for name in ("base", "sent")
            ):
                with tempfile.TemporaryFile() as pack:
                    while chunk := raw.read(COPY_CHUNK):
                        pack.write(chunk)
                    pack.seek(0)
                    name = ps.read_pack(
                        self.repo, pack, copy.commit, untrusted_limit=MAX_PACK_BYTES
                    )
                ps.refuse_unsent(self.repo, name, copy.commit, base)
        there = ps.read_state(self.repo, copy.commit)
        ps.refuse_oversized(self.repo, there)
        return copy, there

    def _send(self, here: ps.State, copy: Copy) -> None:
        """Bring the VM's copy to the folder's state, with the ignore rules and the author."""
        # The VM holds what it just reported, so only the difference travels.
        shared = copy.commit
        if shared is not None and not ps.has_commit(self.repo, shared):
            shared = None
        request = {
            "want": here.commit,
            "expected": copy.commit,
            "ignore": _ignore_rules(self.repo),
            "author": _author(self.repo),
        }
        with tempfile.TemporaryFile() as source, tempfile.TemporaryFile() as raw:
            source.write((json.dumps(request) + "\n").encode())
            source.flush()
            ps.write_pack(self.repo, here.commit, shared, source)
            source.seek(0)
            ps.keep(self.repo, self._ref("sent"), here.commit)
            self.guest.give(self.project.folder, source, raw)
            raw.seek(0)
            if read_answer(raw).get("commit") != here.commit:
                raise ps.StateError("the VM did not confirm the project's state.")
        self._remember(here)
        for folder in ps.uncarried_folders(self.repo, here):
            self.say(f"Not carried, a repository of its own: {ps.clipped(folder)}")

    def _remember(self, state: ps.State | None) -> None:
        if state is not None:
            ps.keep(self.repo, self._ref("base"), state.commit)
            # Only a send without an answer is worth a look at the next start.
            ps.set_refs(self.repo, {self._ref("sent"): None})

    def _take_over(self, here: ps.State, there: ps.State, copy: Copy) -> bool:
        """Apply the VM's state to an unchanged folder, or keep it aside and say why."""
        self._describe(here, there)
        self._mention_left_behind(copy)
        reason = (
            "a git operation in the VM is not finished" if copy.unfinished else None
        )
        moves = there.branch and there.branch != here.branch
        old = ps.kept(self.repo, f"refs/heads/{there.branch}") if moves else None
        private: list[str] = []
        if reason is None:
            try:
                private = self._apply(here, there)
            except ps.StateError as exc:
                reason = str(exc).rstrip(".")
        if reason is not None:
            self.say(f"Not taken over: {reason}. {self._kept_aside(here, there)}.")
            return False
        reached = {
            "before": here.commit,
            "after": there.commit,
            "moved": old,
            "base": there.commit,
        }
        ps.set_refs(self.repo, {self._ref(name): to for name, to in reached.items()})
        if private:
            self.say(
                "Left as they are here, private files that differ in the VM: "
                f"{ps.some_paths(private)}"
            )
        if moves:
            self.say(
                f"The folder is on the branch {there.branch} now, before it was on "
                f"{here.branch or 'none'}."
            )
        self._settle(there)
        for folder in ps.uncarried_folders(self.repo, there):
            if folder not in ps.nested_with_content(self.repo, there):
                self.say(
                    f"Stays in the VM, a repository of its own: {ps.clipped(folder)}"
                )
        named = ps.uncarried_folders(self.repo, there)
        left = [f for f in ps.nested_with_content(self.repo, here) if f not in named]
        if left:
            self.say(
                "The folder has the VM's changes. Stays here, repositories of "
                f"their own that the VM removed: {ps.some_paths(left)}. "
                f"`{self.command} undo` works once they are moved away."
            )
            return True
        self.say(f"The folder has the VM's changes. To go back: {self.command} undo")
        return True

    def _apply(
        self, now: ps.State, target: ps.State, *, replaces: bool = False
    ) -> list[str]:
        """Apply a state to the folder, and keep what only the person's index holds."""
        if (now.head, now.branch) != (target.head, target.branch):
            staged = ps.staged_apart(self.repo, now)
            if staged is not None:
                name = self._numbered(STAGED_REFS, "staged", staged)
                self.say(f"What was staged is kept in {STAGED_REFS}/{name}.")
        # Kept first: after a cut-off run this names the state to return to.
        ps.keep(self.repo, self._ref("taking"), now.commit)
        return ps.apply(self.repo, now, target, replaces=replaces)

    def _settle(self, state: ps.State) -> None:
        """Tell the VM that this side has this state, so `delete` can name work that is missing."""
        with tempfile.TemporaryFile() as raw, contextlib.suppress(ps.StateError):
            self.guest.ask(f"settle {state.commit}", self.project.folder, raw)

    def _describe(self, here: ps.State, there: ps.State) -> None:
        """Show what the VM changed, the files that act by themselves first."""
        found = ps.changes(self.repo, here, there)
        count, commits = ps.commits_between(self.repo, here, there, SHOWN_COMMITS)
        self.say(f"From the VM: {count} new commits, {len(found)} changed files.")
        for line in commits:
            self.say(f"  commit {line}")
        risky = [c for c in found if acts_by_itself(c)]
        if risky:
            self.say("Read these first. A tool on this computer may run or obey them:")
            for change in risky:
                self.say(f"  {_shown(self.repo, change)}")
        quiet = [c for c in found if not acts_by_itself(c)]
        if risky and quiet:
            self.say("The other changes:")
        for change in quiet[:SHOWN_CHANGES]:
            self.say(f"  {_shown(self.repo, change)}")
        if len(quiet) > SHOWN_CHANGES:
            self.say(
                f"  and {len(quiet) - SHOWN_CHANGES} more files. All of them: "
                f"git diff --stat {here.commit[:12]} {there.commit[:12]}"
            )
        self._describe_hidden(here, there, found)

    def _describe_hidden(
        self, here: ps.State, there: ps.State, found: list[ps.Change]
    ) -> None:
        """Name what a look at the changed files would miss."""
        apart = ps.committed_apart(self.repo, here, there)
        if apart:
            first = [c.path for c in apart if acts_by_itself(c)]
            rest = [c.path for c in apart if not acts_by_itself(c)]
            self.say(
                "In the last commit and not in the folder. To read one: "
                f"git show {there.commit[:12]}^:<file>"
            )
            for text in (*map(ps.clipped, first), ps.some_paths(rest)):
                if text:
                    self.say(f"  {text}")
        arrived = {c.path for c in (*found, *apart) if c.is_added}
        ignored = sorted(ps.once_ignored(self.repo, arrived))
        if ignored:
            self.say(
                "An ignore rule covers these, and they came from the VM. While git "
                f"tracks one, its later content travels too: {ps.some_paths(ignored)}"
            )

    def _captured(self) -> ps.State:
        """Record the folder, and the ignore rules and private files it has now."""
        ps.record_private(self.repo)
        here = ps.capture(self.repo, self.base())
        ps.record_rules(self.repo, here)
        return here

    def agree_to_rules(self) -> None:
        """Send from now on what the present ignore rules let through."""
        ps.forget_rules(self.repo)

    def _mention_left_behind(self, copy: Copy) -> None:
        for reason in copy.left_out:
            self.say(f"Stays in the VM: {reason}")
        if copy.other_branches:
            self.say(
                "Other branches with commits of their own stay in the VM: "
                + ", ".join(copy.other_branches)
            )

    def _set_aside(self, state: ps.State) -> str:
        """Keep the VM's version, uncommitted work included, under a name no other version has."""
        # The captured commit has the VM's last commit as its parent, so one
        # name holds the history and the uncommitted files.
        prefix = self.project.aside
        name = self._numbered(prefix, state.branch or "detached", state.commit)
        return f"{prefix.removeprefix('refs/remotes/')}/{name}"

    def _apart(self, here: ps.State) -> str:
        """Say why neither side can simply take the other's state."""
        if here.commit == self.base():
            return "The VM's copy is older than the last sync, as after a return to a snapshot"
        return "The folder here and the VM's copy both changed since the last sync"

    def _kept_aside(self, here: ps.State, there: ps.State) -> str:
        """Keep the VM's version beside the folder, and say how to take it over."""
        name = self._set_aside(there)
        text = (
            f"The VM's version is kept in {name}. Compare with: git diff HEAD {name}. "
        )
        blocked = [
            *ps.turned_repositories(self.repo, here, there),
            *ps.blocked_paths(self.repo, here, there),
            *ps.lost_by_merge(self.repo, there),
        ]
        if blocked:
            return (
                f"{text}A merge would replace these files, or this disk cannot hold "
                f"them: {ps.some_paths(list(dict.fromkeys(blocked)))}. Move them out "
                f"of the folder or rename them in the VM, then run: {self.command} fetch"
            )
        return (
            f"{text}Once everything here is committed, take it over with: "
            f"git merge --squash {name}"
        )

    def _numbered(self, prefix: str, wanted: str, object_id: str) -> str:
        """Keep an object under the first free name, and return that name."""
        plain = re.sub(r"[^A-Za-z0-9._/+-]+", "-", wanted[:MAX_NAME]).strip("-./")
        if self.repo.try_git("check-ref-format", f"{prefix}/{plain}").returncode:
            plain = "branch"
        # A number behind a slash would stay below a name that is taken.
        flat = plain.replace("/", "-")
        taken = ps.names_below(self.repo, prefix)
        names = itertools.chain(
            [plain], (f"{flat}-{number}" for number in itertools.count(2))
        )
        for name in names:
            held = ps.kept(self.repo, f"{prefix}/{name}") if name in taken else None
            if held is None and ps.clashing_name(name, taken) is None:
                ps.keep(self.repo, f"{prefix}/{name}", object_id)
                return name
            if held == object_id:
                return name
        raise AssertionError("the numbers do not end")


def _author(repo: ps.Repository) -> dict[str, str]:
    """Read who commits in this project, so a commit made in the VM carries the same name."""
    asked = {
        key: repo.try_git("config", "--get", f"user.{key}") for key in ("name", "email")
    }
    return {
        key: found.stdout.decode("utf-8", "replace").strip()
        for key, found in asked.items()
        if found.returncode == 0
    }


def _ignore_rules(repo: ps.Repository) -> str:
    """Collect the ignore rules that live outside the project folder."""
    # Without them the VM would record files this side ignores, and those would
    # come back as new files.
    sources = [ps.personal_ignore_file(repo)]
    own = ps.common_dir(repo) / "info" / "exclude"
    if not own.is_symlink() and not own.parent.is_symlink():
        sources.append(own)
    texts = []
    for source in sources:
        try:
            texts.append(
                source.read_text("utf-8", "surrogateescape")[:MAX_IGNORE_BYTES]
            )
        except OSError:
            continue
    return "\n".join(texts)


def acts_by_itself(change: ps.Change) -> bool:
    """Tell whether a tool on this computer may run or obey the file without being asked."""
    path = PurePosixPath(change.path)
    if any(part.casefold() in SELF_RUNNING_FOLDERS for part in path.parts[:-1]):
        # Also a deleted one: a hook or workflow that is gone checks nothing.
        return True
    if change.is_deleted:
        return False
    return (
        change.new_mode in (ps.MODE_SYMLINK, ps.MODE_EXECUTABLE)
        or path.name.casefold() in SELF_RUNNING_NAMES
        or path.name.casefold().lstrip(".").split(".")[0] in SELF_RUNNING_STEMS
        or path.suffix.casefold() in SELF_RUNNING_SUFFIXES
        or SETTINGS_FILE.fullmatch(path.name.casefold()) is not None
    )


def _shown(repo: ps.Repository, change: ps.Change) -> str:
    """Write one changed file as a line for the terminal."""
    verb = (
        "deleted" if change.is_deleted else "new    " if change.is_added else "changed"
    )
    line = f"{verb} {ps.clipped(change.path)}"
    if change.new_mode == ps.MODE_SYMLINK:
        target = ps.link_target(repo, change)
        outside = target.startswith("/") or ".." in PurePosixPath(target).parts
        note = ", which may leave the project" if outside else ""
        line += f" -> {ps.clipped(target)} (a link{note})"
    return line
