#!/usr/bin/env python3
"""Materialize the harness runtime into a consumer project, and report what the install did not produce.

    harness/materialize.py <stack> <target-dir> [--no-verify] [--fresh] [--dry-run | --show-plan]
    harness/materialize.py record-extension <target-dir> <runtime-path>
    harness/materialize.py record-tools <target-dir> [--show]
    harness/materialize.py record-suites <target-dir> <ignored|committed> [--show]

The producer-side installer: a byte-identical copy of harness/core/ then
harness/stacks/<stack>/, limited to the tool surfaces and the channel the
target declares, followed by the refreshes of the harness-owned lines in the
project's files. A legacy CLAUDE.md is folded into AGENTS.md: planned before
the install, renamed after it. Claude Code's copy of the skills,
.claude/skills, is rewritten from .agents/skills, or removed where the tools
hold no Claude Code; a project file found there alone stops the install. It
never deletes otherwise: extras are reported for the /materialize skill to
classify. A project whose installed harness is older than the upgrade floor
stops before the first write; --fresh installs over it.
Stdlib only.
"""

import sys

# This check runs on an interpreter older than the code targets. Everything
# down to the exit stays within what such an interpreter parses and imports.
if sys.version_info < (3, 11):  # noqa: UP036  # pragma: no cover
    sys.stderr.write(
        "materialize.py: needs Python 3.11 or later, found "
        f"{sys.version.split()[0]} at {sys.executable}. "
        "Install Python 3.11 or later and put it first on the PATH.\n"
    )
    raise SystemExit(2)

import json
import re
import subprocess
import tomllib
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from types import ModuleType
from typing import Protocol

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import skills_tree  # noqa: E402
import upgrade_floor  # noqa: E402
import write_guard  # noqa: E402
from registry import (  # noqa: E402
    ENGINE_DIR,
    FAILURE_EXIT,
    HOOK_DIRS,
    RULES_FILE,
    STACKS,
    SUITE_MODES,
    SUITES_GITIGNORE_BLOCK,
    SUITES_IGNORED,
    TOOLS,
    USAGE_EXIT,
    HarnessLayout,
    LayoutError,
    load_module,
    logical_abspath,
    marketplace_excludes,
    read_harness_layout,
    runtime_files,
    shown,
    shown_line,
    shown_path,
    text_and_newline,
    unsafe_extension_path,
)
from retired_paths import covered, read_manifest  # noqa: E402

USAGE = (
    "usage: materialize.py <stack> <target-dir> [--no-verify] [--fresh] "
    "[--dry-run | --show-plan]\n"
    "       materialize.py record-extension <target-dir> <runtime-path>\n"
    "       materialize.py record-tools <target-dir> [--show]\n"
    "       materialize.py record-suites <target-dir> <ignored|committed> [--show]"
)
MATERIALIZE_ARGS = 3
RECORD_EXTENSION_ARGS = 4
RECORD_TOOLS_ARGS = (3, 4)
RECORD_SUITES_ARGS = (4, 5)
HARNESS_HEADER = re.compile(r"^[ \t]*\[[ \t]*harness[ \t]*\][ \t]*(#.*)?$")
TABLE_HEADER = re.compile(r"^[ \t]*\[")
HARNESS_ANCHOR_KEY = re.compile(r"^[ \t]*(channel|spec_version)[ \t]*=")
EXTENSIONS_LINE = re.compile(r"^extensions = \[.*\]$")
VERB_ARGS = 2
DIAGNOSTIC_LINES = 5
SUITES_DIR = f"{ENGINE_DIR}/tests/"
FORMER_ROUTER = "scripts/handoff.py"
LEDGER_PATH = ".scratch/handoff.jsonl"
RETIRED_NOTE = "  [retired — harness/retired-paths.txt]"

# Extras paths come from the target's filesystem, so a control character is
# stripped before the path reaches the operator's terminal.
_CTRL_RE = re.compile(r"[\x00-\x1f\x7f-\x9f]")
# Suite output is target-influenced: C0 controls (minus tab), DEL, and C1 are
# the escape-sequence alphabet.
_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]")
_SGR_RE = re.compile(r"\x1b\[[0-9;]*m")


class MaterializeError(Exception):
    """A failure materialize reports on stderr and exits on with its code."""

    def __init__(self, code: int, message: str, *, verbatim: bool = False) -> None:
        """Carry the exit code and the message; verbatim writes the message as is."""
        super().__init__(message)
        self.code = code
        self.message = message
        self.verbatim = verbatim


def report(message: str) -> None:
    """Write a message to stderr, each of its lines as plain text."""
    # The values a message carries are made plain where it is built; this
    # holds a line that carried one as it came.
    print("\n".join(shown_line(line) for line in message.split("\n")), file=sys.stderr)


def _printable(text: str) -> str:
    # Line separators and direction marks are dropped with the control bytes.
    return "".join(ch for ch in _CTRL_RE.sub("", text) if ch.isprintable())


@dataclass(frozen=True, slots=True)
class Install:
    """One install resolved against its target: the stack, the channel, and the surfaces in scope."""

    stack: str
    target: Path
    channel: str
    tools: list[str]
    prefixes: list[str]
    # What the project said about the installed test suites; None when it
    # has not, and then nothing about them changes.
    suites: str | None = None

    @property
    def skills(self) -> skills_tree.SkillsFolders:
        """Return where this project's skills sit, by its tools."""
        return skills_tree.folders_for(self.tools)

    @property
    def home(self) -> str:
        """Return the skills folder the install writes into."""
        return self.skills.home


def runtime_dirs() -> list[str]:
    """Return the harness-owned runtime directories, derived from the doctor's runtime roster."""
    # The roster entries whose last segment has no extension. These trees are
    # wholly harness-owned, so scanning them for extras never touches a
    # project-owned file.
    doctor = _load_by_path(
        "harness_doctor",
        HERE / "core" / ENGINE_DIR / "doctor.py",
        "so the install stopped after the runtime was written: leftover files "
        "were not looked for and the suites did not run.",
    )
    return [p for p in doctor.RUNTIME_PATHS if "." not in p.rsplit("/", 1)[-1]]


def read_layout(target: Path) -> tuple[list[str] | None, str]:
    """Read the declared tools and channel from the target's layout; an unreadable layout fails loud."""
    layout = _harness_layout(target)
    return layout.tools, layout.channel


def _harness_layout(target: Path) -> HarnessLayout:
    # Defaulting silently would install the full runtime into a marketplace
    # or single-tool project whose declaration just went unreadable.
    try:
        return read_harness_layout(target)
    except LayoutError as exc:
        raise MaterializeError(
            FAILURE_EXIT,
            f"materialize: {exc.cause}, so nothing was changed. {exc.action}",
        ) from None


def resolve_tools(target: Path, declared: list[str] | None) -> list[str]:
    """Return the tool surfaces to install: the declared set, else claude and the present ones."""
    # An existing install keeps its surfaces and never gains one on upgrade.
    # No optional tool is pre-selected, so a bare target gets claude alone.
    if declared:
        return declared
    tools = ["claude"]
    tools.extend(
        tool
        for tool, row in TOOLS.items()
        if tool != "claude" and (target / row["agents_dir"]).is_dir()
    )
    return tools


def excluded_prefixes(tools: list[str], channel: str) -> list[str]:
    """Return the runtime path prefixes an install leaves out for these tools and this channel."""
    # .claude/hooks/ is installed for every tool set. The project's
    # .claude/settings.json, which init scaffolds whatever the tools, registers
    # its scripts, and the doctor fails a registration without its script.
    # Vibe and Codex register two of the scripts in their own hook files.
    prefixes = [
        p
        for tool, row in TOOLS.items()
        if tool not in tools
        for p in row["surfaces"]
        if p != HOOK_DIRS["claude"]
    ]
    if channel == "marketplace":
        prefixes.extend(marketplace_excludes())
        # The plugin lists the engines alone, and its checks refuse an engine
        # folder that holds a file the list does not name.
        prefixes.append(SUITES_DIR)
    return prefixes


def _install_pairs(stack: str, prefixes: list[str]) -> Iterator[tuple[str, Path]]:
    # One enumeration serves the copy and the plan, so the preview cannot
    # drift from the copy it previews; the stack layer comes last and wins.
    # A prefix names a path of the harness tree. The path yielded is the one
    # in the project: a skill lands in the home.
    for layer in ("core", f"stacks/{stack}"):
        src = HERE / layer
        if not src.is_dir():
            continue
        for rel in runtime_files(src):
            if any(rel.startswith(p) for p in prefixes):
                continue
            yield skills_tree.placed(rel), src / rel


def install(stack: str, target: Path, prefixes: list[str]) -> tuple[set[str], int]:
    """Copy core then the stack layer into the target; return the installed set and the copy count."""
    installed: set[str] = set()
    copied = 0
    for rel, src in _install_pairs(stack, prefixes):
        dest = target / rel
        write_guard.mkdir(dest.parent, parents=True, exist_ok=True)
        write_guard.copy(src, dest)
        installed.add(rel)
        copied += 1
    return installed, copied


def plan_install(
    stack: str, target: Path, prefixes: list[str]
) -> tuple[list[str], list[str]]:
    """Return the (created, overwritten) paths a real install would produce, judged against the disk once."""
    created: list[str] = []
    overwritten: list[str] = []
    seen: set[str] = set()
    for rel, _src in _install_pairs(stack, prefixes):
        if rel in seen:
            continue
        seen.add(rel)
        (overwritten if (target / rel).exists() else created).append(rel)
    return sorted(created), sorted(overwritten)


class RulesFileMigration(Protocol):
    """The planned migration the loaded script returns; only the rename is read here."""

    @property
    def rename(self) -> Path | None:
        """Return the legacy file that becomes AGENTS.md, or None."""


def _load_migration() -> ModuleType:
    # The migration is a script the plugin also bundles; loading it gives the
    # plan as a value, so nothing here parses its report lines.
    return _load_by_path(
        "migrate_rules_file",
        HERE / "rules-file" / "migrate-rules-file.py",
        "so nothing was installed.",
    )


def _gitcall() -> ModuleType:
    # The engines' git module owns every git argument list and its
    # environment, so a target's configuration starts no program.
    return _load_by_path(
        "harness_gitcall",
        HERE / "core" / ENGINE_DIR / "gitcall.py",
        "so git was not asked whether it ignores the extension; the layout "
        "file records it.",
        "run the same command again",
    )


def _load_by_path(
    name: str, script: Path, undone: str, then: str = "run materialize again"
) -> ModuleType:
    module = load_module(name, script)
    if module is None:
        raise MaterializeError(
            FAILURE_EXIT,
            f"materialize: {script} could not be loaded, {undone} Restore the "
            f"file in the clone of the reference, then {then}.",
        )
    return module


def plan_rules_file(target: Path) -> tuple[RulesFileMigration, list[str]]:
    """Return the rules-file migration and its report lines, refusing a target it cannot fold."""
    # A target with two authored rules files is refused here, before the
    # first write, so it is never left half-installed.
    migration_script = _load_migration()
    try:
        migration: RulesFileMigration = migration_script.plan(target)
    except migration_script.MigrationError as exc:
        raise MaterializeError(
            FAILURE_EXIT,
            f"materialize: {exc.cause}, so nothing was installed. {exc.action}",
        ) from None
    lines = [
        _printable(line) for line in migration_script.report_lines(target, migration)
    ]
    return migration, lines


def migrate_rules_file(target: Path, migration: RulesFileMigration) -> None:
    """Apply a planned rules-file migration."""
    migration_script = _load_migration()
    try:
        migration_script.migrate(target, migration)
    except migration_script.MigrationError as exc:
        raise MaterializeError(
            FAILURE_EXIT,
            f"materialize: {exc.cause}, so the rules-file migration did not "
            f"run; the runtime is installed. {exc.action}",
        ) from None
    except OSError as exc:
        raise MaterializeError(
            FAILURE_EXIT,
            f"materialize: the rules-file migration stopped on an error "
            f"({exc}), and a symlink it planned to remove may be gone; the "
            "runtime is installed. Run materialize again.",
        ) from None


def _rules_file_after(target: Path, migration: RulesFileMigration) -> bool:
    return migration.rename is not None or (target / RULES_FILE).is_file()


def show_plan(plan: Install) -> int:
    """Print what a real materialize would change, and write nothing."""
    # The delete decision stays the /materialize skill's: extras are named as
    # candidates only.
    created, overwritten = plan_install(plan.stack, plan.target, plan.prefixes)
    produced = set(created) | set(overwritten)
    moves = _plan_skills(plan, produced)
    extras = sorted(
        scan_present(
            plan.target,
            _scanned_dirs(),
            former_layout=on_former_layout(plan.target),
        )
        - produced
    )
    print(
        f"plan stack={plan.stack} channel={plan.channel} tools={' '.join(plan.tools)} "
        f"→ {shown_path(plan.target)} (dry run — nothing written)"
    )
    print(f"  create:    {len(created)} runtime file(s)")
    print(f"  overwrite: {len(overwritten)} runtime file(s) (harness-owned; replaced)")
    excluded = ", ".join(dict.fromkeys(plan.prefixes))
    print(f"  excluded surfaces (not installed here): {excluded or 'none'}")
    print(
        f"  extras:    {len(extras)} file(s) the harness did not produce "
        "(kept; /materialize classifies)"
    )
    # The chapter rewrite is the one edit that can overwrite project content
    # placed inside a harness-owned chapter, so the plan names it.
    migration, planned = plan_rules_file(plan.target)
    for line in planned:
        print(f"  migrate:   {line}")
    if _rules_file_after(plan.target, migration):
        print(
            "  refresh:   AGENTS.md managed chapters (harness-owned regions rewritten)"
        )
    print("  refresh:   .gitignore runtime paths, .claude/settings.json keys (ensured)")
    for line in _skills_plan_lines(plan, moves):
        print(f"  skills:    {line}")
    retired = read_manifest()
    for label, rels in (
        ("create", created),
        ("overwrite", overwritten),
        ("extras", extras),
    ):
        print(f"--- plan {label}: {len(rels)} ---")
        for rel in rels:
            print(_extra_line(rel, retired) if label == "extras" else rel)
    print("--- end plan ---")
    return 0


def _plan_skills(plan: Install, produced: set[str]) -> skills_tree.Settle:
    # Off the copy and manifest channels the plugin supplies the skills, and
    # the project's folders are left as they are.
    if plan.channel == "marketplace":
        return skills_tree.Settle(plan.home)
    try:
        return skills_tree.plan_settle(plan.target, plan.skills, produced)
    except skills_tree.SkillsTreeError as exc:
        raise MaterializeError(FAILURE_EXIT, f"materialize: {exc}") from None


def _skills_plan_lines(plan: Install, moves: skills_tree.Settle) -> list[str]:
    if plan.channel == "marketplace":
        return []
    lines = [f"the skills sit in {plan.home}"]
    if moves.carried:
        lines.append(f"{len(moves.carried)} project file(s) carried to {plan.home}")
        lines.extend(f"  carried {skills_tree.shown(rel)}" for _, rel in moves.carried)
    lines.extend(
        f"{former} removed (no Claude Code among the tools)" for former in moves.removed
    )
    if plan.skills.mirror is not None:
        lines.append(f"{plan.skills.mirror} rewritten as a copy of {plan.home}")
    lines.extend(skills_tree.copy_lines(moves, plan.skills.mirror))
    return lines


def _scanned_dirs() -> list[str]:
    # Claude Code's copy holds the project's own skills a second time; the
    # home alone is scanned for extras.
    return [d for d in runtime_dirs() if d != skills_tree.rule().CLAUDE_SKILLS]


def _extra_line(rel: str, retired: list[str]) -> str:
    # A path the retired-paths manifest covers is a known orphan the skill
    # removes without archaeology; an unannotated extra keeps the judgment path.
    note = RETIRED_NOTE if covered(_as_shipped(rel), retired) else ""
    return f"{_printable(rel)}{note}"


def _as_shipped(rel: str) -> str:
    # The manifest names a skill by its path in the harness tree.
    home = f"{skills_tree.rule().SHARED_SKILLS}/"
    if not rel.startswith(home):
        return rel
    return f"{skills_tree.rule().CLAUDE_SKILLS}/{rel[len(home) :]}"


def on_former_layout(target: Path) -> bool:
    """Return whether the project still keeps the harness engines in scripts/ itself."""
    # The former router marks such an install, and every released router
    # names the ledger path. Without it every file in scripts/ is the
    # project's, whatever its name. An install that stopped after its copy
    # still holds the router, so the engine directory decides nothing.
    router = target / FORMER_ROUTER
    try:
        return router.is_file() and LEDGER_PATH in router.read_text(
            encoding="utf-8", errors="replace"
        )
    except OSError:
        return False


def scan_present(target: Path, dirs: list[str], *, former_layout: bool) -> set[str]:
    """Return every file under the runtime dirs and the retired dirs, and each retired file."""
    # __pycache__ artifacts are excluded by the runtime walk, matching the
    # doctor. A retired directory is no longer a runtime dir, so it is
    # scanned on its own, or a retired tool surface would persist unreported.
    present: set[str] = set()
    for d in dirs:
        root = target / d
        if not root.is_dir():
            continue
        present.update(f"{d}/{rel}" for rel in runtime_files(root))
    for entry in read_manifest():
        if entry.endswith("/") and (target / entry).is_dir():
            present.update(f"{entry}{rel}" for rel in runtime_files(target / entry))
    # A file the manifest retires by name is an older install's leftover,
    # wherever it sits. In scripts/ that holds only while the former router
    # is there: without it a file there is the project's, and a retired
    # name on it is a coincidence.
    for entry in read_manifest():
        if entry.endswith("/") or not (target / entry).is_file():
            continue
        if entry.startswith("scripts/") and not former_layout:
            continue
        # Claude Code's copy repeats the home, whose scan names the file.
        if _is_copy_of_home(target, entry):
            continue
        present.add(entry)
    return present


def _is_copy_of_home(target: Path, entry: str) -> bool:
    rules = skills_tree.rule()
    return (
        entry.startswith(f"{rules.CLAUDE_SKILLS}/")
        and (target / rules.SHARED_SKILLS).is_dir()
    )


def run_refresh(script: Path, *args: str | Path) -> str:
    """Run a sibling refresh script and return its report line."""
    result = subprocess.run(
        [sys.executable, str(script), *[str(a) for a in args]],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise MaterializeError(result.returncode, result.stderr, verbatim=True)
    return result.stdout.strip()


def _diagnostic_tail(stderr: str, count: int = DIAGNOSTIC_LINES) -> list[str]:
    lines = [_CONTROL_CHARS.sub("", line) for line in stderr.strip().splitlines()]
    # The tail of a long report rarely holds the name of the test that failed.
    earlier = [x for x in lines[:-count] if x.startswith(("FAIL: ", "ERROR: "))]
    return earlier[:count] + lines[-count:]


# The directories whose test_ siblings run one file at a time, beside the
# hook script each covers.
HOOK_SUITE_DIRS = tuple(HOOK_DIRS.values())


def verify_runtime(target: Path, suites: list[str]) -> int:
    """Run the vendored suites this install produced and return the number of failing runs."""
    # The one lifecycle point where the runtime changes; between installs it
    # is an immutable artifact. Only the installed modules run, never the
    # target's whole tests tree, so a project-authored test never runs as a
    # suite.
    if not suites:
        print("verify: this channel installs no test suite, so none ran")
        return 0
    _purge_bytecode(target)
    script_suites = [r for r in suites if not r.startswith(HOOK_SUITE_DIRS)]
    hook_suites = [r for r in suites if r.startswith(HOOK_SUITE_DIRS)]
    failures = _run_script_suites(target, script_suites)
    failures += sum(_run_hook_suite(target, rel) for rel in sorted(hook_suites))
    if not failures:
        print(f"verified: {len(suites)} vendored suite(s) pass on this host")
    return failures


def _purge_bytecode(target: Path) -> None:
    # The guarded copy preserves mtime and size, exactly the pyc invalidation
    # key, so a pre-existing artifact would stay import-valid across the install.
    with write_guard.write_scope(target):
        for root in (target / ENGINE_DIR, *(target / d for d in HOOK_SUITE_DIRS)):
            if not root.is_dir():
                continue
            for cache in sorted(root.rglob("__pycache__")):
                # A linked cache is removed as the link: the interpreter
                # would otherwise read, and write, bytecode through it.
                if cache.is_symlink():
                    write_guard.unlink(cache)
                elif cache.is_dir():
                    write_guard.remove_tree(cache)


def _run_script_suites(target: Path, script_suites: list[str]) -> int:
    # `python -m unittest` with no module argument is `discover`, the run the
    # exact-module contract forbids; `--` keeps a module name from parsing as
    # an option. -E drops the caller's PYTHON* environment and -B keeps the
    # run from writing bytecode into the consumer's tree.
    if not script_suites:
        return 0
    modules = sorted(
        rel.removeprefix(f"{ENGINE_DIR}/").removesuffix(".py").replace("/", ".")
        for rel in script_suites
    )
    result = subprocess.run(
        [sys.executable, "-E", "-B", "-m", "unittest", "--", *modules],
        cwd=target / ENGINE_DIR,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        report(f"verify: {ENGINE_DIR}/tests suite run FAILED")
        for line in _diagnostic_tail(result.stderr):
            report(f"  {line}")
        return 1
    # Python 3.13+ colorizes unittest output under FORCE_COLOR, which -E does
    # not strip. A zero-tests run is a truncated copy that imports clean; an
    # all-skipped run (a channel-keyed setUpModule skip) is not a failure.
    plain = _SGR_RE.sub("", result.stderr)
    if not re.search(r"Ran [1-9][0-9]* tests?", plain) and not re.search(
        r"\(skipped=\d+\)", plain
    ):
        report(
            f"verify: {ENGINE_DIR}/tests suite run ran zero tests — suites empty or truncated"
        )
        return 1
    return 0


def _run_hook_suite(target: Path, rel: str) -> int:
    result = subprocess.run(
        [sys.executable, "-E", "-B", str(target / rel)],
        cwd=target,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode == 0:
        return 0
    report(f"verify: {rel} FAILED")
    for line in _diagnostic_tail(result.stderr):
        report(f"  {line}")
    return 1


def _installed_suites(installed: set[str]) -> list[str]:
    return [
        rel
        for rel in installed
        if rel.endswith(".py")
        and Path(rel).name.startswith("test_")
        and rel.startswith((f"{ENGINE_DIR}/", *HOOK_SUITE_DIRS))
    ]


def restamp_spec_version(target: Path) -> str:
    """Follow the installed manifest's spec_version in the project's layout, and report the outcome."""
    # The one harness-contract value inside the project-owned layout; a
    # missing file or declaration is reported and left to /init.
    manifest = target / "scripts" / "agent-team" / "doctor-expectations.toml"
    layout = target / "scripts" / "layout.toml"
    try:
        spec = str(tomllib.loads(manifest.read_text(encoding="utf-8"))["spec_version"])
        text, _ = text_and_newline(layout)
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError, KeyError):
        return "spec_version: layout.toml or installed manifest unreadable — left for /init"
    new_text, count = re.subn(
        r'(?m)^spec_version = ".*?"(?=\r?$)',
        f'spec_version = "{spec}"',
        text,
        count=1,
    )
    if count == 0:
        return "spec_version: no declaration in layout.toml — left for /init"
    if new_text == text:
        return f"spec_version: current ({spec})"
    with write_guard.write_scope(target):
        write_guard.write_text(layout, new_text)
    return f"spec_version: restamped to {spec}"


# Where a project-owned file named a harness script before the engines moved
# under the engine directory, and where each sits now.
VIBE_PROJECT_FILES = (".vibe/config.toml", ".vibe/hooks.toml")
LAYOUT_FILE = "scripts/layout.toml"
# The gate command of the generic stack names the script the harness ships,
# under each path it had. No other stack had one: a scripts/gate.sh there is
# the project's own gate.
FORMER_GATE = f"{ENGINE_DIR}/gate.sh"
MOVED_GATE = {
    "scripts/gate.sh": f"{ENGINE_DIR}/build-tool.sh",
    FORMER_GATE: f"{ENGINE_DIR}/build-tool.sh",
}
MOVED_SCRIPTS = {
    "scripts/handoff.py": f"{ENGINE_DIR}/handoff.py",
    "scripts/grading.py": f"{ENGINE_DIR}/grading.py",
    "scripts/changeset.py": f"{ENGINE_DIR}/changeset.py",
}


def _former_path(old: str) -> re.Pattern[str]:
    # The path as its own word from the project root: a longer path that ends
    # in the same name (tools/scripts/handoff.py, ~/.claude/hooks/x.py) is
    # another file, and stays. A leading ./ names the same root.
    return re.compile(
        rf"(?:(?<=(?<![\w./~-])\./)|(?<![\w./~-])){re.escape(old)}(?![\w-])"
    )


def move_former_paths(target: Path) -> str:
    """Rewrite the former script paths in the project's Vibe files and its gate command, and report the outcome."""
    # Vibe pre-approves a command by its path and runs a hook by its path, so
    # a former path prompts on every engine call or denies through a strict
    # hook; a gate command at the former path runs nothing. Only a path whose
    # script is installed at its new place moves, and nothing else in a file
    # changes.
    moved: list[str] = []
    plans = [(rel, MOVED_SCRIPTS) for rel in VIBE_PROJECT_FILES]
    if (target / FORMER_GATE).is_file():
        plans.append((LAYOUT_FILE, MOVED_GATE))
    with write_guard.write_scope(target):
        for rel, moves in plans:
            path = target / rel
            try:
                text, _ = text_and_newline(path)
            except (OSError, UnicodeDecodeError):
                continue
            new_text = text
            for old, new in moves.items():
                if (target / new).is_file():
                    new_text = _former_path(old).sub(new, new_text)
            if new_text != text:
                write_guard.write_text(path, new_text)
                moved.append(rel)
    return "former paths: " + (f"moved in {', '.join(moved)}" if moved else "no change")


def record_extension(target: Path, ext_path: str) -> int:
    """Record one kept project extension in the layout and, off the copy channel, re-include it in .gitignore."""
    ext_path = ext_path.strip("/")
    # The path lands verbatim in the extensions array and a .gitignore line;
    # the shared predicate rejects what could inject entries or escape the target.
    if unsafe_extension_path(ext_path):
        report(
            f"materialize: the extension path {ext_path!r} is empty, "
            "absolute, leads upwards, or carries unsafe characters, so it was "
            "not recorded. Name it as a plain path relative to the project's "
            "top folder."
        )
        return FAILURE_EXIT
    resolved = (target / ext_path).resolve()
    if not resolved.is_relative_to(target.resolve()):
        report(
            f"materialize: {ext_path} leads out of {shown_path(target)}, so it was not "
            "recorded. Name a path inside the project."
        )
        return FAILURE_EXIT
    if not (target / ext_path).exists():
        report(
            f"materialize: {ext_path} does not exist under {shown_path(target)}, so it "
            "was not recorded. Create the file first, or correct the path."
        )
        return FAILURE_EXIT
    layout = target / "scripts" / "layout.toml"
    if not layout.is_file():
        report(_no_layout(layout))
        return FAILURE_EXIT
    # The declaration is validated before the file is touched, so an abort
    # never leaves the extension half-recorded.
    _, channel = read_layout(target)
    changed = _declare_extension(layout, ext_path)
    if channel != "copy":
        if _reinclude(target, ext_path):
            changed.append(".gitignore")
        if _still_ignored(target, ext_path):
            report(
                f"materialize: git still ignores {ext_path} although "
                ".gitignore re-includes it, because a pattern there ignores "
                "a folder above it; the layout file records the extension. "
                "Write a bare dir/ pattern as dir/*. Where the runtime block "
                "ignores the folder above through its own dir/*, add two "
                "lines above the re-include: !dir/sub/ and dir/sub/*."
            )
            return FAILURE_EXIT
    state = ", ".join(changed) if changed else "already recorded"
    print(f"record-extension {shown(ext_path)}: {state}")
    return 0


def record_tools(target: Path, *, show: bool) -> int:
    """Write the missing `tools` list of a [harness] table from the surfaces on disk; show prints the line only."""
    layout = target / "scripts" / "layout.toml"
    if not layout.is_file():
        report(_no_layout(layout))
        return FAILURE_EXIT
    declared, _ = read_layout(target)
    if declared:
        print(
            f"record-tools: tools already declared ({', '.join(declared)}) — unchanged"
        )
        return 0
    text, newline = text_and_newline(layout)
    if not isinstance(tomllib.loads(text).get("harness"), dict):
        print("record-tools: no [harness] table in layout.toml — left for /init")
        return 0
    tools = resolve_tools(target, None)
    line = "tools = [" + ", ".join(f'"{tool}"' for tool in tools) + "]"
    by_hand = f"Add `{line}` to its [harness] table by hand."
    lines = text.splitlines(keepends=True)
    position = _tools_line_position(lines)
    if position is None:
        raise MaterializeError(
            FAILURE_EXIT,
            f"materialize: {shown_path(layout)} declares the harness table in a form "
            f"record-tools cannot place a line in, so nothing was written. "
            f"{by_hand}",
        )
    if show:
        print(
            f"record-tools would add to {shown_path(layout)} [harness]: {line}\n"
            "  detected from the agent directories present; a directory another "
            "tool created counts too, so correct the list before accepting it"
        )
        return 0
    new_text = _with_line(lines, position, line, newline)
    # The edited text is parsed before it lands, so a layout the insertion
    # would break stays as the project wrote it.
    try:
        written = tomllib.loads(new_text).get("harness", {}).get("tools")
    except tomllib.TOMLDecodeError as exc:
        raise MaterializeError(
            FAILURE_EXIT,
            f"materialize: adding the tools line would leave {shown_path(layout)} "
            f"invalid ({shown(exc)}), so nothing was written. {by_hand}",
        ) from None
    if written != tools:
        raise MaterializeError(
            FAILURE_EXIT,
            f"materialize: the tools line could not be added inside the "
            f"[harness] table of {shown_path(layout)}, so nothing was written. {by_hand}",
        )
    write_guard.write_text(layout, new_text, encoding="utf-8")
    print(f"record-tools: added {line}")
    return 0


def record_suites(target: Path, mode: str, *, show: bool) -> int:
    """Write the missing `suites` key of a [harness] table; show prints the line only."""
    layout = target / "scripts" / "layout.toml"
    if not layout.is_file():
        report(_no_layout(layout))
        return FAILURE_EXIT
    declared = _harness_layout(target).suites
    if declared is not None:
        print(f"record-suites: suites already declared ({declared}) — unchanged")
        return 0
    text, newline = text_and_newline(layout)
    line = f'suites = "{mode}"'
    by_hand = f"Add `{line}` to its [harness] table by hand."
    lines = text.splitlines(keepends=True)
    position = _tools_line_position(lines)
    if position is None:
        print("record-suites: no [harness] table in layout.toml — left for /init")
        return 0
    if show:
        print(f"record-suites would add to {shown_path(layout)} [harness]: {line}")
        return 0
    new_text = _with_line(lines, position, line, newline)
    # The edited text is parsed before it lands, so a layout the insertion
    # would break stays as the project wrote it.
    try:
        written = tomllib.loads(new_text).get("harness", {}).get("suites")
    except tomllib.TOMLDecodeError as exc:
        raise MaterializeError(
            FAILURE_EXIT,
            f"materialize: adding the suites line would leave {shown_path(layout)} "
            f"invalid ({shown(exc)}), so nothing was written. {by_hand}",
        ) from None
    if written != mode:
        raise MaterializeError(
            FAILURE_EXIT,
            f"materialize: the suites line could not be added inside the "
            f"[harness] table of {shown_path(layout)}, so nothing was written. {by_hand}",
        )
    write_guard.write_text(layout, new_text, encoding="utf-8")
    print(f"record-suites: added {line}")
    return 0


def _with_line(lines: list[str], position: int, line: str, newline: str) -> str:
    before = lines[:position]
    if before and not before[-1].endswith("\n"):
        before[-1] += newline
    return "".join([*before, line + newline, *lines[position:]])


def _tools_line_position(lines: list[str]) -> int | None:
    # The line lands after the table's channel and spec_version lines, or
    # under the header when it has neither; nothing else in the file moves.
    bare = [text.rstrip("\r\n") for text in lines]
    header = next(
        (i for i, text in enumerate(bare) if HARNESS_HEADER.match(text)), None
    )
    if header is None:
        return None
    position = header + 1
    for index in range(header + 1, len(bare)):
        if TABLE_HEADER.match(bare[index]):
            break
        if HARNESS_ANCHOR_KEY.match(bare[index]):
            position = index + 1
    return position


def _declare_extension(layout: Path, ext_path: str) -> list[str]:
    text, _ = text_and_newline(layout)
    declared = _declared_extensions(text)
    # Whatever form the array is written in, a path it holds is recorded.
    if declared is not None and ext_path in declared:
        return []
    by_hand = (
        "Write the key in that form, as `extensions = []` when it is "
        "absent, then run the command again."
    )
    wanted = [*(declared or []), ext_path]
    # A JSON string is a TOML basic string, so an entry the project wrote in
    # another form keeps its value.
    line = (
        "extensions = ["
        + ", ".join(json.dumps(entry, ensure_ascii=False) for entry in wanted)
        + "]"
    )
    new_text = None if declared is None else _with_extensions(text, line, wanted)
    if new_text is None:
        raise MaterializeError(
            FAILURE_EXIT,
            f"materialize: [harness] in {shown_path(layout)} has no entry of the form "
            f"`extensions = [...]` on one line, so the path was not recorded. {by_hand}",
        )
    write_guard.write_text(layout, new_text, encoding="utf-8")
    return ["layout.toml"]


def _with_extensions(text: str, line: str, wanted: list[str]) -> str | None:
    """Return the layout with its [harness] extensions line replaced, or None when no line is that key."""
    # Which line is the key of [harness] is decided by parsing the result: a
    # same-named key of another table, and a line inside a string or an array
    # over several lines, change something else and are passed over. The
    # write therefore happens only when the layout then holds the old entries
    # and the new one, and nothing else differs.
    expected = tomllib.loads(text)
    expected["harness"]["extensions"] = wanted
    lines = text.splitlines(keepends=True)
    for index, held in enumerate(lines):
        bare = held.rstrip("\r\n")
        if not EXTENSIONS_LINE.match(bare):
            continue
        candidate = "".join(
            [*lines[:index], line + held[len(bare) :], *lines[index + 1 :]]
        )
        try:
            if tomllib.loads(candidate) == expected:
                return candidate
        except tomllib.TOMLDecodeError:
            continue
    return None


def _declared_extensions(text: str) -> list[str] | None:
    try:
        harness = tomllib.loads(text).get("harness")
    except tomllib.TOMLDecodeError:
        return None
    entries = harness.get("extensions") if isinstance(harness, dict) else None
    if not isinstance(entries, list) or not all(isinstance(e, str) for e in entries):
        return None
    return entries


def _reinclude(target: Path, ext_path: str) -> bool:
    # `!<path>/` for a directory and `!<path>` for a file: a trailing slash on
    # a file path would not re-include it.
    gitignore = target / ".gitignore"
    line = f"!{ext_path}/" if (target / ext_path).is_dir() else f"!{ext_path}"
    text, newline = text_and_newline(gitignore) if gitignore.is_file() else ("", "\n")
    if line in text.splitlines():
        return False
    write_guard.write_text(
        gitignore, text.rstrip("\r\n") + newline + line + newline, encoding="utf-8"
    )
    return True


def _still_ignored(target: Path, ext_path: str) -> bool:
    # git never descends into an ignored directory, so a re-include below one
    # is silently dead. Where git
    # gives no answer, in a target outside git above all, the path counts as
    # not ignored.
    return _gitcall().is_ignored(ext_path, target) is True


@dataclass(frozen=True, slots=True)
class Request:
    """A materialize invocation as asked on the command line."""

    stack: str
    target_arg: str
    verify: bool
    dry_run: bool
    fresh: bool


def _no_layout(layout: Path) -> str:
    return (
        f"materialize: {shown_path(layout)} does not exist, so nothing was written. Run "
        "/init first, which scaffolds it."
    )


def _stopped(exc: Exception) -> str:
    return (
        f"materialize: stopped on an error ({_printable(str(exc))}); files "
        "written before it stay. Resolve what the error names, then run "
        "the command again."
    )


def _no_target(target_arg: str) -> str:
    return (
        f"materialize: the folder {_printable(target_arg)} does not exist, so "
        "nothing was written. Run it again with the project's folder."
    )


def parse_request(argv: list[str]) -> Request:
    """Read a materialize command line, rejecting a wrong shape or an unknown stack."""
    # --no-verify is for harness-internal callers, whose battery runs the
    # same suites; consumers verify by default. --dry-run (alias --show-plan)
    # is the one preview on a gitignored-runtime channel, where no git diff exists.
    verify = "--no-verify" not in argv
    dry_run = "--dry-run" in argv or "--show-plan" in argv
    # --fresh installs over a harness older than the upgrade floor: the
    # runtime is replaced and no aid for the skipped releases runs.
    fresh = upgrade_floor.FRESH_FLAG in argv
    flags = ("--no-verify", "--dry-run", "--show-plan", upgrade_floor.FRESH_FLAG)
    positional = [a for a in argv if a not in flags]
    if len(positional) != MATERIALIZE_ARGS:
        raise MaterializeError(USAGE_EXIT, USAGE)
    stack, target_arg = positional[1], positional[2]
    # Membership in the roster, not is_dir on a joined path: a slug outside
    # it would install core alone and report success, and "", "..", or an
    # absolute slug joins to a real directory an is_dir guard would admit.
    if stack not in STACKS:
        raise MaterializeError(
            USAGE_EXIT,
            f"materialize: unknown stack {stack!r}, which is not one of "
            f"{', '.join(sorted(STACKS))}, so nothing was installed. Run it "
            "again with one of those names.",
        )
    return Request(stack, target_arg, verify=verify, dry_run=dry_run, fresh=fresh)


def resolve_install(request: Request) -> Install:
    """Resolve the request against its target: the channel, the tools, and the excluded surfaces."""
    target = logical_abspath(request.target_arg)
    if not target.is_dir():
        raise MaterializeError(FAILURE_EXIT, _no_target(request.target_arg))
    # Before the layout is read: it is one of the files checked.
    _refuse_escaping_paths(target, REFRESHED_PROJECT_FILES)
    declared, channel = read_layout(target)
    tools = resolve_tools(target, declared)
    plan = Install(
        request.stack,
        target,
        channel,
        tools,
        excluded_prefixes(tools, channel),
        _harness_layout(target).suites,
    )
    # Every destination of the copy, before the first one is written.
    produced = sorted({rel for rel, _ in _install_pairs(plan.stack, plan.prefixes)})
    _refuse_escaping_paths(target, produced)
    _refuse_shipped_extensions(_harness_layout(target).extensions, produced)
    return plan


def _refuse_shipped_extensions(extensions: Iterable[str], produced: list[str]) -> None:
    # A declared extension is the project's own file, and the copy would
    # replace it with the harness's.
    # An entry is compared as the file system reads it: without `.` segments
    # and doubled slashes, and in any letter case.
    shipped = [f"{_as_shipped(rel)}/".casefold() for rel in produced]
    collide = [
        entry
        for entry in extensions
        if any(
            rel.startswith(
                f"{_as_shipped(PurePosixPath(entry).as_posix())}/".casefold()
            )
            for rel in shipped
        )
    ]
    if collide:
        raise MaterializeError(
            FAILURE_EXIT,
            f"materialize: this release ships a file at {len(collide)} path(s) "
            f"scripts/layout.toml lists under [harness] extensions, so nothing "
            f"was installed: {', '.join(_printable(entry) for entry in collide)}. "
            "Move the project's own files to another name and change the "
            "entry, or remove the entry to take the harness's files. Then run "
            "materialize again.",
        )


def materialize(request: Request) -> int:
    """Install the runtime, refresh the harness-owned lines, report the extras, and verify."""
    plan = resolve_install(request)
    # Before the plan is shown as well: a preview of an install that would
    # stop is no preview.
    _refuse_outside_window(plan.target, fresh=request.fresh)
    if request.dry_run:
        return show_plan(plan)
    migration, planned = plan_rules_file(plan.target)
    former_layout = on_former_layout(plan.target)
    produced = {rel for rel, _ in _install_pairs(plan.stack, plan.prefixes)}
    moves = _plan_skills(plan, produced)
    with write_guard.write_scope(plan.target):
        try:
            skills_lines = skills_tree.settle(plan.target, moves)
            skills_lines += skills_tree.carried_extensions(plan.target, moves)
            installed, copied = install(plan.stack, plan.target, plan.prefixes)
            mirrored = _write_mirror(plan)
        except skills_tree.SkillsTreeError as exc:
            raise MaterializeError(FAILURE_EXIT, f"materialize: {exc}") from None
    mirrored += [
        f"skills: {line}" for line in skills_tree.copy_lines(moves, plan.skills.mirror)
    ]
    print(
        f"materialized stack={plan.stack} channel={plan.channel} tools={' '.join(plan.tools)}: "
        f"{copied} file(s) into {shown_path(plan.target)}"
    )
    for line in (*skills_lines, *mirrored):
        print(line)
    migrate_rules_file(plan.target, migration)
    for line in planned:
        print(f"rules file: {line}")
    _refresh_managed_chapters(plan.target)
    _refresh_project_files(plan)
    _report_extras(plan, installed, former_layout=former_layout)
    if request.verify and verify_runtime(plan.target, _installed_suites(installed)):
        report(
            "materialize: the runtime is installed, and its test suites do "
            "not pass on this machine. Correct the failure the verify lines "
            "above name, then run materialize again."
        )
        return FAILURE_EXIT
    return 0


def _write_mirror(plan: Install) -> list[str]:
    if plan.channel == "marketplace" or plan.skills.mirror is None:
        return []
    count = skills_tree.write_mirror(plan.target, plan.skills)
    return [
        f"skills: {plan.skills.mirror} rewritten as a copy of {plan.home}, "
        f"{count} file(s) — edit skills in {plan.home}"
    ]


# The project-owned files the refreshes write in place. The copy runs under
# write_guard; these writers run as child scripts, so their paths are checked
# here, before the first write.
REFRESHED_PROJECT_FILES = (
    RULES_FILE,
    ".gitignore",
    ".claude/settings.json",
    "scripts/layout.toml",
    *VIBE_PROJECT_FILES,
)


def _refuse_outside_window(target: Path, *, fresh: bool) -> None:
    try:
        floor = upgrade_floor.read_floor(HERE / "UPGRADE-FLOOR")
    except upgrade_floor.FloorError as exc:
        raise MaterializeError(FAILURE_EXIT, f"materialize: {exc}") from exc
    verdict = upgrade_floor.check(target, floor, fresh=fresh)
    if not verdict.proceed:
        raise MaterializeError(
            upgrade_floor.OUTSIDE_WINDOW_EXIT,
            "\n".join(f"materialize: {line}" for line in verdict.lines),
        )


def _stays_inside(target: Path, rel: str, root: Path) -> bool:
    # A dangling or self-referential link is refused with the escaping ones,
    # on the path itself or on any directory above it: a write through it
    # lands where the link says, or fails mid-install.
    path = target
    for part in Path(rel).parts:
        path = path / part
        if path.is_symlink() and not path.exists():
            return False
    try:
        return path.resolve().is_relative_to(root)
    except (OSError, RuntimeError):
        return False


def _refuse_escaping_paths(target: Path, rels: Iterable[str]) -> None:
    root = target.resolve()
    for rel in rels:
        if not _stays_inside(target, rel, root):
            raise MaterializeError(
                FAILURE_EXIT,
                f"materialize: {_printable(rel)} is a broken symlink, or leads "
                "out of the project through one, so nothing was installed. "
                "Replace the symlink with a real file or directory, then run "
                "materialize again.",
            )


def _refresh_managed_chapters(target: Path) -> None:
    # AGENTS.md is the project's, but its managed chapters are harness
    # doctrine identified by heading; only those are rewritten from the single
    # source, and a missing heading is reported, never silently added.
    if not (target / RULES_FILE).is_file():
        return
    stamp = HERE / "VERSION-DATE"
    if not stamp.is_file() or not stamp.read_text(encoding="utf-8").strip():
        raise MaterializeError(
            FAILURE_EXIT,
            f"materialize: {stamp} is missing or empty, so AGENTS.md was "
            "not stamped and its chapters were not refreshed; the runtime is "
            "installed. Restore the file in the clone of the reference, then "
            "run materialize again.",
        )
    # Every release an upgrade starts from stamps the file it refreshes, so
    # the refresh keeps the chapters of an unstamped file as the project's own.
    status = run_refresh(
        HERE / "rules-file" / "refresh-chapters.py", target / RULES_FILE, HERE
    )
    for line in status.splitlines():
        print(f"managed chapters: {line}")


def _refresh_project_files(plan: Install) -> None:
    # The harness owns some lines of three project-owned files and refreshes
    # them in place; the files the project fills with judgment
    # are the /materialize skill's to reconcile.
    print(
        run_refresh(
            HERE / "refresh-gitignore.py",
            plan.target / ".gitignore",
            HERE / "init" / "core" / "gitignore-runtime.txt",
            plan.channel,
        )
    )
    _refresh_suites(plan)
    print(
        run_refresh(
            HERE / "refresh-settings.py",
            plan.target / ".claude" / "settings.json",
            HERE / "init" / "core" / ".claude" / "settings.json",
            plan.target,
        )
    )
    print(restamp_spec_version(plan.target))
    print(move_former_paths(plan.target))


def _refresh_suites(plan: Install) -> None:
    # The suites are laid down and run on every install. Only a copy-channel
    # project commits its runtime, so only there does the key decide.
    if plan.channel != "copy":
        return
    if plan.suites is None:
        print(
            "suites: undeclared — the installed suites stay as the project "
            "tracks them; record-suites writes the key"
        )
        return
    if plan.suites != SUITES_IGNORED:
        print(f"suites: {plan.suites}")
        return
    status = run_refresh(
        HERE / "refresh-gitignore.py",
        plan.target / ".gitignore",
        HERE / "init" / "core" / SUITES_GITIGNORE_BLOCK,
        "suites",
    )
    print(f"suites: {plan.suites} ({status})")


def _report_extras(plan: Install, installed: set[str], *, former_layout: bool) -> None:
    # One path per line between the markers, so the /materialize skill can
    # parse them.
    extras = sorted(
        scan_present(plan.target, _scanned_dirs(), former_layout=former_layout)
        - installed
    )
    retired = read_manifest()
    print(f"--- extras: {len(extras)} file(s) not produced by the harness ---")
    for path in extras:
        print(_extra_line(path, retired))
    print("--- end extras ---")


def record_extension_command(argv: list[str]) -> int:
    """Run the record-extension verb from the command line."""
    if len(argv) != RECORD_EXTENSION_ARGS:
        raise MaterializeError(USAGE_EXIT, USAGE)
    target = logical_abspath(argv[2])
    if not target.is_dir():
        raise MaterializeError(FAILURE_EXIT, _no_target(argv[2]))
    with write_guard.write_scope(target):
        return record_extension(target, argv[3])


def record_tools_command(argv: list[str]) -> int:
    """Run the record-tools verb from the command line."""
    show = "--show" in argv[3:]
    if len(argv) not in RECORD_TOOLS_ARGS or (len(argv) > VERB_ARGS + 1 and not show):
        raise MaterializeError(USAGE_EXIT, USAGE)
    target = logical_abspath(argv[2])
    if not target.is_dir():
        raise MaterializeError(FAILURE_EXIT, _no_target(argv[2]))
    with write_guard.write_scope(target):
        return record_tools(target, show=show)


def record_suites_command(argv: list[str]) -> int:
    """Run the record-suites verb from the command line."""
    show = "--show" in argv[4:]
    if (
        len(argv) not in RECORD_SUITES_ARGS
        or argv[3] not in SUITE_MODES
        or (len(argv) > RECORD_SUITES_ARGS[0] and not show)
    ):
        raise MaterializeError(USAGE_EXIT, USAGE)
    target = logical_abspath(argv[2])
    if not target.is_dir():
        raise MaterializeError(FAILURE_EXIT, _no_target(argv[2]))
    with write_guard.write_scope(target):
        return record_suites(target, argv[3], show=show)


VERBS = {
    "record-extension": record_extension_command,
    "record-tools": record_tools_command,
    "record-suites": record_suites_command,
}


def main(argv: list[str]) -> int:
    """Run materialize from the command line and return the exit code."""
    try:
        verb = VERBS.get(argv[1]) if len(argv) >= VERB_ARGS else None
        if verb is not None:
            return verb(argv)
        return materialize(parse_request(argv))
    except MaterializeError as exc:
        if exc.verbatim:
            sys.stderr.write(exc.message)
        else:
            report(exc.message)
        return exc.code
    except write_guard.WriteOutsideScopeError as exc:
        # The pre-check refuses every known destination; this is the guard
        # itself stopping a path that changed under the install.
        report(_stopped(exc))
        return FAILURE_EXIT
    except OSError as exc:
        # A path that changed under the run; the pre-check covers the rest.
        report(_stopped(exc))
        return FAILURE_EXIT


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
