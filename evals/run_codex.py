#!/usr/bin/env python3
"""run_codex.py — run one frozen task on Codex CLI, outside the trend.

run_eval.py drives Claude Code alone. This script repeats one cell of it for
a Codex root, as run_vibe.py does for Mistral Vibe: a workspace clone at the
fixture's local branch head, the working tree's harness on the copy channel
with the Codex surface, the baseline commit, the seeded intake record, one
headless `codex-dev exec` session under a time limit, the held-out oracle, a
reading of the ledger and the session stream, and the token usage Codex
stored for the root thread and each agent thread.

The bench's routing sentences go in front of the task prompt, in the first
user message, as on Vibe.

Codex has no flag that bounds turns, tokens or price. The runner's time limit
is the one cap: at that limit the session's process group is asked to end.

A run lands under the ignored evals/.runs/codex/ as codex-run.json, with the
session transcript and the workspace. It carries no judge and never joins the
trend.

Without --version the run installs the working tree's harness and stays
local. With --version it installs that tag's harness and is also recorded as
a run folder beside the Claude Code runs of the version (tool_runs.py), for
the tools page, or with --trial for the trial's page.

The cost is an estimate. The token counts come from the thread files Codex
keeps under the `codex-dev` state directory, one record per model request
with that request's model. The layout is read from the source of Codex CLI
0.177.3 and from the files of one run on 2026-12-13. The prices are the table
below, OpenAI's API list prices. A session on a ChatGPT login is not billed
by the token, so the figure states what the same tokens cost on the API. A
cache write is priced at the 30-minute rate, which is an assumption.

Usage:
  run_codex.py --task owners-page-param [--version v0.6.5]
               [--time-limit-minutes 120] [--model gpt-6.3-astra]

The root session runs the pinned model unless --model names another; each
agent runs the model its own file pins.

Stdlib-only. Host tools required: git, codex-dev with a stored login, a JVM
for the fixture's gradle build.
"""

import argparse
import datetime
import json
import os
import re
import shutil
import stat
import sys
from collections import Counter
from collections.abc import Iterator
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, NamedTuple

from pages.timing_page import cost_tokens
from run_eval import (
    EGRESS_FILE,
    REPO,
    SCRATCH,
    GradleBuild,
    Task,
    cell_gradle_home,
    commit_baseline,
    ending_signals_unwind,
    load_config,
    load_tasks,
    make_workspace,
    one_run_at_a_time,
    resolve_base,
    restore_build_entrypoints,
    run_oracle,
    seed_intake,
    write_json,
)
from run_vibe import (
    Deadline,
    Setup,
    add_trial_option,
    install_harness,
    install_trial,
    json_lines,
    named_trial,
    oversized,
    read_ledger,
    run_session,
    session_prompt,
    trial_record,
    trial_route,
)
from sessions.codex_sessions import codex_reading
from tool_runs import (
    Conditions,
    Destination,
    Recording,
    Spend,
    Tool,
    harness_source,
    open_recording,
    tagged_version,
)

CODEX_RUNS = SCRATCH / "codex"
TOOLS = ("claude", "codex")
# The root's model pin, the higher tier of the Codex agent heads, as the bench
# pins its root. An unpinned root would follow Codex's default as it changes.
ROOT_MODEL = "gpt-6.3-astra"
RUN_RECORD = "codex-run.json"
SPAWN_TOOL = "spawn_agent"
# The runner's own flag makes Codex print this notice as an error item.
HOOK_TRUST_NOTICE = "--dangerously-bypass-hook-trust"

# codex-dev keeps each project's Codex home on the host, and Codex keeps one
# file per thread there, the root's and each agent's. The layout is Codex's
# own: a store that does not read as expected yields no usage, never a
# partial sum.
CODEX_DEV_HOME = Path(
    os.environ.get("CODEX_DEV_HOME") or Path.home() / ".config" / "codex-dev"
)
CODEX_STATE = CODEX_DEV_HOME / "state" / "codex-state"
SESSIONS = "sessions"
THREAD_FILE = "rollout-*.jsonl"
# A thread file holds the whole conversation, so it is read line by line and
# only three record kinds are parsed: the thread's own, one per model request
# with that request's model and usage, and the thread's running total.
MAX_THREAD_FILE_BYTES = 1 << 28
# Above any run's thread count: the root and one thread per agent start.
MAX_THREAD_FILES = 1000
# All thread files of one run together.
MAX_STORE_BYTES = 1 << 30
META, REQUEST, EVENT = "session_meta", "token_usage_record", "event_msg"
TOKEN_COUNT = "token_count"
THREAD_ID_RE = re.compile(r"[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}")
TOKENS_PER_PRICE_UNIT = 1_000_000
# Above any session a run can pay for; a larger stored count is not a count.
MAX_THREAD_TOKENS = 10**12


class Price(NamedTuple):
    """USD per million tokens: fresh input, cached input, cache write, output."""

    input: float
    cached_input: float
    cache_write: float
    output: float


class Rates(NamedTuple):
    """One model's prices for a request within the short-context bound and past it."""

    short: Price
    long: Price


# A request with more input tokens than this is priced at the long rate.
SHORT_CONTEXT_TOKENS = 272_000
# OpenAI's API pricing page, standard tier, read 2026-12-18. The page carries
# no date of its own. The cache-write column is the 30-minute one.
PRICES: dict[str, Rates] = {
    "gpt-6.3-astra": Rates(
        Price(8.00, 0.40, 10.00, 40.00), Price(16.00, 0.80, 20.00, 60.00)
    ),
    "gpt-6.2-sol": Rates(
        Price(2.00, 0.10, 2.50, 10.00), Price(4.00, 0.20, 5.00, 15.00)
    ),
}


@dataclass(frozen=True)
class SessionReading:
    """What the session stream shows about the root's turns and its agents."""

    turns: int
    failed_turns: int
    spawned: int
    # Each agent tool the root called, by name, with its count.
    agent_tools: dict[str, int]
    errors: int


def read_session(stream: Path) -> SessionReading:
    """Read the root's turns, its agent starts and its other agent tool calls from the stream."""
    turns = failed = spawned = errors = 0
    tools: Counter[str] = Counter()
    for event in json_lines(stream):
        kind = event.get("type")
        if kind == "turn.completed":
            turns += 1
        elif kind == "turn.failed":
            failed += 1
        elif kind == "error":
            errors += 1
        elif kind == "item.completed":
            raw_item = event.get("item")
            item: dict[str, Any] = raw_item if isinstance(raw_item, dict) else {}
            if item.get("type") == "error":
                errors += HOOK_TRUST_NOTICE not in str(item.get("message"))
            elif item.get("type") == "collab_tool_call":
                tool = str(item.get("tool"))
                tools[tool] += 1
                receivers = item.get("receiver_thread_ids")
                if tool == SPAWN_TOOL and isinstance(receivers, list):
                    spawned += len(receivers)
    return SessionReading(turns, failed, spawned, dict(sorted(tools.items())), errors)


def agent_thread_ids(stream: Path) -> frozenset[str]:
    """Return the id of each thread the stream shows an agent start for."""
    started: set[str] = set()
    for event in json_lines(stream):
        raw_item = event.get("item")
        item: dict[str, Any] = raw_item if isinstance(raw_item, dict) else {}
        receivers = item.get("receiver_thread_ids")
        if item.get("tool") == SPAWN_TOOL and isinstance(receivers, list):
            started.update(str(receiver) for receiver in receivers)
    return frozenset(started)


def root_thread_id(stream: Path) -> str | None:
    """Return the thread id the stream's start event names, when it is a plain id."""
    for event in json_lines(stream):
        if event.get("type") != "thread.started":
            continue
        thread = event.get("thread_id")
        if isinstance(thread, str) and THREAD_ID_RE.fullmatch(thread):
            return thread
        return None
    return None


class Tokens(NamedTuple):
    """One request's, one thread's or one model's token counts."""

    input: int = 0
    cached_input: int = 0
    cache_write: int = 0
    output: int = 0
    reasoning_output: int = 0

    def plus(self, other: "Tokens") -> "Tokens":
        """Return the sum of two counts."""
        return Tokens(
            *(mine + theirs for mine, theirs in zip(self, other, strict=True))
        )


_TOKEN_KEYS = (
    "input_tokens",
    "cached_input_tokens",
    "cache_write_input_tokens",
    "output_tokens",
    "reasoning_output_tokens",
)


def _tokens(stated: object) -> Tokens | None:
    """Return the counts one usage object states; None when it is no whole set of counts."""
    if not isinstance(stated, dict):
        return None
    counts: list[int] = []
    for key in _TOKEN_KEYS:
        count = stated.get(key)
        if (
            not isinstance(count, int)
            or isinstance(count, bool)
            or not 0 <= count <= MAX_THREAD_TOKENS
        ):
            return None
        counts.append(count)
    return Tokens(*counts)


def cost_usd(model: str, request: Tokens) -> float | None:
    """Price one request by its model's table entry; None for a model the table lacks or counts that do not add up.

    Cached input and cache writes are taken as parts of the input count, an
    assumption the stored records neither state nor contradict.
    """
    rates = PRICES.get(model)
    fresh = request.input - request.cached_input - request.cache_write
    if rates is None or fresh < 0:
        return None
    price = rates.long if request.input > SHORT_CONTEXT_TOKENS else rates.short
    return (
        fresh * price.input
        + request.cached_input * price.cached_input
        + request.cache_write * price.cache_write
        # Reasoning tokens are part of the output count.
        + request.output * price.output
    ) / TOKENS_PER_PRICE_UNIT


@dataclass
class ModelSum:
    """The requests one model served, their tokens and their price."""

    requests: int = 0
    long_context_requests: int = 0
    tokens: Tokens = field(default_factory=Tokens)
    # Absent once one request has no price.
    cost: float | None = 0.0

    def add(self, model: str, request: Tokens) -> None:
        """Count one request."""
        self.requests += 1
        self.long_context_requests += request.input > SHORT_CONTEXT_TOKENS
        self.tokens = self.tokens.plus(request)
        price = cost_usd(model, request)
        self.cost = None if self.cost is None or price is None else self.cost + price

    def merge(self, other: "ModelSum") -> None:
        """Count another sum's requests."""
        self.requests += other.requests
        self.long_context_requests += other.long_context_requests
        self.tokens = self.tokens.plus(other.tokens)
        self.cost = (
            None if self.cost is None or other.cost is None else self.cost + other.cost
        )


@dataclass(frozen=True)
class Thread:
    """What one thread file states: whose it is, and what each model served it."""

    thread_id: str | None
    session_id: str | None
    role: str | None
    by_model: dict[str, ModelSum]


def _thread_records(path: Path) -> Iterator[tuple[str, dict[str, Any]]]:
    """Yield the kind and payload of each thread, request and count record of a thread file."""
    with path.open(encoding="utf-8", errors="replace") as handle:
        for line in handle:
            # Most lines are conversation content; only three kinds count.
            if META not in line and REQUEST not in line and TOKEN_COUNT not in line:
                continue
            try:
                record = json.loads(line)
            # Deeply nested JSON exhausts the parser's recursion.
            except (ValueError, RecursionError):
                continue
            payload = record.get("payload") if isinstance(record, dict) else None
            if isinstance(payload, dict):
                yield str(record.get("type")), payload


def _running_total(payload: dict[str, Any]) -> Tokens | None:
    """Return the thread total one count record states; None when it states none."""
    info = payload.get("info")
    return _tokens(info.get("total_token_usage")) if isinstance(info, dict) else None


@dataclass
class _Scan:
    """What a pass over one thread file has gathered."""

    meta: dict[str, Any] | None = None
    by_model: dict[str, ModelSum] = field(default_factory=dict)
    total: Tokens = field(default_factory=Tokens)

    def take(self, kind: str, payload: dict[str, Any]) -> bool:
        """Count one record and return whether it read as expected."""
        if kind == META:
            # An agent's file repeats its parent's record after its own.
            if self.meta is None:
                self.meta = payload
        elif kind == EVENT and payload.get("type") == TOKEN_COUNT:
            # The total runs over the thread: the last one stated holds.
            self.total = _running_total(payload) or self.total
        elif kind == REQUEST:
            request = _tokens(payload.get("usage"))
            model = payload.get("model")
            if request is None or not isinstance(model, str) or self.meta is None:
                return False
            if payload.get("thread_id") == self.meta.get("id"):
                self.by_model.setdefault(model, ModelSum()).add(model, request)
        return True


def read_thread(path: Path) -> Thread | None:
    """Read one thread file; None when it is no regular file, large, unreadable, states no thread, or its requests do not add up to its total."""
    scan = _Scan()
    try:
        # The session can write its own store: a link, a pipe or a device
        # under a thread file's name is not read.
        status = path.lstat()
        if not stat.S_ISREG(status.st_mode) or status.st_size > MAX_THREAD_FILE_BYTES:
            return None
        if not all(scan.take(kind, payload) for kind, payload in _thread_records(path)):
            return None
    except OSError:
        return None
    if scan.meta is None:
        return None
    summed = Tokens()
    for model_sum in scan.by_model.values():
        summed = summed.plus(model_sum.tokens)
    # Two records of one thread that disagree mean one of them was misread.
    if summed != scan.total:
        return None
    # The root thread's id is the session id of every thread it started.
    session = scan.meta.get("session_id", scan.meta.get("id"))
    role = scan.meta.get("agent_role")
    thread = scan.meta.get("id")
    return Thread(
        thread if isinstance(thread, str) else None,
        session if isinstance(session, str) else None,
        role if isinstance(role, str) else None,
        scan.by_model,
    )


@dataclass(frozen=True)
class ModelUsage:
    """The tokens one model served over the run, and their price."""

    requests: int
    # Requests past the short-context bound, priced at the long-context rate.
    long_context_requests: int
    input_tokens: int
    cached_input_tokens: int
    cache_write_input_tokens: int
    output_tokens: int
    reasoning_output_tokens: int
    cost_usd: float | None


@dataclass(frozen=True)
class Usage:
    """The tokens of one run, by model, over the root thread and its agents."""

    threads: int
    # The role of each agent thread, in name order.
    roles: tuple[str, ...]
    by_model: dict[str, ModelUsage]
    # The sum over the models; absent when one of them has no price.
    cost_usd: float | None


def _total_size(files: list[Path]) -> int:
    """Return the bytes the named files hold, links not followed; past any bound when one cannot be read."""
    try:
        return sum(path.lstat().st_size for path in files)
    except OSError:
        return MAX_STORE_BYTES + 1


def thread_files(state: Path, root_id: str) -> list[Path] | None:
    """Return the files of the one store that holds a root thread; None when it holds anything but thread files within the bounds."""
    stores = {
        found.parents[4]
        for found in state.glob(f"*/{SESSIONS}/*/*/*/rollout-*{root_id}.jsonl")
    }
    if len(stores) != 1:
        return None
    files = [path for path in (stores.pop() / SESSIONS).rglob("*") if not path.is_dir()]
    # The store is one project's, and a run's project is fresh, so every
    # thread in it belongs to this root. A file that is no thread file means
    # a reading of the store would be wrong.
    if (
        not files
        or len(files) > MAX_THREAD_FILES
        or not all(path.match(THREAD_FILE) for path in files)
    ):
        return None
    if _total_size(files) > MAX_STORE_BYTES:
        return None
    return files


def read_usage(
    state: Path, root_id: str, agents: frozenset[str] = frozenset()
) -> Usage | None:
    """Sum the stored token usage of a root thread and its agents; None when the store does not read whole.

    `agents` names the threads the session stream showed starting: each must
    have its file, so a missing one never passes as a lower sum.
    """
    files = thread_files(state, root_id)
    if files is None:
        return None
    # A thread that does not read, or one of another root, means the sum
    # would be wrong.
    threads = [read_thread(path) for path in files]
    known = [thread for thread in threads if thread is not None]
    if len(known) != len(threads) or any(t.session_id != root_id for t in known):
        return None
    # One file per thread: a thread stored twice would be counted twice.
    ids = [t.thread_id for t in known]
    if len(set(ids)) != len(ids) or root_id not in ids or not agents <= set(ids):
        return None
    sums: dict[str, ModelSum] = {}
    for thread in known:
        for model, model_sum in thread.by_model.items():
            sums.setdefault(model, ModelSum()).merge(model_sum)
    by_model = {
        model: ModelUsage(
            total.requests,
            total.long_context_requests,
            *total.tokens,
            None if total.cost is None else round(total.cost, 4),
        )
        for model, total in sorted(sums.items())
    }
    costs = [total.cost for total in sums.values()]
    priced = [cost for cost in costs if cost is not None]
    return Usage(
        threads=len(known),
        roles=tuple(sorted(t.role for t in known if t.role is not None)),
        by_model=by_model,
        cost_usd=round(sum(priced), 4) if costs and len(priced) == len(costs) else None,
    )


@dataclass(frozen=True)
class Caps:
    """The session's wall-clock limit, the one cap Codex leaves to the runner."""

    time_limit_minutes: int


def codex_argv(prompt: str, model: str) -> list[str]:
    """Build the headless codex-dev command for one session."""
    argv = [
        "codex-dev",
        # Nobody answers a prompt in a headless run. The launcher adds its own
        # sandbox setting: the container is the boundary.
        "--ask-for-approval",
        "never",
        "exec",
        # The project's .codex/ files load in a trusted project only, and a
        # hook runs only once trusted: the workspace is the runner's own.
        "--trust",
        "--dangerously-bypass-hook-trust",
        "--json",
        "--model",
        model,
    ]
    return [*argv, prompt]


def spend_of(usage: Usage | None) -> Spend:
    """Return a run's price, models and stored counts in the form a run folder records."""
    if usage is None:
        return Spend(None, (), None)
    return Spend(usage.cost_usd, tuple(usage.by_model), asdict(usage))


def record_timing(
    recording: Recording, root_id: str | None, usage: Usage | None
) -> None:
    """Write a recorded run's timing record from the thread files of its root."""
    # A store that did not read whole gave no usage to hold the timing to.
    if root_id is None or usage is None:
        return
    recording.timing(
        lambda: codex_reading(thread_files(CODEX_STATE, root_id) or []),
        cost_tokens({"usage": asdict(usage)}),
    )


def run_task(
    task: Task,
    caps: Caps,
    setup: Setup,
    destination: Destination,
) -> dict[str, Any]:
    """Run one task on Codex and return the result record; a recording is given the run folder's parts as they arise."""
    cfg = load_config()
    model, trial = setup
    out_dir, recording = destination.out_dir, destination.recording
    workdir, log = out_dir / "work", out_dir / "run.log"
    make_workspace(cfg, resolve_base(cfg, offline=True), workdir)
    if recording:
        recording.workspace_made(workdir)
    install_harness(
        workdir,
        log,
        TOOLS,
        source=harness_source(recording.version) if recording else REPO,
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
    result.update(
        run_session(
            codex_argv(session_prompt(task.prompt, trial), model),
            workdir,
            out_dir,
            Deadline(caps.time_limit_minutes * 60),
        )
    )
    if recording:
        recording.after_session(
            workdir, log, stopped=bool(result["stopped"]), egress=out_dir / EGRESS_FILE
        )
    ledger = workdir / ".scratch" / "handoff.jsonl"
    stream = out_dir / "session.jsonl"
    # A file past the bound is not read. Its reading is absent, never the
    # empty reading a quiet session would give.
    result["ledger"] = None if oversized(ledger) else asdict(read_ledger(ledger))
    # A session that was not stopped may still write its workspace.
    result["route"] = trial_route(installed, workdir) if result["stopped"] else None
    result["session"] = None if oversized(stream) else asdict(read_session(stream))
    root_id = root_thread_id(stream)
    # A session that was not stopped may still write its thread files.
    usage = (
        read_usage(CODEX_STATE, root_id, agent_thread_ids(stream))
        if root_id and result["stopped"]
        else None
    )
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
        record_timing(recording, root_id, usage)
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
        description="Run one frozen eval task on Codex CLI, outside the trend."
    )
    parser.add_argument("--task", required=True, help="task id under evals/tasks/")
    parser.add_argument(
        "--version",
        help="a tagged harness version: install it and record the run folder"
        " (default: the working tree's harness, kept local)",
    )
    parser.add_argument("--time-limit-minutes", type=int, default=120)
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
        print(f"run_codex: unknown task {args.task}", file=sys.stderr)
        return 2
    with one_run_at_a_time(f"run_codex.py {args.task}"), ending_signals_unwind():
        return _run(args, tasks[args.task])


def _run(args: argparse.Namespace, task: Task) -> int:
    """Run the task with the bench held, and print where the result lives."""
    caps = Caps(args.time_limit_minutes)
    trial = named_trial(args)
    recording = None
    if args.version:
        # Before the scratch folder exists: a refused version leaves nothing.
        version = tagged_version(args.version, trial)
        harness_source(version)
        recording = open_recording(
            Tool("codex", "codex-dev", CODEX_DEV_HOME),
            version,
            task,
            Conditions(args.model, caps.time_limit_minutes, TOOLS),
        )
    stamp = datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%dT%H%M%SZ")
    out_dir = CODEX_RUNS / f"{stamp}-{args.task}"
    out_dir.mkdir(parents=True)
    print(f"run_codex: {out_dir}", flush=True)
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
