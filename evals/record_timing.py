#!/usr/bin/env python3
"""record_timing.py — write the timing record of recorded runs from their local session records.

    python3 evals/record_timing.py --version v0.7.1
    python3 evals/record_timing.py --check

A run's timing record is written when its session records are still on this
machine and their token totals equal the run's cost record. With --check
nothing is written: every committed timing record is held to its schema and
to the cost record beside it. Stdlib-only.
"""

import argparse
import sys
from collections.abc import Iterator
from pathlib import Path

import run_codex
import run_vibe
from pages.timing_page import cost_tokens, record_problems, stored_record
from records import run_records
from run_eval import RUNS_DIR, SCRATCH
from sessions import codex_sessions, vibe_sessions
from sessions.claude_sessions import claude_reading
from sessions.codex_sessions import codex_reading
from sessions.session_records import json_file, mapping
from sessions.timing_events import Reading
from sessions.timing_record import RECORD_FILE, reading_tokens, write_timing_record
from sessions.vibe_sessions import vibe_reading

PROGRAM = "record_timing.py"
COSTS_FILE = "agent-costs.json"
WRITTEN = "written"


def _scratch_folders(runs: Path, record_name: str, run_name: str) -> Iterator[Path]:
    """Yield the local folder of each session that names a recorded run."""
    # A run name holds no version, so two sessions can name the same run:
    # the caller's token comparison tells them apart.
    for record in sorted(runs.glob(f"*/{record_name}")):
        if mapping(json_file(record)).get("recorded") == run_name:
            yield record.parent


def _claude_readings(version: str, run_name: str) -> Iterator[Reading]:
    """Yield a reading per saved transcript folder of a run: its own, and each attempt's."""
    saved = SCRATCH / "transcripts" / version
    for folder in [saved / run_name, *sorted(saved.glob(f"{run_name}-T*"))]:
        if folder.is_dir():
            yield claude_reading(sorted(folder.glob("*.jsonl")))


def _codex_readings(run_name: str) -> Iterator[Reading]:
    """Yield the reading of the thread files each session of a recorded Codex run left."""
    for scratch in _scratch_folders(
        run_codex.CODEX_RUNS, run_codex.RUN_RECORD, run_name
    ):
        root_id = run_codex.root_thread_id(scratch / "session.jsonl")
        files = (
            run_codex.thread_files(run_codex.CODEX_STATE, root_id) if root_id else None
        )
        if files:
            yield codex_reading(files)


def _vibe_readings(run_name: str) -> Iterator[Reading]:
    """Yield the reading of the store each session of a recorded Vibe run left."""
    for scratch in _scratch_folders(run_vibe.VIBE_RUNS, run_vibe.RUN_RECORD, run_name):
        root_id = run_vibe.root_session_id(scratch / "session.jsonl")
        store = (
            run_vibe.session_store(run_vibe.VIBE_STATE, root_id) if root_id else None
        )
        if root_id and store:
            yield vibe_reading(store, root_id, scratch / run_vibe.WATCHED_REQUESTS)


def readings(folder: Path) -> Iterator[Reading]:
    """Yield each reading the local session records give for one run folder."""
    tool = run_records.manifest_tool(mapping(json_file(folder / "manifest.json")))
    if tool == run_records.TOOL_CLAUDE:
        yield from _claude_readings(folder.parent.name, folder.name)
    elif tool == codex_sessions.TOOL:
        yield from _codex_readings(folder.name)
    elif tool == vibe_sessions.TOOL:
        yield from _vibe_readings(folder.name)


def record_run(folder: Path) -> str:
    """Write one run folder's timing record and say in a word what happened."""
    costs = json_file(folder / COSTS_FILE)
    if not isinstance(costs, dict):
        return "skipped: the folder holds no cost record to hold the tokens to"
    stated = cost_tokens(costs)
    found = 0
    for reading in readings(folder):
        found += 1
        if reading_tokens(reading) == stated:
            write_timing_record(folder, reading, stated)
            return WRITTEN
    if not found:
        return "skipped: its session records are not on this machine"
    return "skipped: the session records' tokens differ from the cost record's"


def _run_folders(versions: list[str]) -> list[Path]:
    """Return the finished run folders of the named versions, or of every version."""
    return sorted(
        result.parent
        for version in versions or ["*"]
        for result in RUNS_DIR.glob(f"{version}/*/result.json")
    )


def _record(folders: list[Path], *, force: bool) -> int:
    written = 0
    for folder in folders:
        if (folder / RECORD_FILE).exists() and not force:
            continue
        try:
            outcome = record_run(folder)
        except ValueError as error:
            outcome = f"skipped: {error}"
        written += outcome == WRITTEN
        print(f"{folder.parent.name}/{folder.name}: {outcome}")
    print(f"{PROGRAM}: {written} timing record(s) written, of {len(folders)} run(s)")
    return 0


def _check(folders: list[Path]) -> int:
    recorded = [folder for folder in folders if (folder / RECORD_FILE).exists()]
    broken = 0
    for folder in recorded:
        costs = json_file(folder / COSTS_FILE)
        for error in record_problems(stored_record(folder / RECORD_FILE), costs):
            broken += 1
            print(
                f"{PROGRAM}: {folder.parent.name}/{folder.name}/{RECORD_FILE}: {error}",
                file=sys.stderr,
            )
    if broken:
        return 1
    print(f"{PROGRAM}: {len(recorded)} timing record(s) match their schema and costs")
    return 0


def main(argv: list[str] | None = None) -> int:
    """Write the timing records of recorded runs, or with --check hold the committed ones to their schema."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--version", action="append", default=[], help="a version's runs; repeatable"
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="check the committed records and write nothing",
    )
    parser.add_argument(
        "--force", action="store_true", help="write a record again where one exists"
    )
    args = parser.parse_args(argv)
    folders = _run_folders(args.version)
    return _check(folders) if args.check else _record(folders, force=args.force)


if __name__ == "__main__":
    raise SystemExit(main())
