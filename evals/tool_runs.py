"""tool_runs.py — record one run on Codex CLI or Mistral Vibe as a run folder.

run_codex.py and run_vibe.py each run one task on their tool. Given a tagged
version, they hand the run to this module. It writes a run folder of the
contract (README § Run folder contract) beside the Claude Code runs of that
version: the manifest before the session, then the access records, the
ledger, the router's answer, the diff, the costs, the run log and the result.

The folder name carries the tool, and the manifest names it. The session
transcript and the workspace stay under the ignored evals/.runs/. A folder
that holds host identity leaves the results tree, as a Claude Code run's
does.

Stdlib-only.
"""

import re
import shutil
import subprocess
import tempfile
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from records import ledger_facts, run_records
from records.run_records import (
    BAR_VERSION,
    ENTRY_OF_THE_TEAM,
    RESULT_SCHEMA,
    TAG_KIND,
)
from run_eval import (
    QUARANTINED_STATUSES,
    REPO,
    RUNS_DIR,
    SCRATCH,
    GradleBuild,
    Task,
    VersionRef,
    attempt_name,
    clone_tag_source,
    collect_handoff,
    consultation_requests,
    eval_definitions_dirty,
    gate_leak,
    keep_access_records,
    leak_scan,
    load_config,
    local_now,
    make_patch,
    mark_unmeasured,
    next_rep,
    now_iso,
    pipeline_incomplete,
    quarantine_reason,
    quoted_sut_stamps,
    refuse_uncommitted_trial,
    resolve_base,
    resolve_version,
    route_answer,
    run_gradle,
    sanitize_text,
    scrub,
    sh,
    sut_commit_stamps,
    trial_commit,
    write_json,
)
from sessions.timing_events import Reading, TokenTotals
from sessions.timing_record import write_timing_record
from trials.trial import Trial

SOURCES = SCRATCH / "harness-src"
QUARANTINE = SCRATCH / "quarantine"
CHANNEL = "copy"
PROBE_TIMEOUT_S = 120
PROBE_CHARS = 200
COST_BASIS = (
    "the run's tokens at the provider's API list prices, summed over the root"
    " session and its agents; no bill"
)
# The runner's word for how its session ended, as the result's status.
SESSION_STATUS = {
    "completed": run_records.STATUS_COMPLETE,
    "timeout": run_records.STATUS_TIMEOUT,
}
STATUS_ERROR = "agent-error"
# The stop reasons that name a cap of the tool. Another reason is recorded
# and leaves the run an error.
CAPS = frozenset({"deadline", "price_limit", "token_limit", "turn_limit"})
# The routing engine within a harness source, the copy the session cannot reach.
ENGINE = Path("harness") / "core" / "scripts" / "agent-team" / "handoff.py"
# A model name comes from the tool's own store, which the session can write,
# and is printed on the run page.
MODEL_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/-]{0,79}")
UNREADABLE_MODEL = "(unreadable)"


@dataclass(frozen=True)
class Tool:
    """One tool a run is recorded for: its name, its launcher, and the launcher's home."""

    name: str
    launcher: str
    home: Path


@dataclass(frozen=True)
class Conditions:
    """What one session ran under: the root model, the time limit, and the installed surfaces."""

    model: str
    time_limit_minutes: int
    surfaces: tuple[str, ...]


@dataclass(frozen=True)
class Spend:
    """What a run's stored token counts come to: the price, the models, and the counts."""

    cost_usd: float | None
    models: tuple[str, ...]
    usage: dict[str, Any] | None


@dataclass(frozen=True)
class InstalledTrial:
    """A trial as one workspace holds it: its name, the name of its content, and its engine outside the session's reach."""

    name: str
    build: str
    engine: Path


def tagged_version(spec: str, trial: Trial | None = None) -> VersionRef:
    """Resolve a version to record, with the trial built on it; a run of the working tree is refused."""
    version = resolve_version(spec)
    if version.kind != TAG_KIND:
        raise RuntimeError(
            "a recorded run names a tagged version: a run of the working tree"
            " stays local, so leave --version out"
        )
    # The label names folders under the results tree and the scratch tree,
    # so it is a tag of this repository before any of them is made.
    tag = sh(
        [
            "git",
            "-C",
            str(REPO),
            "rev-parse",
            "--verify",
            "--quiet",
            f"refs/tags/{version.label}",
        ]
    )
    if tag.returncode != 0:
        raise RuntimeError(f"no tag {version.label} in this repository")
    version = replace(version, trial=trial)
    refuse_uncommitted_trial([version])
    return version


def _source_version(src: Path) -> str | None:
    """Return the version a harness source states, or None when it states none."""
    try:
        return (src / "harness" / "VERSION").read_text(encoding="utf-8").split()[0]
    except (OSError, IndexError):
        return None


def harness_source(version: VersionRef) -> Path:
    """Return a clone of the tag's tree, made once per version and checked against the version it states."""
    src = SOURCES / version.label
    if _source_version(src) == version.expected_version:
        return src
    SOURCES.mkdir(parents=True, exist_ok=True)
    # Cloned beside its place and moved in whole, so a second runner never
    # installs from a half-written tree.
    staging = Path(tempfile.mkdtemp(prefix=f"{version.label}-", dir=SOURCES))
    try:
        clone_tag_source(version, staging)
        # Nothing installs from the bench, and its run folders are large.
        shutil.rmtree(staging / "evals", ignore_errors=True)
        stated = _source_version(staging)
        if stated != version.expected_version:
            raise RuntimeError(
                f"version attestation failed: {version.label} expects harness"
                f" version {version.expected_version}, the tag carries {stated!r}"
            )
        # Another runner may have put the same tag in place meanwhile, and
        # may be installing from it.
        if _source_version(src) != version.expected_version:
            shutil.rmtree(src, ignore_errors=True)
            try:
                staging.replace(src)
            except OSError:
                # The other runner's tree arrived between the check and
                # the move.
                if _source_version(src) != version.expected_version:
                    raise
    finally:
        shutil.rmtree(staging, ignore_errors=True)
    return src


def _plain_names(value: object) -> object:
    """Return a usage reading with every name of another shape than a model's replaced."""
    # The reading comes from the tool's own store, which the session writes.
    if isinstance(value, str):
        return value if MODEL_NAME.fullmatch(value) else UNREADABLE_MODEL
    if isinstance(value, Mapping):
        return {_plain_names(str(k)): _plain_names(v) for k, v in value.items()}
    if isinstance(value, list | tuple):
        return [_plain_names(item) for item in value]
    return value


def tool_version(tool: Tool) -> str:
    """Ask the launcher for the tool's version line."""
    # The launcher mounts the folder it starts in, so it starts in an empty one.
    with tempfile.TemporaryDirectory(dir=SCRATCH) as empty:
        try:
            probe = sh(
                [tool.launcher, "--version"], cwd=Path(empty), timeout=PROBE_TIMEOUT_S
            )
        except (OSError, subprocess.SubprocessError) as error:
            return sanitize_text(scrub(f"(probe failed: {error})"))[:PROBE_CHARS]
    lines = [line.strip() for line in probe.stdout.splitlines() if line.strip()]
    if probe.returncode == 0 and lines:
        return sanitize_text(scrub(lines[-1]))[:PROBE_CHARS]
    return scrub(f"(probe failed: exit {probe.returncode})")


def _head_sha() -> str:
    """Return the short commit the eval definitions are read at."""
    return sh(["git", "-C", str(REPO), "rev-parse", "--short", "HEAD"]).stdout.strip()


@dataclass
class Recording:
    """One run folder being written, from its manifest to its result."""

    tool: Tool
    version: VersionRef
    task: Task
    run_name: str
    attempt: str
    out_dir: Path
    manifest: dict[str, Any]
    pipeline: dict[str, Any] = field(default_factory=dict)
    diff: dict[str, int] | None = None
    suite_green: bool | None = None
    sut_stamps: frozenset[str] = frozenset()
    trial: InstalledTrial | None = None
    # What a collection step could not read, by step; the run is recorded
    # with the rest.
    unread: dict[str, str] = field(default_factory=dict)

    def installed(
        self,
        baseline: str,
        intake_note: str | None,
        trial: InstalledTrial | None = None,
    ) -> None:
        """Record the baseline commit, the seeded intake and the trial's build in the manifest."""
        self.manifest["baseline_sha"] = baseline
        self.trial = trial
        if trial is not None:
            self.manifest["trial"]["plugin_version"] = (
                f"{self.version.expected_version}-{trial.build}"
            )
        if intake_note:
            self.manifest["prep"].append(intake_note)
        write_json(self.out_dir / "manifest.json", self.manifest)

    def workspace_made(self, workdir: Path) -> None:
        """Read the offsets the project's own history publishes, before any session writes to the clone."""
        self.sut_stamps = sut_commit_stamps(workdir)

    def _ledger(self, workdir: Path, log: Path) -> None:
        """Copy the ledger and read what it shows of the pipeline."""
        self.pipeline["handoff_entries"] = collect_handoff(workdir, self.out_dir, log)
        records = ledger_facts.ledger_records(self.out_dir)
        self.pipeline["grader_verdict"] = ledger_facts.ledger_grader_verdict(
            self.out_dir
        )
        self.pipeline["consultation_requests"] = consultation_requests(self.out_dir)
        self.pipeline["closing_rule"] = ledger_facts.closing_rule(records)

    def _route(self, workdir: Path) -> None:
        """Ask the router where the ledger stands."""
        # The engine of the tag's own clone reads the ledger: the copy in
        # the workspace is the session's to change.
        # A trial's engine was copied out before the session began.
        engine = (
            self.trial.engine
            if self.trial is not None
            else harness_source(self.version) / ENGINE
        )
        if not engine.is_file():
            raise RuntimeError(f"{self.version.label} holds no engine {engine.name}")
        route, rule = route_answer(workdir, engine)
        self.pipeline["route_decision"] = route
        self.pipeline["route_rule"] = rule

    def _diff(self, workdir: Path) -> None:
        """Record the session's change against the baseline."""
        self.diff = make_patch(
            workdir, str(self.manifest["baseline_sha"]), self.out_dir
        )

    def step(self, name: str, step: Callable[[], None]) -> None:
        """Run one collection step; a step that breaks is named and the run is kept."""
        try:
            step()
        except Exception as error:  # noqa: BLE001 — a paid run is recorded with what could be read
            self.unread[name] = scrub(sanitize_text(str(error)))[:PROBE_CHARS]

    def after_session(
        self, workdir: Path, log: Path, *, stopped: bool, egress: Path | None = None
    ) -> None:
        """Collect what the session left: the access records, the ledger, the router's answer, and the diff."""
        # The file the launcher wrote for this session alone; a run without a
        # launcher names none.
        if egress is not None:
            self.step(
                "access records", lambda: keep_access_records(egress, self.out_dir)
            )
        # A container that was not removed may still write: a ledger or a
        # tree read now could change under the read.
        if not stopped:
            return
        self.step("ledger", lambda: self._ledger(workdir, log))
        self.step("router", lambda: self._route(workdir))
        # Before the suite and the held-out test, which write into the tree.
        self.step("diff", lambda: self._diff(workdir))

    def suite(self, build: GradleBuild) -> None:
        """Run the project's suite on the tree the session left."""

        def run() -> None:
            self.suite_green = (
                run_gradle(build, ["test"], "suite run (post-agent)") == 0
            )

        self.step("suite", run)

    def timing(self, read: Callable[[], Reading], stated: TokenTotals) -> None:
        """Write the run's timing record from what its session records show, held to the tokens the run's usage states."""

        def write() -> None:
            write_timing_record(self.out_dir, read(), stated)

        self.step("timing", write)

    def _oracle(self, measured: Mapping[str, Any] | None) -> dict[str, Any]:
        """Return the oracle block of the result, with the suite beside it."""
        # A refusal task holds out no test, and a tree that could still
        # change was not measured: both leave every fact unrecorded.
        oracle: dict[str, Any] = (
            dict(measured)
            if measured is not None
            else {
                "gradle_exit": None,
                "tests": {},
                "passed": 0,
                "total": 0,
                "unexpected_cases": 0,
                "oracle_passed": None,
            }
        )
        oracle["suite_green"] = self.suite_green
        # No pristine suite run precedes the session on these tools.
        oracle["suite_green_base"] = None
        return oracle

    def _result(self, run: Mapping[str, Any], spend: Spend) -> dict[str, Any]:
        """Build the result record from the runner's own record and what was collected."""
        capped = run.get("stop_reason") in CAPS
        status = (
            run_records.STATUS_TIMEOUT
            if capped
            else SESSION_STATUS.get(str(run.get("status")), STATUS_ERROR)
        )
        result: dict[str, Any] = {
            "schema": RESULT_SCHEMA,
            "bar": BAR_VERSION,
            "run": self.run_name,
            "status": status,
            "wall_seconds": run.get("wall_seconds"),
            # The priced tokens are an accounting, never the tool's own
            # report, so they sit where a Claude Code run keeps its own.
            "agent": {
                "accounted": {"cost": spend.cost_usd, "basis": COST_BASIS},
                "models": [
                    model if MODEL_NAME.fullmatch(model) else UNREADABLE_MODEL
                    for model in spend.models
                ],
            },
            "session": {
                key: run.get(key)
                for key in ("status", "exit", "stopped", "stop_reason")
            },
            "pipeline": dict(self.pipeline),
            "oracle": self._oracle(run.get("oracle")),
        }
        result.update(self._trial_named())
        if self.diff is not None:
            result["diff"] = self.diff
        if not run.get("stopped"):
            mark_unmeasured(result)

        # A ledger line that is no object breaks this reading alone: the run
        # keeps what was measured.
        def completion() -> None:
            result["pipeline"]["incomplete"] = pipeline_incomplete(
                self.out_dir, self.task.kind, result
            )

        self.step("completion", completion)
        if self.unread:
            result["unread"] = dict(self.unread)
        result["outcome"] = (
            run_records.run_outcome(status, self.pipeline.get("route_rule"))
            or run_records.OUTCOME_OPEN
        )
        return result

    def _trial_named(self) -> dict[str, str]:
        """Return the result's name of the trial, nothing for a run of the harness itself."""
        trial = self.version.trial
        return {} if trial is None else {"trial": trial.name}

    def close(self, run: Mapping[str, Any], spend: Spend, log: Path) -> Path | None:
        """Write the costs, the run log and the result; return the folder, or None when it left the tree."""
        result = self._result(run, spend)
        if spend.usage is not None:
            write_json(
                self.out_dir / "agent-costs.json",
                {
                    "tool": self.tool.name,
                    "basis": COST_BASIS,
                    "total": {"cost": spend.cost_usd},
                    "models": result["agent"]["models"],
                    "usage": _plain_names(spend.usage),
                },
            )
        if log.is_file():
            shutil.copy2(log, self.out_dir / "run.log")
        return self._finish(result)

    def fail(self, error: BaseException, log: Path) -> Path | None:
        """Record a run that broke before its result: the error, and whatever was collected."""
        result: dict[str, Any] = {
            "schema": RESULT_SCHEMA,
            "bar": BAR_VERSION,
            "run": self.run_name,
            "status": "error",
            "error": scrub(sanitize_text(str(error))),
            "outcome": run_records.OUTCOME_OPEN,
            **self._trial_named(),
        }
        if log.is_file():
            shutil.copy2(log, self.out_dir / "run.log")
        return self._finish(result)

    def _finish(self, result: dict[str, Any]) -> Path | None:
        """Stamp and write the result, then hold the folder to the host-identity scan."""
        result["finished"] = now_iso()
        quoted = quoted_sut_stamps(self.out_dir, self.sut_stamps)
        if quoted:
            result["sut_quoted_stamps"] = quoted
        write_json(self.out_dir / "result.json", result)
        leaks = leak_scan(self.out_dir, self.sut_stamps)
        if not leaks and result["status"] not in QUARANTINED_STATUSES:
            return self.out_dir
        if leaks:
            gate_leak(result, leaks)
            write_json(self.out_dir / "result.json", result)
        held = QUARANTINE / self.version.label / self.attempt
        shutil.rmtree(held, ignore_errors=True)
        held.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(self.out_dir), str(held))
        print(
            f"  -> {quarantine_reason(result, leaks)}"
            " — folder held under evals/.runs/quarantine/, not committed"
        )
        return None


# A trial has no coordinator, so its first message leaves out the routing
# sentences that ENTRY_OF_THE_TEAM states.
ENTRY_OF_A_TRIAL = (
    "entry text: one sentence that names the rules file opens the first user message"
)


@dataclass(frozen=True)
class Destination:
    """Where a run lands: its scratch folder, and its run folder when it is recorded."""

    out_dir: Path
    recording: Recording | None = None


def _trial_block(version: VersionRef) -> dict[str, Any]:
    """Return the manifest's trial block before the install, which adds the build; empty for the harness itself."""
    if version.trial is None:
        return {}
    commit, dirty = trial_commit(version.trial)
    return {
        "trial": {
            "name": version.trial.name,
            "baseline": version.label,
            "sha": commit or None,
            "dirty": dirty,
        }
    }


def open_recording(
    tool: Tool, version: VersionRef, task: Task, conditions: Conditions
) -> Recording:
    """Claim the run's repetition, create its folder, and write the manifest before any step runs."""
    cfg = load_config()
    base_sha = resolve_base(cfg, offline=True)
    word = "" if version.trial is None else f"-{version.trial.word}"
    cell = f"{task.id}-{tool.name}{word}"
    rep = next_rep(version.label, cell)
    started = local_now()
    run_name = f"{started.date().isoformat()}-{cell}-r{rep}"
    out_dir = RUNS_DIR / version.label / run_name
    out_dir.mkdir(parents=True)
    manifest: dict[str, Any] = {
        "schema": RESULT_SCHEMA,
        "run": run_name,
        "tool": tool.name,
        **_trial_block(version),
        "version": {
            "label": version.label,
            "kind": version.kind,
            "expected_version": version.expected_version,
            "channel": CHANNEL,
        },
        "task": {
            "id": task.id,
            "kind": task.kind,
            "title": task.title,
            "fingerprint": task.fingerprint(),
        },
        "rep": rep,
        "sut": {
            "repo": cfg.sut_repo,
            "branch": cfg.sut_branch,
            "sha": base_sha,
            "offline": True,
        },
        "eval_definitions": {"sha": _head_sha(), "dirty": eval_definitions_dirty()},
        "model_requested": conditions.model,
        "timeout_minutes": conditions.time_limit_minutes,
        "tool_version": tool_version(tool),
        "exec_mode": tool.launcher,
        "prompt": task.prompt,
        "prep": [
            f"{CHANNEL} channel, tool surfaces: {', '.join(conditions.surfaces)}",
            ENTRY_OF_THE_TEAM if version.trial is None else ENTRY_OF_A_TRIAL,
        ],
        "started": now_iso(),
    }
    write_json(out_dir / "manifest.json", manifest)
    return Recording(
        tool=tool,
        version=version,
        task=task,
        run_name=run_name,
        attempt=attempt_name(run_name, started),
        out_dir=out_dir,
        manifest=manifest,
    )
