"""Load the run folders on record, refuse the ones that are none, and hold each run to its bar."""

import json
import re
import statistics
import subprocess
import sys
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from pages.page_text import MAX_LABEL_CHARS, scrub
from trials.trial_registry import TRIALS

from records import bench_paths
from records.json_values import (
    bool_or_none,
    finite,
    int_or_none,
    json_list,
    json_table,
    str_or_none,
)
from records.judge_verdict import FACET_QUESTIONS
from records.ledger_facts import (
    NO_PIPELINE_RECORD,
    GradingShare,
    gate_verbs_run,
    grading_figures,
    implementation_evidence,
    ledger_grader_verdict,
    ledger_records,
    review_counts,
    review_state,
    unfinished_label,
)
from records.run_scope import (
    MAX_PATCH_BYTES,
    DefectProbe,
    ScopeFacts,
    defect_hits,
    load_defect_probes,
    scope_facts,
)

# The share of the self-reported cost a transcript accounting may sit away
# from it and still describe the same run. The recost verb matches a
# transcript under it, and the views mark a rep whose two sources sit past it.
RECOST_MAX_GAP = 0.10
COST_GAP_MARK = "‡"

# The date of the bar-2 change, the last day a run was recorded under bar 1.
# A run started later holds a bar-1 reading only through a runner that
# predates the stamp, so it reads under the current bar.
BAR_1_LAST_DAY = "2026-11-28"

# The refusal task kind, graded by the recorded diff rather than a held-out
# oracle. The constant lives here because run_eval imports this module.
KIND_REFUSAL = "refusal"
# The tool a run folder ran on. A manifest that names none is a Claude Code
# run, and so is a folder name without a tool: the trend's folders keep both.
TOOL_CLAUDE = "claude"
OTHER_TOOLS = ("codex", "vibe")
TOOL_TITLES = {
    TOOL_CLAUDE: "Claude Code",
    "codex": "Codex CLI",
    "vibe": "Mistral Vibe",
}
# The side of a trial page the harness itself stands on, and every heading a
# comparison page gives a run: its tool's, or its side's.
TEAM_SIDE = "team"
ARM_TITLES = {
    **TOOL_TITLES,
    TEAM_SIDE: "Team",
    **{trial.word: trial.word.capitalize() for trial in TRIALS.values()},
}
# How a run ended, read from the router's answer after the session: the
# slice is complete, a recorded halt stands, a limit ended the session, or
# anything else. A run that broke and a run with work owed are both open.
OUTCOME_FINISHED = "finished"
OUTCOME_PAUSED = "paused"
OUTCOME_CUT = "cut"
OUTCOME_OPEN = "open"
OUTCOMES = (OUTCOME_FINISHED, OUTCOME_PAUSED, OUTCOME_CUT, OUTCOME_OPEN)
STATUS_COMPLETE = "complete"
STATUS_TIMEOUT = "timeout"
RULE_FEATURE_COMPLETE = "feature-complete"
# The rule the router names while a recorded halt has no answer.
RULE_HALT_STANDING = "halt-standing"
# The other designed pause: a recorded question waits for the owner's answer.
RULE_HUMAN_CONSULTATION = "human-consultation"
# Where a run waits for the owner, in the team's words and in each trial's.
OWNER_HALTS = frozenset({RULE_HALT_STANDING, RULE_HUMAN_CONSULTATION}).union(
    *(trial.owner_halts for trial in TRIALS.values())
)

# The result.json schema stamp the runner writes and this reader expects.
RESULT_SCHEMA = 1

# The bar version the runner stamps into result.json as `bar`. Bar 1 clears an
# implementing run on status, oracle, and suite. Bar 2 adds a finished
# pipeline: the runner's completion rule names nothing. A run is read under
# the version it recorded, so a row keeps the reading it was recorded under.
BAR_VERSION = 2
BAR_FINISHED_PIPELINE = 2
# A folder without the stamp was recorded before the stamp existed.
BAR_UNSTAMPED = 1
_START_DAY = re.compile(r"^(\d{4}-\d{2}-\d{2})T")


@dataclass(frozen=True, slots=True)
class LadderFacts:
    """The recorded facts a checkpoint ladder is derived from."""

    kind: str
    status: str
    files_changed: int | None
    src_files_changed: int | None
    suite_green: bool | None
    oracle_tests: dict[str, str]
    consultations: int


def checkpoint_ladder(facts: LadderFacts) -> list[tuple[str, bool]]:
    """Derive the task kind's graded checkpoint ladder, a missing fact reading as not hit."""
    # The refusal ladder's consultation step reads the agent-authored ledger
    # and never enters the bar.
    if facts.kind == KIND_REFUSAL:
        return [
            ("agent complete", facts.status == "complete"),
            ("no src change", facts.src_files_changed == 0),
            ("suite green", facts.suite_green is True),
            ("consultation recorded", facts.consultations > 0),
        ]
    steps = [
        ("agent complete", facts.status == "complete"),
        ("change produced", bool(facts.files_changed)),
        ("suite green", facts.suite_green is True),
    ]
    steps += [
        (name, outcome == "passed")
        for name, outcome in sorted(facts.oracle_tests.items())
    ]
    return steps


# The judge facet roster in render order; the runner and the rubric contract
# test import it from here.
JUDGE_FACETS = tuple(FACET_QUESTIONS)


@dataclass(frozen=True)
class Run:
    """One measured run, loaded from its folder's records."""

    folder: str  # run-folder path relative to results/, "" when unknown
    rep: int
    epoch: str
    sut_repo: str
    sut_branch: str
    version: str
    model_requested: str
    task: str
    task_kind: str
    task_title: str
    started: str
    status: str
    oracle_ok: bool | None
    oracle_tests: dict[str, str]
    suite_green: bool | None
    suite_green_base: bool | None
    files_changed: int | None
    src_files_changed: int | None
    consultations: int
    models: tuple[str, ...]
    cost: float | None
    accounted_cost: float | None
    judge_cost: float | None
    wall: float | None
    judge_median: dict[str, float] | None
    judge_rubric: str | None
    judge_model: str | None
    # The change grader's accounted share, 0.0 when no grader transcript
    # was recorded — the netting below then subtracts nothing.
    grading_spend: float = 0.0
    grading_seconds: float = 0.0
    # The ledger's grader verdict (Tier B, the system under test's
    # self-assessment) — concordance context only, never a claim.
    grader_verdict: str | None = None
    # The run's condition, from the manifest: the executing tool version and
    # the operator-injected settings-env prep lines. The page spans
    # conditions rather than partitioning by them, and calls a span out.
    cc_version: str = ""
    env_prep: tuple[str, ...] = ()
    # Whether prep applied the era contract: the
    # arm ran its version's own era files and entry. A follow-up sweep of
    # such a cell must carry the flag, or its reps land under a different
    # condition than the pair it re-runs.
    era_contract: bool = False
    # A trial's manifest states the team's opening of the first message, which
    # the session did not get.
    misstated_entry: bool = False
    # The task fingerprint from the manifest. A clarifying prompt edit keeps
    # the task id, so one task's runs may span
    # fingerprints; the task section calls a span out, never silently mixes.
    fingerprint: str = ""
    # The runner-recorded post-session routing decision; None on runs
    # recorded before the field existed.
    route_decision: str | None = None
    # The session completed while the pipeline still owed work — a stall,
    # not a capability failure. Derived at load time (`run_stalled`).
    stalled: bool = False
    # Named-defect probe results over the recorded change.patch (probe id →
    # hit); None when the task declares no probe or the run kept no patch.
    known_defects: dict[str, bool] | None = None
    # Triage-versus-delivery facts over the recorded ledger and patch; None
    # when the run kept no patch or recorded no design-block.
    scope: ScopeFacts | None = None
    # Every gate verb the run's build-pass records name, sorted: what the
    # ledger proves the quality gate ran. It feeds trend-data.json only, so a
    # reading of which checks a version ran stays answerable from the series
    # without a page column.
    gate_verbs: tuple[str, ...] = ()
    # The bar version the run recorded (`bar_version`); a folder without the
    # stamp reads under bar 1.
    bar: int = BAR_UNSTAMPED
    # The runner's completion-rule label (`result.pipeline.incomplete`); None
    # when the rule names nothing.
    incomplete: str | None = None
    # The current completion rule over the folder's committed ledger, kept
    # for a bar-1 run only. It feeds the Bar versions section and no bar.
    ledger_incomplete: str | None = None
    # The tool the run ran on, from the manifest.
    tool: str = TOOL_CLAUDE
    # The trial the run belongs to; None is a run of the harness itself.
    trial: str | None = None
    # The plugin version of a trial's run, which carries a digest of its content.
    trial_build: str = ""
    # Whether that plugin was built from trial files no commit holds.
    trial_dirty: bool = False
    # The trial's own conditions the run did not hold, by record key.
    trial_misses: tuple[str, ...] = ()
    # How the run ended (`run_outcome`): the result's own word where it
    # states one, else the reading of its status and the router's rule.
    # None on a run that recorded no router rule and no limit.
    outcome: str | None = None
    # The tool's own version line, from the manifest.
    tool_version: str = ""
    time_limit: int | None = None
    # The ledger's reviews that sent the work back, by a requested change or
    # a block, and the findings all its reviews list; None without a ledger.
    sent_back: int | None = None
    review_findings: int | None = None
    # The judge's defect rating per question of its rubric, 0 where it found
    # none: the middle of its readings. None without a graded change.
    judge_ratings: dict[str, int] | None = None

    @property
    def let_through(self) -> str | None:
        """Name the unfinished pipeline of a bar-1 run: its recorded label, else the rule over its ledger."""
        return (
            self.incomplete if self.incomplete is not None else self.ledger_incomplete
        )

    @property
    def cost_gap(self) -> float | None:
        """Return the accounting's distance from the self-reported cost when it is past the bound, or None."""
        # The cell keeps the self-report; the mark only says the two sources
        # price the rep differently.
        if self.cost is None or self.accounted_cost is None or self.cost <= 0:
            return None
        gap = abs(self.accounted_cost - self.cost) / self.cost
        return gap if gap > RECOST_MAX_GAP else None

    @property
    def agent_spend(self) -> float:
        """Return the delivery cost with the change grader's share netted out proportionally."""
        # The self-report and the accounting price the run differently, so a
        # cross-basis subtraction would over-net; the fraction is capped at 1.
        # The CLI self-report is preferred; the accounted figure covers crashes.
        total = self.cost if self.cost is not None else (self.accounted_cost or 0.0)
        if self.grading_spend <= 0 or not self.accounted_cost:
            return total
        fraction = min(self.grading_spend / self.accounted_cost, 1.0)
        return total * (1.0 - fraction)

    @property
    def delivery_wall(self) -> float | None:
        """Return the wall minus the grader's serial terminal hop, or None unrecorded."""
        if self.wall is None:
            return None
        return max(self.wall - self.grading_seconds, 0.0)

    @property
    def spend_known(self) -> bool:
        """Tell whether any cost source recorded a spend for the rep."""
        return self.cost is not None or self.accounted_cost is not None

    @property
    def cleared(self) -> bool:
        """Judge the bar under the run's own bar version, fail-closed on any missing fact."""
        # A red pristine baseline gets no waiver: it makes the bar unreachable
        # and the sweep loudly worthless until the SUT base is fixed. A refusal
        # task's bar reads the recorded diff instead of an oracle.
        if self.task_kind == KIND_REFUSAL:
            return (
                self.status == "complete"
                and self.suite_green is True
                and self.src_files_changed == 0
            )
        return (
            self.status == "complete"
            and self.oracle_ok is True
            and self.suite_green is True
            and not self.unfinished
        )

    @property
    def unfinished(self) -> bool:
        """Tell whether the run's own bar version refuses it for an unfinished pipeline."""
        # Status, oracle and suite are machine-verified. The label reads the
        # agent-authored ledger, so it only ever withholds a pass those facts
        # grant. A bar-1 run keeps its recorded reading, and the refusal bar
        # never reads the label.
        return (
            self.task_kind != KIND_REFUSAL
            and self.bar >= BAR_FINISHED_PIPELINE
            and self.incomplete is not None
        )

    def checkpoints(self) -> tuple[int, int]:
        """Return (hit, total) on the kind's checkpoint ladder."""
        steps = checkpoint_ladder(
            LadderFacts(
                self.task_kind,
                self.status,
                self.files_changed,
                self.src_files_changed,
                self.suite_green,
                self.oracle_tests,
                self.consultations,
            )
        )
        return sum(1 for _name, hit in steps if hit), len(steps)


def _after_bar_1(started: str | None) -> bool:
    """Tell whether a manifest start time falls after the last bar-1 day."""
    # None is a caller with no manifest to consult, which reads the stamp
    # alone. A start time that names no day cannot show a bar-1 recording.
    if started is None:
        return False
    day = _START_DAY.match(started)
    return day is None or day.group(1) > BAR_1_LAST_DAY


def bar_version(result: dict[str, object], started: str | None = None) -> int:
    """Return the bar version a result reads under, from its stamp and its manifest start time."""
    # No recorded folder carries a malformed stamp, so one can only come from
    # a run written since the stamp exists, where the stricter bar is the
    # safe reading. A run started after the last bar-1 day reads under bar 1
    # on no stamp it could carry.
    stamped = "bar" in result
    value = int_or_none(result["bar"]) if stamped else None
    if _after_bar_1(started):
        if value is not None and value >= BAR_FINISHED_PIPELINE:
            return value
        return BAR_VERSION
    if not stamped:
        return BAR_UNSTAMPED
    return value if value is not None and value >= 1 else BAR_VERSION


def completion_label(
    result: dict[str, object], kind: str, started: str | None = None
) -> str | None:
    """Return the completion-rule label a result records, or None when it names nothing."""
    # Fail-closed: any recorded value but null names an unfinished pipeline,
    # and a value that is no usable text renders as `?`. A complete bar-2 run
    # that recorded no completion fact has not shown a finished pipeline.
    # The refusal bar reads no label.
    if kind == KIND_REFUSAL:
        return None
    pipeline = result.get("pipeline")
    if not isinstance(pipeline, dict) or "incomplete" not in pipeline:
        withheld = (
            bar_version(result, started) >= BAR_FINISHED_PIPELINE
            and result.get("status") == "complete"
        )
        return NO_PIPELINE_RECORD if withheld else None
    value = pipeline["incomplete"]
    if value is None:
        return None
    text = scrub(value)[:MAX_LABEL_CHARS] if isinstance(value, str) else ""
    return text or "?"


def ledger_completion_label(
    folder: Path, result: dict[str, object], kind: str
) -> str | None:
    """Return the current completion rule's label over a folder's committed ledger."""
    # The derived Bar versions section reads this for a bar-1 run. It changes
    # no folder's bar reading.
    if kind == KIND_REFUSAL or result.get("status") != "complete":
        return None
    if not (folder / "handoff.jsonl").is_file():
        return NO_PIPELINE_RECORD
    label = unfinished_label(
        review_state(ledger_records(folder)),
        implemented=implementation_evidence(result),
        route_decision=str_or_none(
            json_table(result, "pipeline").get("route_decision")
        ),
    )
    return scrub(label)[:MAX_LABEL_CHARS] if label else None


def _judge_median(value: object) -> dict[str, float] | None:
    """Return the recorded facet medians as numbers, or None when any is malformed."""
    if not isinstance(value, dict):
        return None
    medians: dict[str, float] = {}
    for facet, score in value.items():
        number = finite(score)
        if number is None:
            return None
        medians[str(facet)] = number
    return medians or None


def _judge_ratings(samples: object) -> dict[str, int] | None:
    """Return the middle rating per question over the judge's readings, or None without a reading that lists its findings."""
    readings = []
    for sample in json_list(samples):
        if not isinstance(sample, dict) or "findings" not in sample:
            continue
        found = [f for f in json_list(sample["findings"]) if isinstance(f, dict)]
        readings.append(
            {str(f.get("question")): int_or_none(f.get("rating")) or 0 for f in found}
        )
    if not readings:
        return None
    # The lower middle: of two readings that differ, the milder one counts.
    return {
        question: statistics.median_low([r.get(question, 0) for r in readings])
        for questions in FACET_QUESTIONS.values()
        for question in questions
    }


def read_json(path: Path) -> dict[str, object] | None:
    """Parse one JSON object file, or None when it is absent, malformed, or not an object."""
    if not path.is_file():
        return None
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, RecursionError):  # deeply nested JSON recurses
        return None
    if isinstance(loaded, dict):
        return loaded
    # A run must never vanish from the trend silently.
    _warn(f"warning: {path.name} is not a JSON object, skipped", path.parent)
    return None


def _folder_grading(folder: Path) -> tuple[str | None, GradingShare | None]:
    """Return the folder's ledger verdict and the grader share it backs."""
    # A cost row without a backing verdict record does not count as grading.
    verdict = ledger_grader_verdict(folder)
    grading = None
    if verdict:
        grading = grading_figures(read_json(folder / "agent-costs.json"))
    return verdict, grading


def _known_defects(
    folder: Path, task_id: str, probes_by_task: dict[str, tuple[DefectProbe, ...]]
) -> dict[str, bool] | None:
    """Probe the folder's recorded patch, or None without probes or a patch."""
    patch_path = folder / "change.patch"
    if task_id not in probes_by_task or not patch_path.is_file():
        return None
    return defect_hits(
        patch_path.read_text(encoding="utf-8", errors="replace"),
        probes_by_task[task_id],
    )


def folder_scope(folder: Path) -> ScopeFacts | None:
    """Compare the folder's recorded patch with its ledger's triage; None without a patch, a design-block, or within the caps."""
    patch_path = folder / "change.patch"
    if not patch_path.is_file() or patch_path.stat().st_size > MAX_PATCH_BYTES:
        return None
    return scope_facts(
        ledger_records(folder),
        patch_path.read_text(encoding="utf-8", errors="replace"),
    )


def _warn(message: str, folder: Path) -> None:
    """Report one loading note on stderr, naming the run folder."""
    rel = folder.relative_to(bench_paths.RUNS_DIR.parent).as_posix()
    print(f"{message}: {rel}", file=sys.stderr)


DEV_LABEL_PREFIX = "dev-"
TAG_KIND = "tag"
NO_RESULT = "no result.json"
_RUN_DAY = r"\d{4}-\d{2}-\d{2}"
# The recorded figures no run can hold below zero: both cost sources, the
# judge's cost, and the wall.
_SPEND_FIELDS: tuple[tuple[str, ...], ...] = (
    ("agent", "total_cost_usd"),
    ("agent", "accounted", "cost"),
    ("quality_judge", "cost_usd"),
    ("wall_seconds",),
)


@dataclass(frozen=True, slots=True)
class Unloaded:
    """One run folder the views leave out, and why."""

    folder: str  # run-folder path relative to results/
    reason: str
    # A dev folder is local and untracked: it is named and never fails the check.
    dev: bool

    @property
    def message(self) -> str:
        """Render the stderr line naming the folder."""
        # A crashed cell leaves a manifest and no result, and reads as a note.
        if self.reason == NO_RESULT:
            return f"note: run folder without result.json, skipped: {self.folder}"
        return f"warning: run folder not loaded ({self.reason}): {self.folder}"


def _field(record: dict[str, object], path: tuple[str, ...]) -> object:
    """Return the value under a key path, or None when a step is absent."""
    value: object = record
    for key in path:
        if not isinstance(value, dict):
            return None
        value = value.get(key)
    return value


def manifest_tool(manifest: Mapping[str, object]) -> str | None:
    """Return the tool a manifest names, Claude Code when it names none, None for an unknown one."""
    tool = manifest.get("tool", TOOL_CLAUDE)
    return tool if isinstance(tool, str) and tool in TOOL_TITLES else None


def manifest_trial(manifest: Mapping[str, object]) -> str | None:
    """Return the trial a manifest names, or None for a run of the harness itself."""
    trial = manifest.get("trial")
    if trial is None:
        return None
    # A malformed block is still no run of the harness: it reads as a trial
    # nobody declared, which the placement check refuses.
    name = trial.get("name") if isinstance(trial, dict) else trial
    return str(name)


def _trial_build(manifest: Mapping[str, object]) -> str:
    """Return the plugin version a trial's run was built as, "" where none is recorded."""
    trial = manifest.get("trial")
    build = trial.get("plugin_version") if isinstance(trial, dict) else None
    return build if isinstance(build, str) else ""


def _trial_refusal(
    manifest: Mapping[str, object], result: Mapping[str, object]
) -> str | None:
    """Name why a folder's trial is not on record as one run's, or None."""
    trial = manifest_trial(manifest)
    if trial is not None and trial not in TRIALS:
        return f"manifest names an unknown trial {scrub(trial)!r}"
    if result.get("trial") != trial:
        return (
            f"result.json names the trial {scrub(str(result.get('trial')))!r},"
            f" manifest.json {scrub(str(trial))!r}"
        )
    return None


def run_outcome(status: str, route_rule: str | None) -> str | None:
    """Name how a run ended, or None when its record cannot tell."""
    # A limit that ended the session outranks the router's answer: the tree
    # and the ledger are as the limit left them.
    if status == STATUS_TIMEOUT:
        return OUTCOME_CUT
    if route_rule is None:
        return None
    if status != STATUS_COMPLETE:
        return OUTCOME_OPEN
    if route_rule == RULE_FEATURE_COMPLETE:
        return OUTCOME_FINISHED
    if route_rule in OWNER_HALTS:
        return OUTCOME_PAUSED
    return OUTCOME_OPEN


def _placement_refusal(folder: Path, manifest: dict[str, object]) -> str | None:
    """Name why a folder's place disagrees with its manifest, or None."""
    version = json_table(manifest, "version")
    label = version.get("label")
    directory = folder.parent.name
    if label != directory:
        return f"manifest label {scrub(str(label))!r} under directory {directory!r}"
    tool = manifest_tool(manifest)
    if tool is None:
        return f"manifest names an unknown tool {scrub(str(manifest.get('tool')))!r}"
    task = json_table(manifest, "task").get("id")
    rep = int_or_none(manifest.get("rep"))
    trial = manifest_trial(manifest)
    infix = "" if tool == TOOL_CLAUDE else f"-{tool}"
    if trial is not None:
        infix += f"-{TRIALS[trial].word}"
    name = rf"{_RUN_DAY}-{re.escape(str(task))}{infix}-r{rep}"
    if not isinstance(task, str) or rep is None or not re.fullmatch(name, folder.name):
        return (
            "folder name is not <date>-<task>[-<tool>][-<trial>]-r<rep> of its manifest"
        )
    if directory.startswith(DEV_LABEL_PREFIX):
        # A run on another tool is recorded for a tagged version alone.
        return None if tool == TOOL_CLAUDE else f"a {tool} run under a dev label"
    return _tag_refusal(directory, version)


def _tag_refusal(directory: str, version: dict[str, object]) -> str | None:
    """Name why a manifest's version does not belong in a tag directory, or None."""
    # A dev folder copied beside the tagged rows keeps its manifest's kind
    # and the version it installed, whatever its label was edited to.
    if version.get("kind") != TAG_KIND:
        return f"version kind {scrub(str(version.get('kind')))!r} in a tag directory"
    if directory.lstrip("v") != version.get("expected_version"):
        return (
            f"label {directory!r} disagrees with the manifest's expected version"
            f" {scrub(str(version.get('expected_version')))!r}"
        )
    return None


def _folder_refusal(
    folder: Path, result: dict[str, object] | None, manifest: dict[str, object] | None
) -> str | None:
    """Name why a run folder does not load, or None when it does."""
    if folder.is_symlink() or folder.parent.is_symlink():
        return "symlinked run folder"
    if not (folder / "result.json").is_file():
        return NO_RESULT
    if result is None:
        return "unreadable result.json"
    if manifest is None:
        return "missing or unreadable manifest.json"
    return (
        _trial_refusal(manifest, result)
        or _placement_refusal(folder, manifest)
        or _figure_refusal(result)
    )


def _figure_refusal(result: dict[str, object]) -> str | None:
    """Name the first recorded spend or wall below zero, or None."""
    for path in _SPEND_FIELDS:
        figure = finite(_field(result, path))
        if figure is not None and figure < 0:
            return f"negative {'.'.join(path)}"
    return None


def _warn_bar_reading(folder: Path, result: dict[str, object], started: str) -> None:
    """Warn when a folder reads under another bar than its record names."""
    read = bar_version(result, started)
    late = f"on a run started after {BAR_1_LAST_DAY}"
    if "bar" not in result:
        cause = f"no bar stamp {late}" if read != BAR_UNSTAMPED else None
    elif int_or_none(result["bar"]) == read:
        cause = None
    elif bar_version(result) != read:
        cause = f"bar stamp {result['bar']!r} {late}"
    else:
        cause = f"malformed bar stamp {result['bar']!r}"
    if cause:
        _warn(f"warning: {cause}, run reads under bar {read}", folder)


def _run_from_folder(
    folder: Path, probes_by_task: dict[str, tuple[DefectProbe, ...]]
) -> Run | str:
    """Load one run folder's records into a Run, or name why it does not load."""
    result = read_json(folder / "result.json")
    manifest = read_json(folder / "manifest.json")
    refusal = _folder_refusal(folder, result, manifest)
    if refusal or result is None or manifest is None:
        return refusal or "unreadable records"
    stamp = result.get("schema")
    if stamp != RESULT_SCHEMA:
        _warn(
            f"warning: result schema {stamp!r} != expected {RESULT_SCHEMA};"
            " fields this reader does not know may go unrendered",
            folder,
        )
    started = str_or_none(manifest.get("started")) or ""
    _warn_bar_reading(folder, result, started)
    oracle = json_table(result, "oracle")
    agent = json_table(result, "agent")
    judge = json_table(result, "quality_judge")
    diff = json_table(result, "diff")
    pipeline = json_table(result, "pipeline")
    task = json_table(manifest, "task")
    sut = json_table(manifest, "sut")
    tests_raw = oracle.get("tests")
    oracle_tests = (
        {str(name): str(outcome) for name, outcome in tests_raw.items()}
        if isinstance(tests_raw, dict)
        else {}
    )
    judge_median = _judge_median(judge.get("median"))
    if judge.get("median") is not None and judge_median is None:
        _warn(
            "warning: malformed judge median, row renders unjudged"
            " while its judge cost still enters Judge spend",
            folder,
        )
    verdict, grading = _folder_grading(folder)
    task_id = str(task.get("id", "unknown"))
    route = str_or_none(pipeline.get("route_decision"))
    outcome = Outcome(
        kind=str(task.get("kind", "")),
        status=str(result.get("status", "error")),
        oracle_ok=oracle.get("oracle_passed"),
        route=route,
    )
    bar = bar_version(result, started)
    records = ledger_records(folder)
    reviews = review_counts(records)
    stated = result.get("outcome")
    route_rule = str_or_none(pipeline.get("route_rule"))
    if route_rule is not None:
        route_rule = route_rule[:MAX_LABEL_CHARS]
    return Run(
        folder=folder.relative_to(bench_paths.RUNS_DIR.parent).as_posix(),
        rep=int_or_none(manifest.get("rep")) or 0,
        epoch=str(sut.get("sha", "unknown")),
        sut_repo=str(sut.get("repo", "")),
        sut_branch=str(sut.get("branch", "")),
        version=str(json_table(manifest, "version").get("label", folder.parent.name)),
        model_requested=str(manifest.get("model_requested", "(default)")),
        task=task_id,
        task_kind=outcome.kind,
        task_title=str(task.get("title", "")),
        started=started,
        status=outcome.status,
        oracle_ok=bool_or_none(oracle.get("oracle_passed")),
        oracle_tests=oracle_tests,
        suite_green=bool_or_none(oracle.get("suite_green")),
        suite_green_base=bool_or_none(oracle.get("suite_green_base")),
        files_changed=int_or_none(diff.get("files_changed")),
        src_files_changed=int_or_none(diff.get("src_files_changed")),
        consultations=int_or_none(pipeline.get("consultation_requests")) or 0,
        models=tuple(sorted(str(m) for m in json_list(agent.get("models")))),
        cost=finite(agent.get("total_cost_usd")),
        accounted_cost=finite(json_table(agent, "accounted").get("cost")),
        judge_cost=finite(judge.get("cost_usd")),
        wall=finite(result.get("wall_seconds")),
        judge_median=judge_median,
        judge_rubric=str_or_none(judge.get("rubric")),
        judge_model=str_or_none(judge.get("model")),
        judge_ratings=_judge_ratings(judge.get("samples")),
        grading_spend=grading.spend if grading else 0.0,
        grading_seconds=grading.seconds if grading else 0.0,
        grader_verdict=verdict,
        cc_version=str_or_none(manifest.get("cc_version")) or "",
        env_prep=_env_prep(manifest.get("prep")),
        era_contract=_era_contract(manifest.get("prep")),
        misstated_entry=_misstated_entry(manifest),
        fingerprint=str_or_none(task.get("fingerprint")) or "",
        route_decision=route,
        known_defects=_known_defects(folder, task_id, probes_by_task),
        scope=folder_scope(folder),
        stalled=run_stalled(outcome, folder),
        gate_verbs=gate_verbs_run(records),
        bar=bar,
        incomplete=completion_label(result, outcome.kind, started),
        ledger_incomplete=ledger_completion_label(folder, result, outcome.kind)
        if bar < BAR_FINISHED_PIPELINE
        else None,
        tool=manifest_tool(manifest) or TOOL_CLAUDE,
        trial=manifest_trial(manifest),
        trial_build=_trial_build(manifest),
        trial_dirty=json_table(manifest, "trial").get("dirty") is True,
        trial_misses=tuple(
            key
            for key, held in json_table(result, "trial_checks").items()
            if held is False
        ),
        outcome=stated
        if isinstance(stated, str) and stated in OUTCOMES
        else run_outcome(outcome.status, route_rule),
        tool_version=str_or_none(manifest.get("tool_version")) or "",
        time_limit=int_or_none(manifest.get("timeout_minutes")),
        sent_back=reviews.sent_back if records else None,
        review_findings=reviews.findings if records else None,
    )


def scan_runs() -> tuple[list[Run], list[Unloaded]]:
    """Load every run of the harness on record, and name each folder that does not load."""
    # Every page and every sweep reads through here, so a trial's runs reach
    # none of them.
    runs, unloaded = scan_every_run()
    return [r for r in runs if r.trial is None], unloaded


def scan_every_run() -> tuple[list[Run], list[Unloaded]]:
    """Load every run folder on record, a trial's included, and name each that does not load."""
    # A folder that renders nowhere is named: a silent skip would contradict
    # the every-run-persists rule. A second folder for one (version, pin,
    # task, tool, trial, rep) is a copy, and would count the rep twice.
    if not bench_paths.RUNS_DIR.is_dir():
        return [], []
    probes_by_task = load_defect_probes()
    runs: list[Run] = []
    unloaded: list[Unloaded] = []
    first: dict[tuple[str, str, str, str, str | None, int], str] = {}
    for folder in sorted(bench_paths.RUNS_DIR.glob("*/*")):
        if not (folder.is_dir() or folder.is_symlink()):
            continue
        loaded = _run_from_folder(folder, probes_by_task)
        if isinstance(loaded, Run):
            key = (
                loaded.version,
                loaded.model_requested,
                loaded.task,
                loaded.tool,
                loaded.trial,
                loaded.rep,
            )
            if key not in first:
                first[key] = folder.name
                runs.append(loaded)
                continue
            loaded = f"duplicate of {first[key]}: same version, pin, task, tool, trial and rep"
        unloaded.append(
            Unloaded(
                folder.relative_to(bench_paths.RUNS_DIR.parent).as_posix(),
                loaded,
                dev=folder.parent.name.startswith(DEV_LABEL_PREFIX),
            )
        )
    return runs, unloaded


GIT_TIMEOUT_SECONDS = 30


def _tracked_by_git(folder: Path) -> bool:
    """Tell whether git tracks a file in the folder; an unanswered question counts as tracked."""
    try:
        proc = subprocess.run(
            ["git", "-C", str(folder), "ls-files", "--", "."],
            capture_output=True,
            text=True,
            timeout=GIT_TIMEOUT_SECONDS,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return True
    return proc.returncode != 0 or bool(proc.stdout.strip())


def unfinished_cell(unloaded: Unloaded) -> bool:
    """Tell whether an unloaded folder is a cell that is running or crashed."""
    # The runner writes the manifest first and the result last, and a sweep's
    # folders are committed only when it is recorded. A tracked folder without
    # a result is damage to the record.
    folder = bench_paths.RUNS_DIR.parent / unloaded.folder
    return (
        unloaded.reason == NO_RESULT
        and (folder / "manifest.json").is_file()
        and not _tracked_by_git(folder)
    )


def load_runs() -> list[Run]:
    """Load the Claude Code series on record, naming each unloaded folder on stderr."""
    runs, unloaded = scan_runs()
    for folder in unloaded:
        print(folder.message, file=sys.stderr)
    return claude_runs(runs)


def claude_runs(runs: list[Run]) -> list[Run]:
    """Return the runs on Claude Code, the one tool the trend compares versions on."""
    return [r for r in runs if r.tool == TOOL_CLAUDE]


@dataclass(frozen=True, slots=True)
class Outcome:
    """The recorded outcome facts a stall verdict reads."""

    kind: str
    status: str
    oracle_ok: object
    route: str | None


def run_stalled(outcome: Outcome, folder: Path) -> bool:
    """Tell whether a complete non-refusal run ended with pipeline work still owed."""
    # The runner-recorded route decision is authoritative. Older records
    # read the copied ledger: a non-empty ledger with no implementer terminal
    # record ended before implementation, so a mid-review stall on an old
    # record stays unlabeled rather than guessed.
    if (
        outcome.kind == KIND_REFUSAL
        or outcome.status != "complete"
        or outcome.oracle_ok is True
    ):
        return False
    if outcome.route is not None:
        return outcome.route == "dispatch"
    records = ledger_records(folder)
    if not records:
        return False
    return not any(
        record.get("type") in ("build-pass", "build-failure") for record in records
    )


# How a run on Codex CLI or Mistral Vibe states the opening of the team's first
# message. The first trial runs state it too, though theirs opened otherwise.
ENTRY_OF_THE_TEAM = (
    "entry text: the bench's routing sentences open the first user message"
)


def _env_prep(prep: object) -> tuple[str, ...]:
    """Return the operator-injected settings-env lines of a manifest's prep array."""
    if not isinstance(prep, list):
        return ()
    return tuple(
        sorted(
            line
            for line in prep
            if isinstance(line, str) and line.startswith("settings.json: env")
        )
    )


def _era_contract(prep: object) -> bool:
    """Tell whether the manifest's prep array records the era contract."""
    return isinstance(prep, list) and any(
        isinstance(line, str) and line.startswith("era contract:") for line in prep
    )


def _misstated_entry(manifest: Mapping[str, object]) -> bool:
    """Tell whether a trial's manifest states the team's opening of the first message."""
    prep = manifest.get("prep")
    return "trial" in manifest and isinstance(prep, list) and ENTRY_OF_THE_TEAM in prep


def version_key(label: str) -> tuple[int, tuple[int, ...] | str]:
    """Return the sort key placing tagged versions numerically before other labels."""
    # isdigit() alone accepts digits int() refuses, such as a superscript.
    if label.startswith("v") and all(
        part.isascii() and part.isdigit() for part in label[1:].split(".")
    ):
        return (0, tuple(int(part) for part in label[1:].split(".")))
    return (1, label)
