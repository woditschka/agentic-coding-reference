"""A scratch repository behind the push gate, for the suites of the push and of the releases.

It holds the real hook and the real push script beside a stand-in battery, so
both run unchanged. The stand-in records every run outside the repository and
takes its behavior from marker files there.
"""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from _loader import ROOT

REPO = ROOT.parent
HOOK = ".githooks/pre-push"
PUSH = "scripts/push.sh"
BATTERY = "harness/verify-harness.py"
BRANCH = "main"
RECORD = ".scratch/battery-pass"

STAND_IN_BATTERY = """#!/usr/bin/env python3
import subprocess
import sys
from pathlib import Path

control = Path({control!r})
with (control / "runs").open("a") as runs:
    runs.write(" ".join(sys.argv[1:]) + "\\n")
if (control / "leave-a-file").exists():
    Path("left-by-the-battery").write_text("x")
if (control / "commit").exists():
    Path("made-by-the-battery").write_text("x")
    subprocess.run(["git", "add", "-A"], check=True)
    subprocess.run(["git", "commit", "-q", "-m", "made by the battery"], check=True)
if (control / "retag").exists():
    name = (control / "retag").read_text()
    subprocess.run(
        ["git", "tag", "-f", "-a", name, "-m", "made by the battery"], check=True
    )
sys.exit(1 if (control / "fail").exists() else 0)
"""


# A git that moves HEAD when the push script asks the remote what it holds,
# as a second terminal does while the script works.
GIT_THAT_MOVES_HEAD = """#!/bin/sh
case "$1" in
  ls-remote) {git} reset -q --hard {commit} ;;
esac
exec {git} "$@"
"""


def _git_env() -> dict[str, str]:
    # The battery can run under a real push, whose GIT_* variables would point
    # every git call below at the pushing repository.
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(
        GIT_CONFIG_GLOBAL=os.devnull,
        GIT_CONFIG_NOSYSTEM="1",
        GIT_AUTHOR_NAME="t",
        GIT_AUTHOR_EMAIL="t@example.invalid",
        GIT_COMMITTER_NAME="t",
        GIT_COMMITTER_EMAIL="t@example.invalid",
    )
    return env


def succeeded(
    done: subprocess.CompletedProcess[str],
) -> subprocess.CompletedProcess[str]:
    """Return a run that exited with zero; any other raises with what it printed as its error."""
    if done.returncode != 0:
        raise AssertionError(f"{done.args} exited {done.returncode}: {done.stderr}")
    return done


class Checkout:
    """A repository with a remote, and the steps a maintainer takes in it.

    `control` is the folder of the marker files, outside the repository.
    """

    def __init__(self, top: Path) -> None:
        self.work = top / "work"
        self.remote = top / "remote.git"
        self.control = top / "control"
        self.env = _git_env()

    def git(self, *args: str, cwd: Path | None = None) -> str:
        """Return what git printed; a git that fails raises."""
        return succeeded(self._run("git", *args, cwd=cwd)).stdout.strip()

    def try_git(self, *args: str) -> subprocess.CompletedProcess[str]:
        """Return the answer of a git call that may fail."""
        return self._run("git", *args)

    def run_script(
        self, script: str, *args: str, interpreter: str = "sh"
    ) -> subprocess.CompletedProcess[str]:
        return self._run(interpreter, script, *args)

    def write(self, path: str, text: str) -> None:
        target = self.work / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)

    def copy_from_the_reference(self, *paths: str) -> None:
        for path in paths:
            target = self.work / path
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(REPO / path, target)

    def commit(self, name: str, *options: str) -> None:
        """Commit everything, with a new file of the given name."""
        self.write(name, name)
        self.git("add", "-A")
        self.git("commit", "-q", *options, "-m", name)

    def tag(self, name: str) -> None:
        self.git("tag", "-a", name, "-m", name)

    def push(self, *args: str) -> subprocess.CompletedProcess[str]:
        # The test process has no terminal, so --yes stands in for the answer.
        return self.run_script(PUSH, *args)

    def retag_during_the_battery(self, name: str) -> None:
        """Have the battery write the tag again, as another object."""
        (self.control / "retag").write_text(name)

    def move_head_during_the_evaluation(self, commit: str) -> None:
        """Have HEAD move to the commit once the push script has read it."""
        git = shutil.which("git")
        if git is None:
            raise AssertionError("git is not on the PATH")
        shim = self.control / "bin" / "git"
        shim.parent.mkdir()
        shim.write_text(GIT_THAT_MOVES_HEAD.format(git=git, commit=commit))
        shim.chmod(0o755)
        self.env["PATH"] = f"{shim.parent}{os.pathsep}{self.env['PATH']}"

    def battery_runs(self) -> list[str]:
        runs = self.control / "runs"
        return runs.read_text().splitlines() if runs.exists() else []

    def pushed_commit(self) -> str:
        return self.pushed_ref(f"refs/heads/{BRANCH}")

    def pushed_tag(self, name: str) -> str:
        return self.pushed_ref(f"refs/tags/{name}")

    def pushed_ref(self, ref: str) -> str:
        """Return the commit a ref of the remote names, or an empty text."""
        done = self._run("git", "rev-parse", "--verify", "-q", ref, cwd=self.remote)
        return done.stdout.strip()

    def _run(
        self, *argv: str, cwd: Path | None = None
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            argv,
            cwd=cwd or self.work,
            env=self.env,
            # A battery run from a terminal would otherwise hand the script
            # that terminal, and its question would wait for an answer.
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            check=False,
        )


def a_gated_checkout(test: unittest.TestCase) -> Checkout:
    """Return a checkout with one commit, which the remote does not have yet."""
    top = Path(tempfile.mkdtemp())
    test.addCleanup(shutil.rmtree, top, ignore_errors=True)
    checkout = Checkout(top)
    checkout.control.mkdir()
    for options, folder in (((), checkout.work), (("--bare",), checkout.remote)):
        checkout.git("init", "-q", *options, "-b", BRANCH, str(folder), cwd=top)
    checkout.copy_from_the_reference(HOOK, PUSH)
    battery = checkout.work / BATTERY
    checkout.write(BATTERY, STAND_IN_BATTERY.format(control=str(checkout.control)))
    battery.chmod(0o755)
    checkout.write(".gitignore", f"/{RECORD}\n")
    checkout.git("config", "core.hooksPath", ".githooks")
    checkout.git("remote", "add", "origin", str(checkout.remote))
    checkout.commit("first")
    return checkout
