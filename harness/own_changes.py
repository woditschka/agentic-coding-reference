#!/usr/bin/env python3
"""List the engine and hook files a project changed since the release it was installed from.

    own_changes.py <stack> <target-dir> [--into <dir>]

A copy-channel project may change the engines and keep them as its own. An
upgrade replaces them, so the project's changes are read first: the rules
file names the installed release by its date, the tag of that date holds the
files as they were installed, and every engine or hook file that differs is
listed. Where several releases carry the date, the one the project differs
least from is the baseline: by the files that differ, then by the lines that
differ in them, then the newest. The report names the releases and says when
the project differs alike from more than one. With --into, the installed
form of each listed file is written under the named directory, which must be
new or empty, for a diff beside the project's file. Reads the reference's own git history and the target; writes
nothing but that directory. Stdlib only.
"""

import difflib
import functools
import io
import os
import subprocess
import sys
import tarfile
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import write_guard  # noqa: E402
from registry import (  # noqa: E402
    ENGINE_DIR,
    FAILURE_EXIT,
    HOOK_DIRS,
    STACKS,
    USAGE_EXIT,
    load_module,
    logical_abspath,
)
from upgrade_floor import installed_date, rules_file  # noqa: E402

USAGE = "usage: own_changes.py <stack> <target-dir> [--into <dir>]"
PLAIN_ARGS = 3
INTO_ARGS = 5
INTO_FLAG = "--into"
# Git reads these paths from this directory, wherever the checkout keeps it.
LAYERS = ("core", "stacks/{stack}")
ENGINES = f"{ENGINE_DIR}/"
# Up to v0.6.0 the engines sat directly under scripts/, and every file a
# release layer holds there is the harness's.
EARLIER_ENGINES = "scripts/"
HOOKS = tuple(HOOK_DIRS.values())
CHANGED = "changed"
MISSING = "missing"


class OwnChangesError(Exception):
    """A baseline that cannot be read; the message says what to do instead."""


@dataclass(frozen=True)
class Baseline:
    """The release a project was installed from, and its engine and hook files by project path."""

    release: str
    date: str
    files: dict[str, bytes]
    # The directory that release kept its engines in.
    engines: str = ENGINES


@functools.cache
def _git_environment() -> dict[str, str]:
    # The engines' canonical environment: a GIT_DIR left by a commit hook
    # would have git read another repository than this clone.
    script = HERE / "core" / ENGINE_DIR / "gitcall.py"
    gitcall = load_module("harness_gitcall", script)
    if gitcall is None:
        raise OwnChangesError(
            f"{script} could not be loaded, so nothing was compared. Restore "
            "the file in the clone of the reference, then run it again."
        )
    environment: dict[str, str] = gitcall.git_environment(os.environ)
    return environment


def _git(*argv: str) -> bytes:
    result = subprocess.run(
        ["git", "-C", str(HERE), *argv],
        capture_output=True,
        check=False,
        env=_git_environment(),
    )
    if result.returncode != 0:
        detail = result.stderr.decode("utf-8", "replace").strip()
        raise OwnChangesError(
            f"git {argv[0]} failed in the clone of the reference ({detail}), "
            "so nothing was compared. Resolve what git names, then run it again."
        )
    return result.stdout


def _tags(pattern: str) -> list[str]:
    return _git("tag", "--list", pattern, "--sort=-version:refname").decode().split()


def _version_key(tag: str) -> tuple[int, ...]:
    digits = tag.removeprefix("cp-").removeprefix("v").split(".")
    return tuple(int(part) if part.isdigit() else 0 for part in digits)


def _dated(pattern: str) -> Iterator[tuple[str, str]]:
    # Each tag of the pattern with the date it stamps, newest first, read as
    # the caller asks for the next one.
    for tag in _tags(pattern):
        try:
            yield tag, _git("show", f"{tag}:./VERSION-DATE").decode().strip()
        except OwnChangesError:
            continue


def tags_carrying(
    date: str, listings: Iterable[Iterable[tuple[str, str]]]
) -> list[str]:
    """Return the tags stamped with the date, newest first, from listings of (tag, date) that run newest first.

    Two tags that name one release count once, under the tag of the earlier
    listing. A listing is read no further than the first tag older than the
    date.
    """
    found: dict[tuple[int, ...], str] = {}
    for listing in listings:
        matched = False
        for tag, stamped in listing:
            if stamped == date:
                matched = True
                found.setdefault(_version_key(tag), tag)
            elif matched:
                # A release date never precedes the date of an earlier release.
                break
    return [found[key] for key in sorted(found, reverse=True)]


def releases_of(date: str) -> list[str]:
    """Return every release tag stamped with the date, newest first, and raise when no tag carries it."""
    # The branch `agent-team` carries its releases under tags of its own; a
    # clone that holds both names of one release counts it once.
    found = tags_carrying(date, (_dated(pattern) for pattern in ("v*", "cp-v*")))
    if not found:
        raise OwnChangesError(
            f"no release tag in this reference carries the date {date}, so the "
            "installed release is unknown. Fetch the tags with git fetch --tags, "
            "which in a clone of the branch agent-team also downloads the "
            "reference's history. Or compare the project's scripts/agent-team/ "
            "with a release by hand."
        )
    return found


def baselines_of(stack: str, date: str) -> list[Baseline]:
    """Read the baseline of each release with the given date, newest first."""
    return [_baseline_at(stack, release, date) for release in releases_of(date)]


def _distance(target: Path, baseline: Baseline) -> tuple[int, int]:
    # How far a project is from a release: the files that differ, then the
    # lines that differ in them. A file the project lacks counts every line.
    found = differences(target, baseline)
    lines = 0
    for kind, rel in found:
        theirs = baseline.files[rel].splitlines()
        mine = (target / rel).read_bytes().splitlines() if kind == CHANGED else []
        # autojunk off: a long file must not have its common lines dropped.
        matcher = difflib.SequenceMatcher(None, theirs, mine, autojunk=False)
        lines += sum(
            (their_end - their_start) + (my_end - my_start)
            for tag, their_start, their_end, my_start, my_end in matcher.get_opcodes()
            if tag != "equal"
        )
    return len(found), lines


def nearest(target: Path, baselines: list[Baseline]) -> tuple[Baseline, bool]:
    """Return the baseline the project differs least from, the newest of equals, and whether a second is as near."""
    # The rules file names a date, and two releases cut on one day share it.
    # A file the project edited differs from both; its lines tell them apart.
    distances = [_distance(target, baseline) for baseline in baselines]
    least = min(distances)
    return baselines[distances.index(least)], distances.count(least) > 1


def _baseline_at(stack: str, release: str, date: str) -> Baseline:
    # The engine and hook files of one release, the stack layer over core.
    layers = tuple(layer.format(stack=stack) for layer in LAYERS)
    present = [
        layer
        for layer in layers
        if _git("ls-tree", "-d", "--name-only", release, "--", layer).strip()
    ]
    held: dict[str, bytes] = {}
    if present:
        archive = _git("archive", "--format=tar", release, "--", *present)
        with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
            # Core first, the stack layer last, as the installer copies them.
            for layer in present:
                for member in tar.getmembers():
                    rel = member.name.removeprefix(f"{layer}/")
                    if not member.isfile() or rel == member.name:
                        continue
                    if not rel.startswith((EARLIER_ENGINES, *HOOKS)):
                        continue
                    handle = tar.extractfile(member)
                    if handle is not None:
                        held[rel] = handle.read()
    engines = (
        ENGINES if any(rel.startswith(ENGINES) for rel in held) else EARLIER_ENGINES
    )
    files = {
        rel: data for rel, data in held.items() if rel.startswith((engines, *HOOKS))
    }
    if not any(rel.startswith(engines) for rel in files):
        raise OwnChangesError(
            f"{release} holds no engine file, because its layout is older "
            "than this comparison reads. Compare the project's "
            "scripts/agent-team/ with that release by hand."
        )
    return Baseline(release, date, files, engines)


def differences(target: Path, baseline: Baseline) -> list[tuple[str, str]]:
    """Return each baseline file the project changed or no longer holds, with which of the two."""
    # A hook folder the project does not hold is a tool it never installed.
    absent = tuple(hooks for hooks in HOOKS if not (target / hooks).is_dir())
    found: list[tuple[str, str]] = []
    for rel in sorted(baseline.files):
        if rel.startswith(absent):
            continue
        path = target / rel
        if not path.is_file():
            # A project that ignores its suites holds none in a fresh clone.
            if not _is_suite(rel, baseline.engines):
                found.append((MISSING, rel))
            continue
        if path.read_bytes() != baseline.files[rel]:
            found.append((CHANGED, rel))
    return found


def _is_suite(rel: str, engines: str) -> bool:
    return rel.startswith(f"{engines}tests/") or Path(rel).name.startswith("test_")


def write_baseline(into: Path, baseline: Baseline, rels: list[str]) -> None:
    """Write the installed form of the named files under a new or empty directory."""
    if into.exists() and (not into.is_dir() or any(into.iterdir())):
        raise OwnChangesError(
            f"{into} exists and is not an empty directory, so nothing was "
            "written. Name a new or an empty directory."
        )
    with write_guard.write_scope(into):
        for rel in rels:
            dest = into / rel
            write_guard.mkdir(dest.parent, parents=True, exist_ok=True)
            # Every engine and hook file is UTF-8 text.
            write_guard.write_text(dest, baseline.files[rel].decode("utf-8"))


def report(target: Path, stack: str, into: Path | None) -> int:
    """Print the project's own changes and return the exit code."""
    rules = rules_file(target)
    date = installed_date(rules) if rules is not None else None
    if date is None:
        raise OwnChangesError(
            f"{target} carries no release date in its rules file, so the "
            "installed release is unknown. Compare the project's "
            "scripts/agent-team/ with a release by hand."
        )
    baselines = baselines_of(stack, date.isoformat())
    baseline, alike = nearest(target, baselines)
    found = differences(target, baseline)
    print(f"baseline: {baseline.release} ({baseline.date})")
    if len(baselines) > 1:
        chosen = (
            f"the project differs alike from more than one, and the newest "
            f"of those, {baseline.release}, is the baseline"
            if alike
            else f"{baseline.release} differs least from the project and is "
            "the baseline"
        )
        print(
            f"note: {' and '.join(held.release for held in baselines)} carry "
            f"the date {baseline.date}; {chosen}"
        )
    # The rules file names a date, not a commit.
    print(
        f"note: an install from a commit after {baseline.release} also lists "
        "what the harness changed up to that commit"
    )
    print(f"--- own changes: {len(found)} file(s) differ from {baseline.release} ---")
    for kind, rel in found:
        print(f"{kind} {rel}")
    print("--- end own changes ---")
    changed = [rel for kind, rel in found if kind == CHANGED]
    if into is not None and changed:
        write_baseline(into, baseline, changed)
        print(f"installed form of {len(changed)} changed file(s) written under {into}")
    return 0


def main(argv: list[str]) -> int:
    """Run the comparison from the command line and return the exit code."""
    with_into = len(argv) == INTO_ARGS and argv[3] == INTO_FLAG
    if (len(argv) != PLAIN_ARGS and not with_into) or argv[1] not in STACKS:
        print(USAGE, file=sys.stderr)
        return USAGE_EXIT
    target = logical_abspath(argv[2])
    if not target.is_dir():
        print(
            f"own-changes: the folder {target} does not exist, so nothing was "
            "compared. Run it again with the project's folder.",
            file=sys.stderr,
        )
        return FAILURE_EXIT
    try:
        return report(target, argv[1], Path(argv[4]) if with_into else None)
    except OwnChangesError as exc:
        print(f"own-changes: {exc}", file=sys.stderr)
        return FAILURE_EXIT


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
