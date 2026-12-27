"""The two machines a sync runs between: a folder on the Mac and a session account's home."""

import json
import os
import pathlib
import subprocess
import sys
import tempfile

import project_state as ps
import project_sync as sync

TOOL = pathlib.Path(__file__).resolve().parent.parent
MACHINE = "claude-vm"
AUTHOR = {
    "GIT_AUTHOR_NAME": "A Person",
    "GIT_AUTHOR_EMAIL": "person@example.com",
    "GIT_COMMITTER_NAME": "A Person",
    "GIT_COMMITTER_EMAIL": "person@example.com",
}


def git(folder, *args, stdin=None, **env) -> str:
    """Run git as the person or the session would, without the developer's own settings."""
    clean = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    clean.update(AUTHOR, GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1", **env)
    done = subprocess.run(
        ["git", "-C", str(folder), *args],
        input=stdin,
        capture_output=True,
        check=True,
        env=clean,
    )
    return done.stdout.decode().strip()


def write(folder, path, text="content\n"):
    target = folder / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text)
    return target


def a_repository(folder) -> pathlib.Path:
    """Create a project with one commit holding README.md and an ignore rule."""
    folder.mkdir(parents=True)
    git(folder, "init", "-q", "-b", "main")
    write(folder, "README.md", "first\n")
    write(folder, ".gitignore", "*.secret\nbuild/\n")
    commit(folder, "first commit")
    return folder


def commit(folder, message) -> str:
    git(folder, "add", "-A")
    git(folder, "commit", "-q", "-m", message)
    return git(folder, "rev-parse", "HEAD")


class LocalGuest:
    """The VM's side, run as a child process over a home folder of its own."""

    def __init__(self, home):
        self.home = home
        home.mkdir()

    def run(self, args, source, out):
        env = {"HOME": str(self.home), "PATH": os.environ["PATH"]}
        env["PYTHONPATH"] = str(TOOL)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        done = subprocess.run(
            [sys.executable, str(TOOL / "guest" / "project_copy.py"), *args],
            stdin=source,
            stdout=out,
            stderr=subprocess.PIPE,
            env=env,
            check=False,
        )
        if done.returncode:
            raise ps.StateError(done.stderr.decode().strip())

    def ask(self, verb, folder, out):
        self.run([*verb.split(), folder], subprocess.DEVNULL, out)

    def give(self, folder, source, out):
        self.run(["take-in", folder], source, out)


class HostileGuest:
    """A VM that answers with a repository of the attacker's making."""

    def __init__(self, repo, commit_id, *, noise=b"", only=(), **fields):
        # Only names the objects to send when the pack must lack some.
        self.only = only
        self.repo, self.commit, self.noise, self.fields = repo, commit_id, noise, fields

    def ask(self, _verb, _folder, out):
        answer = {
            "exists": True,
            "continues": True,
            "commit": self.commit,
            **self.fields,
        }
        out.write(self.noise + sync.MARK + json.dumps(answer).encode() + b"\n")
        revs = [] if self.only else ["--revs"]
        done = subprocess.run(
            ["git", "-C", str(self.repo), "pack-objects", *revs, "--stdout", "-q"],
            input="".join(f"{o}\n" for o in self.only or [self.commit]).encode(),
            capture_output=True,
            check=False,
        )
        out.write(done.stdout)

    def give(self, _folder, _source, _out):
        raise AssertionError("nothing is sent to a hostile VM here")


def forged_state(repo, entries, *, parent=None, message=None) -> str:
    """Record a state over a tree git itself would refuse to build, and return its commit."""
    raw = b"".join(
        f"{mode} {name}\0".encode() + bytes.fromhex(object_id)
        for mode, name, object_id in entries
    )
    tree = git(
        repo, "hash-object", "-t", "tree", "-w", "--literally", "--stdin", stdin=raw
    )
    text = message or ps._state_text(tree, parent, "main")
    return git(
        repo, "hash-object", "-t", "commit", "-w", "--literally", "--stdin", stdin=text
    )


def blob(repo, text) -> str:
    return git(repo, "hash-object", "-w", "--stdin", stdin=text.encode())


def snapshot_of(folder) -> dict[str, str]:
    """Read every file of a folder outside its git data."""
    return {
        path.relative_to(folder).as_posix(): str(path.readlink())
        if path.is_symlink()
        else path.read_text()
        for path in sorted(folder.rglob("*"))
        if ".git" not in path.relative_to(folder).parts
        and (path.is_symlink() or path.is_file())
    }


class Machines:
    """A Mac folder and a VM, before their first sync, gone when the test ends."""

    def __init__(self, test):
        scratch = tempfile.TemporaryDirectory()
        test.addCleanup(scratch.cleanup)
        self.root = pathlib.Path(scratch.name).resolve()
        self.mac = a_repository(self.root / "mac" / "my project")
        self.guest = LocalGuest(self.root / "home")
        self.said = []
        self.sync = self.a_sync(self.guest)
        self.vm = self.root / "home" / "work" / self.sync.project.folder

    def a_sync(self, guest):
        return sync.Sync(sync.open_project(self.mac, MACHINE), guest, self.said.append)

    def heard(self) -> str:
        return "\n".join(self.said)


class HostileMachines(Machines):
    """A Mac folder with an earlier sync, and a VM under someone else's control."""

    def __init__(self, test):
        super().__init__(test)
        self.test = test
        here = ps.capture(self.sync.repo)
        ps.keep(self.sync.repo, f"{self.sync.project.refs}/base", here.commit)
        self.evil = a_repository(self.root / "evil")
        git(self.evil, "fetch", "-q", str(self.mac), "main")
        self.head = git(self.mac, "rev-parse", "HEAD")
        self.before = snapshot_of(self.mac)

    def fetch(self, commit_id, **fields):
        self.a_sync(HostileGuest(self.evil, commit_id, **fields)).after_session()

    def assert_untouched(self):
        self.test.assertEqual(snapshot_of(self.mac), self.before)
        self.test.assertEqual(git(self.mac, "rev-parse", "main"), self.head)
