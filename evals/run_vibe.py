#!/usr/bin/env python3
"""run_vibe.py — run one frozen task on Mistral Vibe, outside the trend.

run_eval.py drives Claude Code alone: the plugin install, the executor and the
cost accounting are Claude Code's. This script repeats one cell of it for a
Vibe root, so a Vibe run is the same steps every time: a workspace clone at
the fixture's local branch head, the working tree's harness on the copy
channel with the Vibe surface, the baseline commit, the seeded intake record,
one headless `vibe-dev` session under a turn, price and time cap, the
held-out oracle, a reading of the ledger and the session stream, and the
token usage Vibe stored for the session and its subagents.

The bench's routing sentences go in front of the task prompt, so the run is
measured on the entry instruction Claude Code runs are measured with. Vibe
has no option that appends to its system prompt, so the text arrives in the
first user message.

A run lands under the ignored evals/.runs/vibe/ as vibe-run.json, with the
session transcript and the workspace. It carries no judge and never joins the
trend. Its cost is an estimate, token counts from Vibe's session store priced
by the table below, and is absent when the store cannot be read.

Without --version the run installs the working tree's harness and stays
local. With --version it installs that tag's harness and is also recorded as
a run folder beside the Claude Code runs of the version (tool_runs.py), for
the tools page, or with --trial for the trial's page.

Usage:
  run_vibe.py --task owners-page-param [--version v0.6.5] [--max-turns 1000]
              [--max-price 20] [--time-limit-minutes 120]
              [--model mistral-5-flash] [--trial agent-generalist]

Stdlib-only. Host tools required: git, vibe-dev, a JVM for the fixture's
gradle build.
"""

import argparse
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import time
from collections.abc import Iterator
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, NamedTuple

from pages.timing_page import cost_tokens
from records.ledger_facts import MAX_LEDGER_BYTES
from run_eval import (
    EGRESS_FILE,
    EGRESS_FILE_VARIABLE,
    ERA_ENTRY_PROMPT,
    EXIT_FILE,
    EXIT_FILE_VARIABLE,
    REPO,
    SCRATCH,
    TERM_GRACE_S,
    GradleBuild,
    Task,
    cell_gradle_home,
    commit_baseline,
    container_removed,
    end_group,
    ending_signals_unwind,
    load_config,
    load_tasks,
    log_to,
    make_workspace,
    one_run_at_a_time,
    resolve_base,
    restore_build_entrypoints,
    route_answer,
    run_oracle,
    seed_intake,
    sh,
    write_json,
)
from sessions.vibe_sessions import vibe_reading
from sessions.vibe_watch import JournalWatch
from tool_runs import (
    Conditions,
    Destination,
    InstalledTrial,
    Recording,
    Spend,
    Tool,
    harness_source,
    open_recording,
    tagged_version,
)
from trials.trial import Trial
from trials.trial_registry import TRIALS

VIBE_RUNS = SCRATCH / "vibe"
STACK = "java-spring-boot"
TOOLS = ("claude", "vibe")
# The root's model pin, the alias every Vibe agent file pins, as the bench
# pins its root. An unpinned root would follow the store's active model.
ROOT_MODEL = "mistral-5-flash"
RULES_FILE = "AGENTS.md"
MESSAGE_GUARD_HOOK = "sendmessage-continue-only"
SPAWN_TOOL = "agents.spawn"
MESSAGE_TOOL = "agents.send_message"
# The review-plan engine's mark on a plan whose input it could not prove.
FAIL_CLOSED = "fail-closed"
# The session is killed this long after its own time limit, so a hung
# container ends the run instead of holding it.
KILL_GRACE_S = 600
RUN_RECORD = "vibe-run.json"
# A feature run needs more than 75 minutes on this tool: two of five were cut
# at that limit on 2026-12-13 and 2026-12-14.
TIME_LIMIT_MINUTES = 120
# A backstop against a loop: the price and the time limit end a long session
# first. One agent that does every part itself used 250 turns in 44 minutes on
# 2026-12-31, so the time limit falls near 700.
MAX_TURNS = 1000
# Vibe names the cap that ended a session in a line of this form on stderr.
STOP_LINE = re.compile(r"^Stopped: ([a-z][a-z _-]{0,40})\r?$", re.MULTILINE)
STOP_TAIL_BYTES = 4096

# vibe-dev keeps each project's Vibe home on the host, and Vibe keeps one
# summary per session there, the root's and each subagent's. The layout is
# Vibe's own and undocumented: a store that does not read as expected yields
# no usage, never a partial sum.
VIBE_DEV_HOME = Path(
    os.environ.get("VIBE_DEV_HOME") or Path.home() / ".config" / "vibe-dev"
)
VIBE_STATE = VIBE_DEV_HOME / "state" / "vibe-state"
SESSION_STORE = Path("logs") / "session" / "unified"
SESSION_SUMMARY = "listing-summary.json"
SESSION_META = "meta.json"
# The requests the journal watch kept during the session, beside its stream.
WATCHED_REQUESTS = "timing-requests.jsonl"
MAX_SUMMARY_BYTES = 1 << 20
SESSION_ID_RE = re.compile(r"[A-Za-z0-9-]+")
TOKENS_PER_PRICE_UNIT = 1_000_000
# Above any session a run can pay for; a larger stored count is not a count.
MAX_SESSION_TOKENS = 10**12


class Price(NamedTuple):
    """USD per million tokens: uncached input, cached input, output."""

    input: float
    cached_input: float
    output: float


# Read on 2026-12-18. Mistral Large 4 is from the model catalog bundled with
# Vibe 3.2.5, which lacks the pinned alias. Mistral 5 Flash is from Mistral's
# announcement of 2026-12-17, a preview price.
PRICES: dict[str, Price] = {
    "mistral-5-flash": Price(0.21, 0.025, 0.60),
    "mistral-large-4-0": Price(0.70, 0.07, 2.10),
}
SETUP_TIMEOUT_S = 600
# The shipped ignore block, within a harness source; its runtime section
# opens with this comment.
RUNTIME_IGNORE_BLOCK = Path("harness") / "init" / "core" / "gitignore-runtime.txt"
RUNTIME_SECTION = "# harness runtime"
ENGINE_FOLDER = "scripts/agent-team/"
# The trial's engines as installed, beside the workspace.
TRIAL_ENGINES = "engines"

# The bench's entry text opens with how the plugin channel installs the
# harness. A copy-channel workspace carries the runtime in the project, so
# the Vibe form states that and keeps every routing sentence verbatim.
_ROUTING_START = " Route every request"
BENCH_ROUTING = ERA_ENTRY_PROMPT[ERA_ENTRY_PROMPT.index(_ROUTING_START) :]
VIBE_ENTRY_HEAD = (
    "The agent-team harness is installed in this project, and the project"
    " rules file ({rules_file}) governs the workflow."
)

_CHANNEL_LINE = re.compile(r'^channel = "[a-z]+"$', re.MULTILINE)
_TOOLS_LINE = re.compile(r"^tools = \[[^\]\n]*\]$", re.MULTILINE)


def vibe_entry_prompt(rules_file: str) -> str:
    """Return the bench's entry instruction in its copy-channel form."""
    return VIBE_ENTRY_HEAD.format(rules_file=rules_file) + BENCH_ROUTING


def session_prompt(task_prompt: str, trial: Trial | None = None) -> str:
    """Return the first user message of the session: the entry text, then the frozen prompt."""
    # The routing sentences send the session to the team's coordinator, which
    # a trial does not have: its own rules file says how it works.
    entry = (
        vibe_entry_prompt(RULES_FILE)
        if trial is None
        else VIBE_ENTRY_HEAD.format(rules_file=RULES_FILE)
    )
    return f"{entry}\n\n{task_prompt}"


class Setup(NamedTuple):
    """What a session runs: the root model, and the trial in the team's place."""

    model: str
    trial: Trial | None = None


def add_trial_option(parser: argparse.ArgumentParser) -> None:
    """Offer a trial in the team's place."""
    parser.add_argument(
        "--trial",
        choices=sorted(TRIALS),
        help="run this trial in the team's place, on the working tree's harness"
        " or on the one --version names",
    )


def named_trial(args: argparse.Namespace) -> Trial | None:
    """Return the trial the command line names."""
    return TRIALS[args.trial] if args.trial else None


def install_trial(
    trial: Trial | None, workdir: Path, log: Path, model: str
) -> InstalledTrial | None:
    """Change the installed harness into the trial's, on the root's model, and return what the workspace then holds."""
    if trial is None:
        return None
    build = trial.apply_to_project(workdir, model)
    # The session can change the engines in its workspace. The copy taken here
    # answers for the review afterwards.
    engines = log.parent / TRIAL_ENGINES
    shutil.copytree(workdir / ENGINE_FOLDER, engines)
    log_to(log, "trial", f"{trial.name}, built as {build}")
    return InstalledTrial(trial.name, build, engines / trial.engine)


def trial_record(installed: InstalledTrial | None) -> dict[str, str] | None:
    """Return what the local record says of the trial, None for the harness itself."""
    if installed is None:
        return None
    return {"name": installed.name, "build": installed.build}


def trial_route(
    installed: InstalledTrial | None, workdir: Path
) -> dict[str, str | None] | None:
    """Return where the trial's review stands after the session, None for the harness itself."""
    if installed is None:
        return None
    decision, rule = route_answer(workdir, installed.engine)
    return {"decision": decision, "rule": rule}


def declare_copy_with_tools(layout_text: str, tools: tuple[str, ...]) -> str:
    """Rewrite the layout's harness identity to the copy channel with the named tools."""
    listed = ", ".join(f'"{tool}"' for tool in tools)
    text, channels = _CHANNEL_LINE.subn('channel = "copy"', layout_text)
    text, tool_lists = _TOOLS_LINE.subn(f"tools = [{listed}]", text)
    if channels != 1 or tool_lists != 1:
        raise RuntimeError(
            f"layout declares {channels} channel line(s) and {tool_lists} tools"
            " line(s); expected one of each"
        )
    return text


def declare_copy_with_vibe(layout_text: str) -> str:
    """Rewrite the layout's harness identity to the copy channel with the Vibe surface."""
    return declare_copy_with_tools(layout_text, TOOLS)


@dataclass(frozen=True)
class LedgerReading:
    """What the ledger shows about entry and review."""

    records: int
    routed_first: bool
    start_recorded: bool
    review_plans: tuple[str, ...]
    approvals: int
    blocks: int
    # The rule of the last routing decision; `feature-complete` closes a slice.
    closing_rule: str | None


def oversized(path: Path) -> bool:
    """Report whether a file is past the bound a reading accepts."""
    return path.is_file() and path.stat().st_size > MAX_LEDGER_BYTES


def json_lines(path: Path) -> Iterator[dict[str, Any]]:
    """Yield each JSON object line of a file within the ledger size bound."""
    if not path.is_file() or oversized(path):
        return
    with path.open(encoding="utf-8", errors="replace") as handle:
        for line in handle:
            try:
                record = json.loads(line)
            # Deeply nested JSON exhausts the parser's recursion.
            except (ValueError, RecursionError):
                continue
            if isinstance(record, dict):
                yield record


def _plan_line(plan: dict[str, Any]) -> str:
    """Return one review plan as risk, scope, roster size, and whether it failed closed."""
    roster = plan.get("roster")
    size = len(roster) if isinstance(roster, list) else 0
    closed = " fail-closed" if FAIL_CLOSED in str(plan.get("rationale")) else ""
    return f"{plan.get('risk')} {plan.get('scope')} {size}{closed}"


def read_ledger(ledger: Path) -> LedgerReading:
    """Read entry order, the slice start, and the review rounds from a ledger."""
    records = list(json_lines(ledger))
    types = [str(record.get("type")) for record in records]
    after_intake = [kind for kind in types if kind != "intake-decision"]
    verdicts = [
        str(record.get("verdict"))
        for record in records
        if record.get("type") == "review-feedback"
    ]
    return LedgerReading(
        records=len(records),
        routed_first=bool(after_intake) and after_intake[0] == "route-decision",
        start_recorded=any(
            record.get("type") == "route-decision" and "start" in record
            for record in records
        ),
        review_plans=tuple(
            _plan_line(record)
            for record in records
            if record.get("type") == "review-plan"
        ),
        approvals=verdicts.count("approved"),
        blocks=len(verdicts) - verdicts.count("approved"),
        closing_rule=next(
            (
                str(record.get("rule"))
                for record in reversed(records)
                if record.get("type") == "route-decision"
            ),
            None,
        ),
    )


@dataclass(frozen=True)
class SessionReading:
    """What the session stream shows about how the root dispatched."""

    spawned: tuple[str, ...]
    messages: int
    denied_messages: int


def read_session(stream: Path) -> SessionReading:
    """Read the root's agent starts, its attempted messages to agents, and the guard's denials among them."""
    spawned: list[str] = []
    messages = denied = 0
    for event in json_lines(stream):
        raw_detail = event.get("detail")
        detail: dict[str, Any] = raw_detail if isinstance(raw_detail, dict) else {}
        if detail.get("hookName") == MESSAGE_GUARD_HOOK and str(
            event.get("message", "")
        ).startswith("Denied tool"):
            denied += 1
            continue
        tool = detail.get("toolName")
        if tool == SPAWN_TOOL:
            spawned.append(str(detail.get("agentName")))
        elif tool == MESSAGE_TOOL:
            messages += 1
    return SessionReading(tuple(spawned), messages, denied)


@dataclass(frozen=True)
class Usage:
    """The tokens of one run, summed over the root session and its subagents."""

    sessions: int
    input_tokens: int
    cached_input_tokens: int
    output_tokens: int
    model: str | None
    cost_usd: float | None


def root_session_id(stream: Path) -> str | None:
    """Return the session id the stream's first event names, when it is a plain id."""
    for event in json_lines(stream):
        session = event.get("sessionId")
        if isinstance(session, str) and SESSION_ID_RE.fullmatch(session):
            return session
        return None
    return None


def _json_file(path: Path) -> dict[str, Any] | None:
    """Return a small JSON object file's content; None when it is absent, large, or malformed."""
    try:
        if not path.is_file() or path.stat().st_size > MAX_SUMMARY_BYTES:
            return None
        loaded = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):
        return None
    return loaded if isinstance(loaded, dict) else None


def _session_tokens(
    summary: dict[str, Any], root_id: str
) -> tuple[int, int, int] | None:
    """Return one session's input, cached-input and output tokens; None when it is another run's or unreadable."""
    entry = summary.get("entry")
    session = entry.get("session") if isinstance(entry, dict) else None
    if not isinstance(session, dict) or session.get("rootSessionId") != root_id:
        return None
    usage = session.get("tokenUsage")
    if not isinstance(usage, dict):
        return None
    counts: list[int] = []
    for key in ("inputTokens", "cachedInputTokens", "outputTokens"):
        count = usage.get(key)
        if (
            not isinstance(count, int)
            or isinstance(count, bool)
            or not 0 <= count <= MAX_SESSION_TOKENS
        ):
            return None
        counts.append(count)
    return counts[0], counts[1], counts[2]


def cost_usd(model: str | None, tokens: tuple[int, int, int]) -> float | None:
    """Price a run's tokens by the model's table entry; None for a model the table lacks or counts that do not add up."""
    price = PRICES.get(model or "")
    total_input, cached, output = tokens
    if price is None or cached > total_input:
        return None
    dollars = (
        (total_input - cached) * price.input
        + cached * price.cached_input
        + output * price.output
    ) / TOKENS_PER_PRICE_UNIT
    return round(dollars, 4)


def session_store(state: Path, root_id: str) -> Path | None:
    """Return the one store that holds a root session; None when none or several do."""
    stores = [
        found.parent
        for found in state.glob(f"*/{SESSION_STORE}/{root_id}")
        if found.is_dir()
    ]
    return stores[0] if len(stores) == 1 else None


def read_usage(state: Path, root_id: str) -> Usage | None:
    """Sum the stored token usage of a root session and its subagents; None when the store does not read whole."""
    store = session_store(state, root_id)
    if store is None:
        return None
    try:
        sessions = [entry for entry in store.iterdir() if entry.is_dir()]
    except OSError:
        return None
    summaries = [_json_file(session / SESSION_SUMMARY) for session in sessions]
    # The store is one project's, and a run's project is fresh, so every
    # session in it belongs to this root. One without a summary, with one
    # that does not read, or of another root means the sum would be wrong.
    counted = [
        _session_tokens(summary, root_id) if summary is not None else None
        for summary in summaries
    ]
    tokens = [count for count in counted if count is not None]
    if not tokens or len(tokens) != len(counted):
        return None
    meta = _json_file(store / root_id / SESSION_META) or {}
    config = meta.get("config")
    model = config.get("active_model") if isinstance(config, dict) else None
    model = model if isinstance(model, str) else None
    total = (
        sum(count[0] for count in tokens),
        sum(count[1] for count in tokens),
        sum(count[2] for count in tokens),
    )
    return Usage(
        len(tokens), total[0], total[1], total[2], model, cost_usd(model, total)
    )


@dataclass(frozen=True)
class Caps:
    """The session's turn, price, and wall-clock limits."""

    max_turns: int
    max_price: float
    time_limit_minutes: int


def vibe_argv(prompt: str, caps: Caps, model: str = ROOT_MODEL) -> list[str]:
    """Build the headless vibe-dev command for one session."""
    return [
        "vibe-dev",
        "--trust",
        "--auto-approve",
        "--model",
        model,
        "--max-turns",
        str(caps.max_turns),
        "--max-price",
        f"{caps.max_price:g}",
        "--time-limit",
        str(caps.time_limit_minutes * 60),
        "--output",
        "streaming",
        "-p",
        prompt,
    ]


def _must(proc: subprocess.CompletedProcess[str], step: str) -> str:
    """Return a step's stdout, or raise with its stderr tail."""
    if proc.returncode != 0:
        raise RuntimeError(f"{step} failed: {(proc.stderr or proc.stdout)[-400:]}")
    return proc.stdout


def track_runtime(gitignore_text: str, block_text: str) -> str:
    """Drop the shipped runtime ignore lines from an ignore file, so the copy channel can commit the runtime."""
    # The fixture's branch may sit on a channel that ignores the runtime. The
    # doctor fails a copy-channel project whose runtime git ignores.
    runtime: set[str] = set()
    in_runtime = False
    for line in block_text.splitlines():
        in_runtime = in_runtime or line.lower().startswith(RUNTIME_SECTION)
        if in_runtime and line.strip() and not line.startswith("#"):
            runtime.add(line.strip())
    if not runtime:
        raise RuntimeError("the shipped ignore block names no runtime section")
    # A release names the engine folder once or file by file, and the fixture
    # may sit on the other form.
    return "".join(
        line
        for line in gitignore_text.splitlines(keepends=True)
        if line.strip() not in runtime and not line.startswith(ENGINE_FOLDER)
    )


def install_harness(
    workdir: Path, log: Path, tools: tuple[str, ...] = TOOLS, source: Path = REPO
) -> None:
    """Scaffold and materialize a harness source, the working tree's by default, with the named tools' surfaces."""
    layout = workdir / "scripts" / "layout.toml"
    layout.write_text(
        declare_copy_with_tools(layout.read_text(encoding="utf-8"), tools),
        encoding="utf-8",
    )
    gitignore = workdir / ".gitignore"
    if gitignore.is_file():
        gitignore.write_text(
            track_runtime(
                gitignore.read_text(encoding="utf-8"),
                (source / RUNTIME_IGNORE_BLOCK).read_text(encoding="utf-8"),
            ),
            encoding="utf-8",
        )
    version = (source / "harness" / "VERSION").read_text(encoding="utf-8").split()[0]
    init = sh(
        [
            sys.executable,
            str(source / "harness" / "init.py"),
            STACK,
            str(workdir),
            "spring-petclinic",
            "Spring PetClinic sample",
            version,
            ",".join(tools),
            "copy",
        ],
        timeout=SETUP_TIMEOUT_S,
    )
    log_to(log, "init", _must(init, "init"))
    materialize = sh(
        [
            sys.executable,
            str(source / "harness" / "materialize.py"),
            STACK,
            str(workdir),
            "--no-verify",
        ],
        timeout=SETUP_TIMEOUT_S,
    )
    log_to(log, "materialize", _must(materialize, "materialize"))
    doctor = sh(
        [sys.executable, "scripts/agent-team/doctor.py", "check"],
        cwd=workdir,
        timeout=SETUP_TIMEOUT_S,
    )
    log_to(log, "doctor", _must(doctor, "doctor"))


class Deadline(NamedTuple):
    """How long a session may run, and how long it has to end once asked."""

    timeout_s: float
    term_grace_s: float = TERM_GRACE_S


def run_session(
    argv: list[str], workdir: Path, out_dir: Path, deadline: Deadline
) -> dict[str, Any]:
    """Run the headless session and return its exit status, wall time and whether it was stopped cleanly."""
    started = time.monotonic()
    status = "completed"
    code: int | None = None
    stopped = True
    exit_file = out_dir / EXIT_FILE
    exit_file.unlink(missing_ok=True)
    egress_file = out_dir / EGRESS_FILE
    egress_file.unlink(missing_ok=True)
    with (
        (out_dir / "session.jsonl").open("w", encoding="utf-8") as stream,
        (out_dir / "session.err").open("w", encoding="utf-8") as errors,
        subprocess.Popen(
            argv,
            cwd=workdir,
            stdin=subprocess.DEVNULL,
            stdout=stream,
            stderr=errors,
            env={
                **os.environ,
                EXIT_FILE_VARIABLE: str(exit_file),
                EGRESS_FILE_VARIABLE: str(egress_file),
            },
            start_new_session=True,
        ) as proc,
    ):
        try:
            code = proc.wait(timeout=deadline.timeout_s)
        except subprocess.TimeoutExpired:
            status = "timeout"
            stopped = end_group(proc, deadline.term_grace_s)
        except BaseException:
            # The session has its own process group, so an interrupt of the
            # runner does not reach it: end it here.
            end_group(proc, deadline.term_grace_s)
            raise
    if code not in (0, None):
        status = "error"
    stopped = stopped and container_removed(exit_file)
    return {
        "status": status,
        "exit": code,
        "stopped": stopped,
        "wall_seconds": round(time.monotonic() - started, 1),
    }


def stop_reason(errors: Path) -> str | None:
    """Return the cap Vibe names as the end of a session it stopped itself, or None."""
    try:
        with errors.open("rb") as handle:
            handle.seek(max(errors.stat().st_size - STOP_TAIL_BYTES, 0))
            tail = handle.read().decode("utf-8", errors="replace")
    except OSError:
        return None
    named = STOP_LINE.findall(tail)
    return named[-1] if named else None


def spend_of(usage: Usage | None) -> Spend:
    """Return a run's price, model and stored counts in the form a run folder records."""
    if usage is None:
        return Spend(None, (), None)
    return Spend(usage.cost_usd, (usage.model,) if usage.model else (), asdict(usage))


def running_store(stream: Path) -> Path | None:
    """Return the store of the session a stream belongs to, once the stream names its root."""
    root_id = root_session_id(stream)
    return session_store(VIBE_STATE, root_id) if root_id else None


def record_timing(recording: Recording, usage: Usage | None, stream: Path) -> None:
    """Write a recorded run's timing record from its store and the requests the watch kept."""
    root_id = root_session_id(stream)
    store = session_store(VIBE_STATE, root_id) if root_id else None
    # A store that did not read whole gave no usage to hold the timing to.
    if root_id is None or store is None or usage is None:
        return
    recording.timing(
        lambda: vibe_reading(store, root_id, stream.parent / WATCHED_REQUESTS),
        cost_tokens({"usage": asdict(usage)}),
    )


def run_task(
    task: Task,
    caps: Caps,
    setup: Setup,
    destination: Destination,
) -> dict[str, Any]:
    """Run one task on Vibe and return the result record; a recording is given the run folder's parts as they arise."""
    cfg = load_config()
    model, trial = setup
    out_dir, recording = destination.out_dir, destination.recording
    workdir, log = out_dir / "work", out_dir / "run.log"
    make_workspace(cfg, resolve_base(cfg, offline=True), workdir)
    if recording:
        recording.workspace_made(workdir)
    install_harness(
        workdir, log, source=harness_source(recording.version) if recording else REPO
    )
    installed = install_trial(trial, workdir, log, model)
    # The baseline comes first, as in a bench cell: the router records a slice
    # start only when HEAD was committed no later than the intake record.
    baseline = commit_baseline(workdir)
    intake_note = seed_intake(task, workdir, log)
    if recording:
        recording.installed(baseline, intake_note, installed)
    result: dict[str, Any] = {
        "task": task.id,
        "caps": asdict(caps),
        "model": model,
        "baseline": baseline,
        "trial": trial_record(installed),
    }
    stream = out_dir / "session.jsonl"
    watched_requests = out_dir / WATCHED_REQUESTS
    with JournalWatch(lambda: running_store(stream), watched_requests):
        result.update(
            run_session(
                vibe_argv(session_prompt(task.prompt, trial), caps, model),
                workdir,
                out_dir,
                Deadline(caps.time_limit_minutes * 60 + KILL_GRACE_S),
            )
        )
    # Vibe ends a session at its own cap with an error exit: the cap is the
    # fact, and a run it ended is told from one that broke.
    # Only an error exit is read for one: a session that ended on its own
    # names no cap, whatever its stderr holds.
    result["stop_reason"] = (
        stop_reason(out_dir / "session.err") if result["status"] == "error" else None
    )
    if recording:
        recording.after_session(
            workdir, log, stopped=bool(result["stopped"]), egress=out_dir / EGRESS_FILE
        )
    ledger = workdir / ".scratch" / "handoff.jsonl"
    # A file past the bound is not read. Its reading is absent, never the
    # empty reading a quiet session would give.
    result["ledger"] = None if oversized(ledger) else asdict(read_ledger(ledger))
    # A session that was not stopped may still write its workspace.
    result["route"] = trial_route(installed, workdir) if result["stopped"] else None
    result["session"] = None if oversized(stream) else asdict(read_session(stream))
    root_id = root_session_id(stream)
    # A session that was not stopped may still write its store.
    usage = read_usage(VIBE_STATE, root_id) if root_id and result["stopped"] else None
    result["usage"] = asdict(usage) if usage else None

    # A session that had to be killed ran no exit trap, so its container may
    # still write to the workspace: the held-out test would read a moving tree.
    def measure() -> None:
        restore_build_entrypoints(workdir, baseline, log)
        gradle_home = cell_gradle_home(out_dir.name)
        # The copy of the dependency cache is the measurement's alone.
        try:
            build = GradleBuild(workdir=workdir, log=log, gradle_home=gradle_home)
            if recording:
                recording.suite(build)
            if task.oracles:
                result["oracle"] = run_oracle(task, build)
        finally:
            shutil.rmtree(gradle_home, ignore_errors=True)

    if result["stopped"] and recording:
        record_timing(recording, usage, stream)
        # A measurement that breaks is named, and the paid run is recorded.
        recording.step("held-out test", measure)
    elif result["stopped"] and task.oracles:
        measure()
    if recording:
        folder = recording.close(result, spend_of(usage), log)
        result["recorded"] = folder.name if folder else None
    return result


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run one frozen eval task on Mistral Vibe, outside the trend."
    )
    parser.add_argument("--task", required=True, help="task id under evals/tasks/")
    parser.add_argument(
        "--version",
        help="a tagged harness version: install it and record the run folder"
        " (default: the working tree's harness, kept local)",
    )
    parser.add_argument("--max-turns", type=int, default=MAX_TURNS)
    parser.add_argument("--max-price", type=float, default=20.0)
    parser.add_argument("--time-limit-minutes", type=int, default=TIME_LIMIT_MINUTES)
    parser.add_argument(
        "--model", default=ROOT_MODEL, help=f"the root session's model ({ROOT_MODEL})"
    )
    add_trial_option(parser)
    return parser.parse_args()


def main() -> int:
    """Run the task and print where the result lives."""
    args = _parse_args()
    tasks = load_tasks()
    if args.task not in tasks:
        print(f"run_vibe: unknown task {args.task}", file=sys.stderr)
        return 2
    with one_run_at_a_time(f"run_vibe.py {args.task}"), ending_signals_unwind():
        return _run(args, tasks[args.task])


def _run(args: argparse.Namespace, task: Task) -> int:
    """Run the task with the bench held, and print where the result lives."""
    caps = Caps(args.max_turns, args.max_price, args.time_limit_minutes)
    trial = named_trial(args)
    recording = None
    if args.version:
        # Before the scratch folder exists: a refused version leaves nothing.
        version = tagged_version(args.version, trial)
        harness_source(version)
        recording = open_recording(
            Tool("vibe", "vibe-dev", VIBE_DEV_HOME),
            version,
            task,
            Conditions(args.model, caps.time_limit_minutes, TOOLS),
        )
    stamp = datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%dT%H%M%SZ")
    out_dir = VIBE_RUNS / f"{stamp}-{args.task}"
    out_dir.mkdir(parents=True)
    print(f"run_vibe: {out_dir}", flush=True)
    try:
        result = run_task(
            task, caps, Setup(args.model, trial), Destination(out_dir, recording)
        )
    except Exception as error:
        # A folder with a manifest and no result reads as a run in flight,
        # which a run the operator interrupted stays.
        if recording:
            recording.fail(error, out_dir / "run.log")
        raise
    write_json(out_dir / RUN_RECORD, result)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
