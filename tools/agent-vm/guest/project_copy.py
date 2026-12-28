#!/usr/bin/env python3
"""Hold the VM's copy of a project: report its state, hand it out, and take a new one in.

Runs as the session account. The local side, the computer the person works on, opens every connection and checks every answer.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from dataclasses import replace
from pathlib import Path
from typing import IO

import project_state as ps

MARK = "claude-vm-answer "
MAX_REQUEST_BYTES = 1 << 20
FOLDER_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,80}")
BASE_REF = "refs/claude-vm/base"
WORK = "work"
# Branches whose commits the local side does not have, under a name of their own.
KEPT = "vm-kept"
USAGE = (
    "usage: project_copy.py hand-out <commit>|none <folder> | take-in <folder>"
    " | settle <commit> <folder>"
    " | overview | take-settings"
)


def _folder(name: str) -> Path:
    """Return a project's folder below the work folder, refusing any other path."""
    if FOLDER_NAME.fullmatch(name) is None:
        raise ps.StateError("the project's folder name is not valid.")
    return Path.home() / WORK / name


def _open(name: str) -> ps.Repository | None:
    """Open a project's copy, or None before its first arrival."""
    folder = _folder(name)
    if not (folder / ".git").exists():
        if folder.is_dir() and any(folder.iterdir()):
            raise ps.StateError(
                f"{folder} in the VM holds files and no .git, so it was left alone."
            )
        return None
    try:
        return replace(ps.open_repository(folder), is_copy=True)
    except ps.StateError as exc:
        raise ps.StateError(f"{folder} in the VM: {exc}") from exc


def _captured(repo: ps.Repository) -> ps.State:
    """Record the copy; files the local side sent stay in it whatever is ignored now."""
    return ps.capture(repo, ps.kept(repo, BASE_REF))


def _report(repo: ps.Repository) -> tuple[ps.State, dict[str, object]]:
    """Capture the copy and describe it."""
    state = _captured(repo)
    # The local side may ask for the pack in a later call, so git must keep the commit.
    ps.keep(repo, "refs/claude-vm/captured", state.commit)
    return state, {
        "exists": True,
        "commit": state.commit,
        "unfinished": ps.unfinished_operation(repo),
        "other_branches": ps.other_branches(repo, state),
        "left_out": _staying(repo, state),
    }


def _staying(repo: ps.Repository, state: ps.State) -> list[str]:
    """Name what no sync carries to the local side, beside other branches."""
    tags = ps.names_below(repo, "refs/tags")
    nested = ps.nested_with_content(repo, state)
    return [
        *(f"git cannot read it: {reason}" for reason in state.left_out),
        *(["stashed changes"] if ps.kept(repo, "refs/stash") else []),
        *([f"the tags {ps.some_paths(tags)}"] if tags else []),
        *([f"the content of {ps.some_paths(nested)}"] if nested else []),
    ]


def _answer(answer: dict[str, object], out: IO[bytes]) -> None:
    out.write((MARK + json.dumps(answer) + "\n").encode())
    out.flush()


def hand_out(name: str, base: str, out: IO[bytes]) -> None:
    """Describe the copy and append everything the state the local side names lacks."""
    repo = _open(name)
    if repo is None:
        _answer({"exists": False}, out)
        return
    held = ps.is_object_id(base) and ps.has_commit(repo, base)
    if held:
        # The local side's word counts: the message that settled this state may be lost.
        _settled(repo, base)
    state, answer = _report(repo)
    _answer({**answer, "continues": held}, out)
    if state.commit != base:
        ps.write_pack(repo, state.commit, base if held else None, out)


def settle(name: str, commit: str, out: IO[bytes]) -> None:
    """Record that the local side holds a state this copy handed out."""
    repo = _open(name)
    if repo is None or not ps.is_object_id(commit) or not ps.has_commit(repo, commit):
        raise ps.StateError("the VM holds no such state.")
    _settled(repo, commit)
    _answer({"commit": commit}, out)


def _settled(repo: ps.Repository, commit: str) -> None:
    """Record what the local side holds: the state, and the history of its branch."""
    ps.keep(repo, BASE_REF, commit)
    ps.remember_head(repo, ps.read_state(repo, commit))


def _is_held(repo: ps.Repository) -> bool:
    """Tell whether the local side has everything a copy holds."""
    state = _captured(repo)
    return (
        state.commit == ps.kept(repo, BASE_REF)
        and not _staying(repo, state)
        and ps.unfinished_operation(repo) is None
        and not ps.other_branches(repo, state)
    )


def overview(out: IO[bytes]) -> None:
    """Name every folder below the work folder and whether the local side has its content."""
    work = Path.home() / WORK
    found = []
    for folder in sorted(work.iterdir()) if work.is_dir() else []:
        try:
            repo = _open(folder.name)
            held = repo is not None and _is_held(repo)
        except ps.StateError:
            held = False
        found.append({"name": folder.name, "held": held})
    _answer({"projects": found}, out)


def _request(source: IO[bytes]) -> dict[str, object]:
    """Read the request line that precedes the pack."""
    # Unbuffered: a byte read past the line would be missing from the pack.
    line = source.readline(MAX_REQUEST_BYTES)
    request = json.loads(line)
    if not isinstance(request, dict):
        raise ps.StateError("the request is not an object.")
    return request


def _create(folder: Path) -> ps.Repository:
    folder.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["git", "-C", str(folder), "init", "--quiet", "--initial-branch=main"],
        check=True,
        env={**os.environ, "GIT_CONFIG_NOSYSTEM": "1"},
    )
    return replace(ps.open_repository(folder), is_copy=True)


def _nested(name: str, other: str) -> bool:
    """Tell whether git cannot hold both branches, one being a folder of the other."""
    return name.startswith(f"{other}/") or other.startswith(f"{name}/")


def _keep_other_branches(repo: ps.Repository, now: ps.State, target: ps.State) -> None:
    """Keep the commits of each branch the local side's branch replaces or stands in the way of."""
    for branch in ps.other_branches(repo, target, own_too=True):
        replaced = branch == target.branch and branch != now.branch
        if replaced or _nested(branch, target.branch):
            commit = str(ps.kept(repo, f"refs/heads/{branch}"))
            # The commit's own ID in the name: only itself can have taken it.
            name = f"{KEPT}-{branch.replace('/', '-')}-{commit[:12]}"
            ps.keep(repo, f"refs/heads/{name}", commit)


def _clear_the_way(repo: ps.Repository, now: ps.State, target: ps.State) -> bool:
    """Remove the branches git cannot hold beside the local side's. Returns whether one was checked out."""
    clashing = [
        name
        for name in ps.names_below(repo, "refs/heads")
        if target.branch and _nested(name, target.branch)
    ]
    left = now.branch in clashing and now.head is not None
    if left:
        repo.git("update-ref", "--no-deref", "HEAD", str(now.head))
    for name in clashing:
        repo.git("update-ref", "-d", f"refs/heads/{name}")
    return left


def _end_operations(repo: ps.Repository) -> None:
    """Forget a merge or rebase of the replaced version, so no later commit continues it."""
    for name in (*ps.UNFINISHED, "MERGE_MSG", "MERGE_MODE", "AUTO_MERGE", "sequencer"):
        path = repo.git_dir / name
        if path.is_dir() and not path.is_symlink():
            shutil.rmtree(path)
        else:
            path.unlink(missing_ok=True)
    if repo.git("ls-files", "--unmerged"):
        # The index of a branch that did not move still holds the conflict.
        repo.git("read-tree", "--reset", "HEAD")


def _take_rules(repo: ps.Repository, request: dict[str, object]) -> None:
    """Take over the ignore rules outside the project, and who commits."""
    rules = repo.git_dir / "info" / "exclude"
    rules.parent.mkdir(exist_ok=True)
    rules.write_text(str(request.get("ignore", "")), "utf-8", "surrogateescape")
    author = request.get("author")
    for key, value in author.items() if isinstance(author, dict) else ():
        repo.git("config", f"user.{key}", str(value))


def take_in(name: str, source: IO[bytes], out: IO[bytes]) -> None:
    """Bring the copy to the state the local side sends, if the copy is still the one the local side knows."""
    request = _request(source)
    want, expected = request.get("want"), request.get("expected")
    if not ps.is_object_id(want):
        raise ps.StateError("the request names no state.")
    folder = _folder(name)
    repo = _open(name) or _create(folder)
    now = _captured(repo)
    # Work the local side has not seen is never replaced: the request names the state
    # it saved, and any other state ends the call.
    if expected is not None and now.commit != expected:
        raise ps.StateError("the VM's copy changed in the meantime, so it was kept.")
    if expected is None and now.head is not None:
        raise ps.StateError("the VM already holds a project of this name.")
    ps.read_pack(repo, source, str(want), untrusted_limit=None)
    target = ps.read_state(repo, str(want))
    _keep_other_branches(repo, now, target)
    if _clear_the_way(repo, now, target):
        now = _captured(repo)
    if now.commit != want:
        ps.apply(repo, now, target, replaces=True)
        _end_operations(repo)
    _take_rules(repo, request)
    _settled(repo, str(want))
    _answer({"commit": str(want)}, out)


def take_settings(source: IO[bytes]) -> None:
    """Unpack the person's own Claude settings into the session account's home."""
    home = Path.home() / ".claude"
    home.mkdir(mode=0o700, exist_ok=True)
    with tempfile.TemporaryFile() as spool:
        while chunk := source.read(1 << 20):
            spool.write(chunk)
        spool.seek(0)
        with tarfile.open(fileobj=spool) as archive:
            archive.extractall(home, filter="data")
    chosen = home / "claude-vm-settings.json"
    settings = home / "settings.json"
    try:
        held = json.loads(settings.read_text("utf-8")) if settings.exists() else {}
    except (ValueError, RecursionError) as exc:
        raise ps.StateError(f"{settings} in the VM is no valid JSON: {exc}") from exc
    if not isinstance(held, dict):
        raise ps.StateError(f"{settings} in the VM holds no JSON object.")
    held.update(json.loads(chosen.read_text("utf-8")))
    settings.write_text(json.dumps(held, indent=2) + "\n", encoding="utf-8")
    chosen.unlink()


def main(argv: list[str]) -> int:
    """Run one verb and report a refusal as one line."""
    out = sys.stdout.buffer
    source = os.fdopen(0, "rb", buffering=0, closefd=False)
    try:
        match argv:
            case ["hand-out", base, name]:
                hand_out(name, base, out)
            case ["settle", commit, name]:
                settle(name, commit, out)
            case ["overview"]:
                overview(out)
            case ["take-in", name]:
                take_in(name, source, out)
            case ["take-settings"]:
                take_settings(source)
            case _:
                print(USAGE, file=sys.stderr)
                return 2
    except (ps.StateError, OSError, ValueError, subprocess.SubprocessError) as exc:
        print(f"claude-vm: {ps.printable(str(exc))}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
