"""The world the harness-stats suites share: a home whose Claude Code folder holds one session."""

import json
import os
import pathlib
import shutil
import subprocess
import tempfile
import unittest
from typing import Any

import accounting

STATS_DIR = pathlib.Path(__file__).resolve().parent.parent
TIMEOUT_S = 60
SOME_SESSION_ID = "11111111-2222-3333-4444-555555555555"
SOME_REQUEST = "req-some"


def a_folder(test: unittest.TestCase) -> pathlib.Path:
    """Return an empty folder by its physical path; it is removed after the test."""
    tmp = tempfile.TemporaryDirectory()
    test.addCleanup(tmp.cleanup)
    return pathlib.Path(tmp.name).resolve()


def an_assistant_record(
    request: str | None = SOME_REQUEST, *, tools: int = 0, **usage: int
) -> dict[str, Any]:
    """Return one assistant record of a transcript, as Claude Code writes it per content block."""
    record: dict[str, Any] = {
        "type": "assistant",
        "timestamp": "2026-01-01T00:00:00Z",
        "message": {
            "usage": usage,
            "content": [{"type": "tool_use", "name": "Read"}] * tools,
        },
    }
    if request is not None:
        record["requestId"] = request
    return record


class Session:
    """One session of a project: its transcript, and the two scripts run on it."""

    def __init__(self, home: pathlib.Path) -> None:
        self.home = home
        self.config = home / ".claude"
        self.project = home / "project"
        self.project.mkdir()

    def env(self, **overrides: str) -> dict[str, str]:
        return {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "HOME": str(self.home),
            "XDG_CACHE_HOME": str(self.home / "cache"),
            **overrides,
        }

    def transcript(self, config: pathlib.Path | None = None) -> pathlib.Path:
        projects = (config or self.config) / "projects"
        slug = accounting.slug_for(str(self.project))
        return projects / slug / f"{SOME_SESSION_ID}.jsonl"

    def write(self, *lines: object, config: pathlib.Path | None = None) -> None:
        """Write the transcript: a record as one JSON line, a string as it stands."""
        path = self.transcript(config)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            "".join(
                (line if isinstance(line, str) else json.dumps(line)) + "\n"
                for line in lines
            ),
            encoding="utf-8",
        )

    def without_python(self) -> str:
        """Return a PATH whose python3 refuses to run, as one older than 3.11 does."""
        stand_ins = self.home / "stand-ins"
        stand_ins.mkdir()
        python = stand_ins / "python3"
        python.write_text("#!/bin/sh\nexit 2\n", encoding="utf-8")
        python.chmod(0o755)
        return f"{stand_ins}{os.pathsep}{self.env()['PATH']}"

    def with_jq_failing_on(self, word: str) -> str:
        """Return a PATH whose jq fails every call that carries the word."""
        stand_ins = self.home / "stand-ins"
        stand_ins.mkdir()
        jq = stand_ins / "jq"
        jq.write_text(
            f'#!/bin/sh\ncase "$*" in *{word}*) exit 1;; esac\n'
            f'exec {shutil.which("jq")} "$@"\n',
            encoding="utf-8",
        )
        jq.chmod(0o755)
        return f"{stand_ins}{os.pathsep}{self.env()['PATH']}"

    def report(self, *args: str, **env: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [str(STATS_DIR / "cache-report.sh"), *args],
            cwd=self.project,
            env=self.env(**env),
            capture_output=True,
            text=True,
            timeout=TIMEOUT_S,
            check=False,
        )

    def statusline(self, **env: str) -> subprocess.CompletedProcess[str]:
        """Render the statusline for the session, as Claude Code asks for it."""
        asked = {
            "workspace": {"current_dir": str(self.project)},
            "session_id": SOME_SESSION_ID,
            "transcript_path": str(self.transcript()),
        }
        return subprocess.run(
            [str(STATS_DIR / "harness-statusline.sh")],
            input=json.dumps(asked),
            cwd=self.project,
            env=self.env(**env),
            capture_output=True,
            text=True,
            timeout=TIMEOUT_S,
            check=False,
        )


def a_session(test: unittest.TestCase) -> Session:
    return Session(a_folder(test))
