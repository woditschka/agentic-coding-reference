"""Run the static tools and the source-tree scans over the harness source."""

import ast
import re
import shutil
import subprocess
import sys
import tomllib
from dataclasses import dataclass
from os.path import commonprefix
from pathlib import Path

from verify_harness.battery import Battery, shell_scripts
from verify_harness.text import HERE, ROOT, read_text, rel

# samples/ holds byte-identical materialized copies, formatted by
# propagation and gated by faithfulness, never scanned here.
RUFF_TARGETS = ("harness", "tools", "evals", "scripts")
SHOWN_IMPORT_HITS = 10
DEPENDENCY_MANIFESTS = (
    "requirements*.txt",
    "pyproject.toml",
    "Pipfile",
    "setup.py",
    "setup.cfg",
)


def _tool_available(b: Battery, tool: str, hint: str) -> bool:
    """Tell whether a static tool runs, failing under --strict or skipping otherwise.

    A PATH hit alone is not enough: a pipx shim outlives the interpreter its
    venv points at (a Homebrew Python upgrade removes the old one), and exec
    then fails with ENOENT on the tool's own name. Probing --version turns that
    into the same verdict as a missing tool, with the repair named.
    """
    if shutil.which(tool) is None:
        problem = f"not installed ({hint})"
    else:
        try:
            subprocess.run([tool, "--version"], capture_output=True, check=False)
        except OSError as exc:
            problem = (
                f"on PATH but does not run: {exc.strerror}; "
                f"a pipx shim whose venv interpreter is gone needs: pipx reinstall-all"
            )
        else:
            return True
    if b.strict:
        b.fail(f"{tool} required under --strict (the push-time gate) and is {problem}")
    else:
        b.skip(f"{tool} is {problem}")
    return False


def _run_tool(b: Battery, argv: list[str], failure: str, passed: str) -> None:
    """Run one static tool from ROOT and report its verdict with its output on failure."""
    result = subprocess.run(argv, capture_output=True, text=True, cwd=ROOT, check=False)
    if result.returncode != 0:
        b.fail(f"{failure}\n{result.stdout}{result.stderr}".rstrip())
    else:
        b.record_pass(passed)


# A process substitution, `<(command)` or `>(command)`.
_PROCESS_SUBSTITUTION = re.compile(r"[<>]\(")
# A comment opens at a line's start or after white space; `${#name}` and `$#`
# open none.
_COMMENT = re.compile(r"(?:^|\s)#")


def process_substitutions(script: str) -> list[int]:
    """List the lines of a shell script that start a process substitution."""
    # bash 3.2, the bash macOS ships, never waits for such a child. Its end
    # interrupts a later write, and that bash's printf fails on it. The rule
    # reads lines, not shell grammar: it misses a `<(` behind a ` #` inside a
    # string, and it reports one inside a string or an arithmetic expression.
    return [
        number
        for number, line in enumerate(script.splitlines(), 1)
        if _PROCESS_SUBSTITUTION.search(_COMMENT.split(line, maxsplit=1)[0])
    ]


def check_shellcheck(b: Battery) -> None:
    """Lint every maintained shell script at shellcheck's warning level."""
    b.note("shellcheck (harness/ + tools/ + hand-written)")
    # The stack samples hold materialized copies of harness scripts; the
    # workspace sample's two scripts are hand-written and have no other home.
    workspace = ROOT / "samples" / "product-workspace"
    scripts = [
        *shell_scripts(ROOT / "harness"),
        *shell_scripts(ROOT / "tools"),
        *shell_scripts(ROOT / ".githooks"),
        *shell_scripts(ROOT / "scripts"),
        workspace / "materialize-workspace.sh",
        workspace / "bookstore" / "bookstore.sh",
    ]
    # The process-substitution rule needs no tool, so it runs first and also
    # reports where shellcheck is missing.
    problems = [
        f"{rel(script)}:{number}: a process substitution leaves a child "
        "bash 3.2 never waits for — read from a command substitution or a file"
        for script in scripts
        for number in process_substitutions(read_text(script))
    ]
    if not _tool_available(b, "shellcheck", "brew install shellcheck"):
        if problems:
            b.report(problems, "clean")
        return
    for script in scripts:
        result = subprocess.run(
            ["shellcheck", "-S", "warning", str(script)],
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode != 0:
            problems.append(
                f"shellcheck flagged {rel(script)}\n{result.stdout}".rstrip()
            )
    b.report(problems, "clean")


def bandit_eval_targets(evals: Path) -> list[str]:
    """List what bandit reads under evals/: its Python files and every folder but .runs."""
    # evals/.runs holds whole repo copies outside the working tree. Bandit
    # walks a folder it is given before it applies an exclusion, so the folder
    # is left out of the targets. A file bandit is handed by name is read
    # whatever its suffix, so only the Python files are named.
    return [
        str(path)
        for path in sorted(evals.iterdir())
        if (path.is_dir() and path.name != ".runs")
        or (path.is_file() and path.suffix == ".py")
    ]


def check_bandit(b: Battery) -> None:
    """Run bandit at medium severity over the maintainer and source Python."""
    b.note("bandit (python security, harness/ + tools/ + evals/ + scripts/)")
    if not _tool_available(b, "bandit", "pipx install bandit"):
        return
    # --ignore-nosec keeps suppression a review decision, never a source-file
    # one.
    _run_tool(
        b,
        [
            "bandit",
            "-q",
            "-r",
            "-ll",
            "--ignore-nosec",
            str(ROOT / "harness"),
            str(ROOT / "tools"),
            *bandit_eval_targets(ROOT / "evals"),
            str(ROOT / "scripts"),
        ],
        "bandit flagged python security findings (medium+ severity)",
        "clean",
    )


def _mypy_scope() -> list[str]:
    """Return the [tool.mypy] files list from the root pyproject, or [] when unreadable."""
    try:
        config = tomllib.loads(read_text(ROOT / "pyproject.toml"))
    except (OSError, tomllib.TOMLDecodeError):
        return []
    files = config.get("tool", {}).get("mypy", {}).get("files", [])
    return files if isinstance(files, list) else []


def check_ruff_format(b: Battery) -> None:
    """Hold the maintainer and source Python to ruff's formatter."""
    b.note(f"ruff format --check ({' + '.join(t + '/' for t in RUFF_TARGETS)})")
    if not _tool_available(b, "ruff", "pipx install ruff"):
        return
    _run_tool(
        b,
        ["ruff", "format", "--check", *RUFF_TARGETS],
        f"ruff format --check found unformatted files (run: ruff format {' '.join(RUFF_TARGETS)})",
        "formatted",
    )


def check_ruff_lint(b: Battery) -> None:
    """Lint the maintainer and source Python with the root pyproject's rule set."""
    b.note(f"ruff check (lint, {' + '.join(t + '/' for t in RUFF_TARGETS)})")
    if not _tool_available(b, "ruff", "pipx install ruff"):
        return
    _run_tool(
        b, ["ruff", "check", *RUFF_TARGETS], "ruff check flagged lint findings", "clean"
    )


# mypy refuses a same-named file and package in one build, so each
# composition-root entry is checked alone, after the pyproject scope.
ENTRY_MODULES = (
    "harness/core/scripts/agent-team/handoff.py",
    "harness/core/scripts/agent-team/grading.py",
    "harness/core/scripts/agent-team/changeset.py",
    "harness/core/scripts/agent-team/rewind_unpublished_commits.py",
    "harness/core/scripts/agent-team/check_regroup.py",
    "harness/core/scripts/agent-team/rehearse_regroup.py",
    "harness/core/scripts/agent-team/unpublished_range.py",
    "harness/core/scripts/agent-team/gate_checkout.py",
)


def check_mypy(b: Battery) -> None:
    """Type-check the pyproject scope strictly, then each composition-root entry alone."""
    b.note("mypy --strict (typed scope from pyproject)")
    if not _tool_available(b, "mypy", "pipx install mypy"):
        return
    scope = _mypy_scope()
    if not scope:
        b.record_pass("scope empty — no module under the pyproject strict scope")
    else:
        _run_tool(
            b,
            ["mypy"],
            f"mypy --strict found type errors in the typed scope ({len(scope)} path(s))",
            f"clean ({len(scope)} path(s) in scope)",
        )
    for entry in ENTRY_MODULES:
        _run_tool(
            b,
            ["mypy", entry],
            f"mypy --strict found type errors in the entry ({entry})",
            f"clean (entry {entry})",
        )


# The one-way import graph of the scripts composition root, keyed by path
# relative to core/scripts/agent-team; the value is the set of local modules a file may
# depend on. A file absent from the table fails loudly.
IMPORT_LOCAL_ROOTS = {
    "changeset",
    "handoff",
    "grading",
    "accounting",
    "doctor",
    "backlog",
    "bounded_check",
    "gitcall",
    "project",
}
IMPORT_ALLOWED: dict[str, set[str]] = {
    "project.py": set(),
    "gitcall.py": set(),
    "handoff/schema.py": set(),
    "handoff/records.py": set(),
    "handoff/ledger.py": {"handoff.records", "handoff.schema"},
    "handoff/findings.py": {"handoff.ledger", "handoff.records"},
    "handoff/tiers.py": {"handoff.findings", "handoff.ledger", "handoff.records"},
    "handoff/roster.py": {"handoff.ledger", "handoff.records", "handoff.schema"},
    "handoff/ladder.py": {
        "handoff.findings",
        "handoff.ledger",
        "handoff.records",
        "handoff.roster",
    },
    "handoff/scope_lock.py": {"handoff.ledger", "handoff.records"},
    "handoff/slice_start.py": {
        "handoff.ledger",
        "handoff.records",
        "handoff.timestamps",
    },
    "handoff/repository.py": {"gitcall", "handoff.timestamps"},
    "handoff/grading_engine.py": set(),
    "handoff/non_goals.py": {"handoff.repository"},
    "handoff/autofix.py": {
        "handoff.ledger",
        "handoff.non_goals",
        "handoff.records",
        "handoff.repository",
        "handoff.timestamps",
    },
    "handoff/gates.py": {
        "handoff.autofix",
        "handoff.ledger",
        "handoff.records",
        "handoff.repository",
        "handoff.schema",
    },
    "handoff/routing.py": {
        "handoff.findings",
        "handoff.ladder",
        "handoff.ledger",
        "handoff.records",
        "handoff.roster",
        "handoff.schema",
        "handoff.scope_lock",
        "handoff.slice_start",
        "handoff.tiers",
    },
    "handoff/text.py": set(),
    "handoff/timestamps.py": set(),
    "handoff/cost.py": {
        "handoff.ledger",
        "handoff.records",
        "handoff.timestamps",
        "accounting",
    },
    "handoff/board.py": {
        "handoff.cost",
        "handoff.ledger",
        "handoff.records",
        "handoff.schema",
        "handoff.timestamps",
    },
    "handoff/view.py": {
        "handoff.board",
        "handoff.cost",
        "handoff.ledger",
        "handoff.records",
        "handoff.schema",
        "handoff.text",
        "handoff.timestamps",
    },
    "handoff/__init__.py": {
        "handoff.autofix",
        "handoff.board",
        "handoff.cost",
        "handoff.findings",
        "handoff.gates",
        "handoff.ladder",
        "handoff.ledger",
        "handoff.non_goals",
        "handoff.records",
        "handoff.repository",
        "handoff.roster",
        "handoff.routing",
        "handoff.schema",
        "handoff.scope_lock",
        "handoff.slice_start",
        "handoff.text",
        "handoff.tiers",
        "handoff.timestamps",
        "handoff.view",
    },
    # An entry is a launcher: submodule from-imports only. Its bare
    # self-import is a named failure, not merely a disallowed edge.
    "handoff.py": {
        "project",
        "handoff.schema",
        "handoff.records",
        "handoff.cost",
        "handoff.timestamps",
        "handoff.slice_start",
        "handoff.tiers",
        "handoff.roster",
        "handoff.autofix",
        "handoff.gates",
        "handoff.non_goals",
        "handoff.repository",
        "handoff.grading_engine",
        "handoff.ledger",
        "handoff.routing",
        "handoff.board",
        "handoff.view",
    },
    "changeset/__init__.py": set(),
    "changeset/config.py": set(),
    "changeset/workspace.py": {"changeset.config"},
    "changeset/git_facts.py": {"gitcall"},
    "changeset/baseline.py": {"changeset.git_facts", "gitcall"},
    "changeset/emit.py": {
        "changeset.baseline",
        "changeset.config",
        "changeset.git_facts",
        "changeset.workspace",
        "gitcall",
    },
    "changeset.py": {
        "project",
        "changeset.config",
        "changeset.emit",
        "changeset.git_facts",
        "changeset.workspace",
    },
    "grading/__init__.py": set(),
    "grading/config.py": {"grading.conventions"},
    "grading/features.py": {
        "grading.config",
        "grading.conventions",
        "changeset.git_facts",
        "gitcall",
    },
    # handoff_facts reaches the handoff package through a lazy
    # importlib.import_module, invisible to the ast walk; the gate certifies
    # static imports only, so that deliberate dynamic edge is named here.
    "grading/handoff_facts.py": {"grading.config"},
    "grading/planner.py": {"grading.config", "grading.features"},
    "grading/contracts.py": set(),
    "grading/coverage.py": set(),
    "grading/conventions.py": set(),
    "grading.py": {
        "project",
        "gitcall",
        "changeset.config",
        "changeset.emit",
        "changeset.git_facts",
        "changeset.workspace",
        "grading.config",
        "grading.contracts",
        "grading.conventions",
        "grading.coverage",
        "grading.features",
        "grading.handoff_facts",
        "grading.planner",
    },
    # The doctor's grading, gitcall and project imports are guarded: a
    # maintainer script loading the doctor by path has none of them beside it.
    "doctor.py": {"gitcall", "grading.config", "project"},
    "accounting.py": set(),
    "backlog.py": {"gitcall", "project"},
    "bounded_check.py": {"project"},
    "rewind_unpublished_commits.py": {"gitcall"},
    "check_regroup.py": {"gitcall"},
    "rehearse_regroup.py": {"check_regroup", "gitcall"},
    # The range command reads a diff's added lines with the one reader of
    # unified diffs the engines hold, grading.conventions.
    "unpublished_range.py": {"gitcall", "grading.conventions"},
    "gate_checkout.py": {"gitcall"},
}
IMPORT_ENTRIES = ("handoff.py", "grading.py", "changeset.py")

# The battery's own package, keyed by path relative to harness/verify_harness:
# launcher → checks → battery → text. registry and task_runner are external
# imports and stay invisible; the hyphenated launcher is not an importable module.
VERIFY_HARNESS_LOCAL_ROOTS = {"verify_harness"}
VERIFY_HARNESS_ALLOWED: dict[str, set[str]] = {
    "__init__.py": set(),
    "text.py": set(),
    "battery.py": {"verify_harness.text"},
    "checks/__init__.py": set(),
    # The confinement gate drives the policy-free detector module beneath it.
    "checks/confinement.py": {
        "verify_harness.battery",
        "verify_harness.checks.confinement_ast",
        "verify_harness.text",
    },
    "checks/confinement_ast.py": {"verify_harness.text"},
    "checks/lint.py": {"verify_harness.battery", "verify_harness.text"},
    # The annotation probe runs as a subprocess on the shipped tree, so a
    # shipped module never sees the checker.
    "probe_annotations.py": set(),
    # The counting launcher runs as a suite's own process.
    "counted_suite.py": set(),
    "checks/sync.py": {"verify_harness.battery", "verify_harness.text"},
    "checks/suites.py": {
        "verify_harness.battery",
        "verify_harness.suite_runner",
        "verify_harness.text",
    },
    # It runs suite processes and knows neither a step nor the battery.
    "suite_runner.py": set(),
}


@dataclass(frozen=True, slots=True)
class ImportTree:
    """One gated tree: its files, its declared edges, and the local module roots."""

    base: Path
    label: str
    table_name: str
    table: dict[str, set[str]]
    local_roots: set[str]
    root_package: str = ""
    entries: tuple[str, ...] = ()


def _gated_trees() -> tuple[ImportTree, ImportTree]:
    """Return the two gated trees under the current harness root."""
    scripts = ImportTree(
        base=HERE / "core/scripts/agent-team",
        label="scripts",
        table_name="IMPORT_ALLOWED",
        table=IMPORT_ALLOWED,
        local_roots=IMPORT_LOCAL_ROOTS,
        entries=IMPORT_ENTRIES,
    )
    package = ImportTree(
        base=HERE / "verify_harness",
        label="verify_harness",
        table_name="VERIFY_HARNESS_ALLOWED",
        table=VERIFY_HARNESS_ALLOWED,
        local_roots=VERIFY_HARNESS_LOCAL_ROOTS,
        root_package="verify_harness",
    )
    return scripts, package


def _import_deps(
    tree: ast.Module, package: str, local_roots: set[str]
) -> list[tuple[str, int]]:
    """List the (module, line) local dependencies of one parsed file."""
    deps: list[tuple[str, int]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            deps.extend(
                (alias.name, node.lineno)
                for alias in node.names
                if alias.name.split(".")[0] in local_roots
            )
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                deps.append(
                    (
                        f"{package}.{node.module}" if node.module else package,
                        node.lineno,
                    )
                )
            elif node.module and node.module.split(".")[0] in local_roots:
                deps.append((node.module, node.lineno))
    return deps


def _file_import_problems(tree: ImportTree, file: Path) -> list[str]:
    """Check one file's local imports against its declared edges."""
    relpath = file.relative_to(tree.base).as_posix()
    allowed = tree.table.get(relpath)
    if allowed is None:
        return [
            f"{rel(file)}: outside the import-boundary table — a new {tree.label} "
            f"module must declare its allowed local imports in {tree.table_name}"
        ]
    directories = relpath.rsplit("/", 1)[0].replace("/", ".") if "/" in relpath else ""
    package = ".".join(part for part in (tree.root_package, directories) if part)
    try:
        parsed = ast.parse(file.read_text(encoding="utf-8"), str(file))
    except (SyntaxError, ValueError, UnicodeDecodeError) as exc:
        return [f"{rel(file)}: unparseable for the boundary gate: {exc}"]
    problems = []
    for dep, lineno in _import_deps(parsed, package, tree.local_roots):
        if relpath in tree.entries and dep == relpath[:-3]:
            problems.append(
                f"{tree.label}/{relpath}:{lineno}: entry must import submodule-form; "
                f"a bare `import {dep}` resolves to the entry itself; the design "
                "document's package map names the allowed edges"
            )
        elif dep not in allowed:
            problems.append(
                f"{tree.label}/{relpath}:{lineno}: imports {dep!r} — outside its "
                f"allowed set {sorted(allowed) or '{}'}"
            )
    return problems


_ENGINE_PART = "agent-team"
_HOOK_SUBDIRS = ("hooks", "claude", "vibe")


def _import_tree_problems(tree: ImportTree) -> tuple[int, list[str]]:
    """Check one tree's import graph, returning its module count and the problems."""
    files = [
        file
        for file in sorted(tree.base.rglob("*.py"))
        if "__pycache__" not in file.parts
        and "tests" not in file.relative_to(tree.base).parts
        # A hook script is a standalone program beside the composition root.
        and file.relative_to(tree.base).parts[0] not in _HOOK_SUBDIRS
    ]
    problems = [
        problem for file in files for problem in _file_import_problems(tree, file)
    ]
    seen = {file.relative_to(tree.base).as_posix() for file in files}
    missing = set(tree.table) - seen
    if missing:
        # A table entry with no file would silently never be checked.
        problems.append(
            f"{tree.label} import-boundary table names absent files: {sorted(missing)}"
        )
    return len(files), problems


def check_import_boundaries(b: Battery) -> None:
    """Hold the scripts composition root and the battery package to their one-way import graphs."""
    b.note("import boundaries (scripts composition root)")
    scripts_tree, package_tree = _gated_trees()
    scripts_count, problems = _import_tree_problems(scripts_tree)
    package_count, package_problems = _import_tree_problems(package_tree)
    b.report(
        [*problems, *package_problems],
        f"graph intact ({scripts_count} runtime modules + {package_count} verify_harness modules)",
    )


def _local_names(file: Path) -> set[str]:
    """Return the module names a shipped file resolves locally at runtime."""
    siblings = {path.stem for path in file.parent.glob("*.py")}
    if _ENGINE_PART not in file.parts:
        return siblings
    # A file under an engine tree runs with the engine root on sys.path, and
    # a stack's engine tree ships merged with core's, so core's root modules
    # and packages are runtime siblings of a stack test. A hook script runs
    # from its own directory and resolves nothing above it.
    engine_root = Path(*file.parts[: file.parts.index(_ENGINE_PART) + 1])
    if file.parent.parent == engine_root and file.parent.name in _HOOK_SUBDIRS:
        return siblings
    roots = [engine_root]
    if HERE / "stacks" in file.parents:
        roots.append(HERE / "core/scripts/agent-team")
    for root in roots:
        siblings |= {path.stem for path in root.glob("*.py")}
        siblings |= {
            path.name for path in root.iterdir() if (path / "__init__.py").is_file()
        }
    return siblings


def _third_party_imports(file: Path, tree: ast.Module, local: set[str]) -> list[str]:
    """List the imports of one file that resolve to neither the stdlib nor a local module."""
    hits: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names = [(alias.name.split(".")[0], node.lineno) for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and not node.level and node.module:
            names = [(node.module.split(".")[0], node.lineno)]
        else:
            continue
        hits.extend(
            f"{rel(file)}:{line}: imports '{name}'"
            for name, line in names
            if name not in sys.stdlib_module_names and name not in local
        )
    return hits


def _shipped_python(roots: list[Path]) -> dict[Path, list[Path]]:
    """Map each shipped root to its Python files."""
    return {
        root: sorted(
            path for path in root.rglob("*.py") if "__pycache__" not in path.parts
        )
        for root in roots
    }


def _stdlib_only_hits(files: list[Path], roots: list[Path]) -> list[str]:
    """List every dependency manifest and third-party import across the shipped files."""
    manifests = sorted(
        manifest
        for root in roots
        for pattern in DEPENDENCY_MANIFESTS
        for manifest in root.rglob(pattern)
    )
    hits = [f"{rel(manifest)}: dependency manifest" for manifest in manifests]
    for file in files:
        try:
            tree = ast.parse(read_text(file), str(file))
        except (SyntaxError, ValueError):
            # The syntax step owns and aggregates unparseable files.
            continue
        hits.extend(_third_party_imports(file, tree, _local_names(file)))
    return hits


# The two lists of what ships outside the shipped roots: the scripts the
# packager copies into a plugin, and what the branch agent-team carries.
PACKAGER = HERE / "package-marketplace.py"
BUNDLED_MODULES = "BUNDLED_PRODUCER_MODULES"
BRANCH_PATHS = HERE / "agent-team-branch" / "branch-paths.txt"
SHIPPED_ROOTS = (HERE / "core", HERE / "stacks", HERE / "rules-file")
# A plugin's hooks folder, which a script of the plugin's root puts on the
# import path.
PLUGIN_HOOKS = HERE / "core" / ".claude" / "hooks"
# The names the packager holds a plugin's root under, and the call that
# names a hook only a plugin carries.
PLUGIN_ROOT_FOLDER = "plugin_dir"
PLUGIN_HOOK_CALL = "PluginHook"
PLUGIN_HOOKS_FOLDER = "hooks"
BRANCH_LINE_FIELDS = 2


class ScanSetError(Exception):
    """One of the two lists is not in the form the scan reads, or names a path that is absent."""


def _here_path(node: ast.AST) -> str | None:
    # The text of `HERE / "<path>"`, the form the packager names a source in.
    if not (isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div)):
        return None
    left, right = node.left, node.right
    if not (isinstance(left, ast.Name) and left.id == "HERE"):
        return None
    if isinstance(right, ast.Constant) and isinstance(right.value, str):
        return right.value
    return None


def _bundled_modules(tree: ast.Module) -> list[str]:
    # The tuple of module names the packager copies into a plugin's root.
    for node in ast.walk(tree):
        if not isinstance(node, ast.Assign) or not any(
            isinstance(target, ast.Name) and target.id == BUNDLED_MODULES
            for target in node.targets
        ):
            continue
        elements = node.value.elts if isinstance(node.value, ast.Tuple) else []
        names = [
            element.value
            for element in elements
            if isinstance(element, ast.Constant) and isinstance(element.value, str)
        ]
        if not names or len(names) != len(elements):
            break
        return names
    raise ScanSetError(
        f"{rel(PACKAGER)} holds no {BUNDLED_MODULES} as a tuple of file names, "
        "so the scripts a plugin bundles are unknown"
    )


def _shipping_folder(call: ast.Call) -> str | None:
    # The folder a call ships its first argument to: `<folder> / "<name>"` as
    # the second argument of a copy, or a plugin's hooks folder.
    if isinstance(call.func, ast.Name) and call.func.id == PLUGIN_HOOK_CALL:
        return PLUGIN_HOOKS_FOLDER
    if len(call.args) < BRANCH_LINE_FIELDS:
        return None
    to = call.args[1]
    if isinstance(to, ast.BinOp) and isinstance(to.left, ast.Name):
        return to.left.id
    return None


def bundled_folders(packager_source: str) -> dict[str, list[str]]:
    """Return the Python files the packager copies into a plugin, as paths below this directory, by the folder each ships to."""
    tree = ast.parse(packager_source)
    folders: dict[str, set[str]] = {PLUGIN_ROOT_FOLDER: set(_bundled_modules(tree))}
    placed: set[int] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or not node.args:
            continue
        named = _here_path(node.args[0])
        folder = _shipping_folder(node)
        if named is None or folder is None:
            continue
        placed.add(id(node.args[0]))
        if named.endswith(".py"):
            folders.setdefault(folder, set()).add(named)
    loose = sorted(
        named
        for node in ast.walk(tree)
        if id(node) not in placed
        and (named := _here_path(node)) is not None
        and named.endswith(".py")
    )
    if loose:
        raise ScanSetError(
            f"{rel(PACKAGER)} names {', '.join(loose)} outside a copy into a "
            "plugin folder, so where it ships to is unknown"
        )
    return {folder: sorted(names) for folder, names in folders.items() if names}


def bundled_script_names(packager_source: str) -> list[str]:
    """Return the Python files the packager copies into a plugin, as paths below this directory."""
    folders = bundled_folders(packager_source)
    return sorted({name for names in folders.values() for name in names})


def branch_entries(paths_text: str) -> list[tuple[str, str]]:
    """Return the source path and the branch path of each entry of the branch list, in order."""
    entries: list[tuple[str, str]] = []
    for line in paths_text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        fields = line.split()
        if len(fields) != BRANCH_LINE_FIELDS:
            raise ScanSetError(
                f"{rel(BRANCH_PATHS)} holds the line '{line.strip()}', which is "
                "not a path in the release and a path on the branch"
            )
        entries.append((fields[0], fields[1]))
    return entries


def branch_sources(paths_text: str) -> list[str]:
    """Return the source path of each entry of the branch list, in order."""
    return [source for source, _ in branch_entries(paths_text)]


def plugin_scripts(packager_source: str) -> list[tuple[Path, set[str]]]:
    """Return each script a plugin bundles with the module names its folder of the plugin holds."""
    folders = bundled_folders(packager_source)
    beside = {
        folder: {Path(name).stem for name in names} for folder, names in folders.items()
    }
    hooks = beside.setdefault(PLUGIN_HOOKS_FOLDER, set())
    hooks |= {path.stem for path in PLUGIN_HOOKS.glob("*.py")}
    if PLUGIN_ROOT_FOLDER in beside:
        beside[PLUGIN_ROOT_FOLDER] |= hooks
    return [
        (HERE / name, beside[folder])
        for folder, names in folders.items()
        for name in names
    ]


def branch_scripts(root: Path, paths_text: str) -> list[tuple[Path, set[str]]]:
    """Return each script the branch carries outside the shipped roots with the module names its folder of the branch holds."""
    entries = branch_entries(paths_text)
    absent = [source for source, _ in entries if not (root / source).exists()]
    if absent:
        raise ScanSetError(
            f"{rel(BRANCH_PATHS)} names {', '.join(absent)}, which the tree "
            "does not hold"
        )
    # The branch keeps each script in a folder, beside the others it carries
    # there: a module of the same source folder that the list leaves out is
    # not beside it.
    installer = [(root / source, Path(to).parent) for source, to in entries]
    installer = [(path, folder) for path, folder in installer if path.suffix == ".py"]
    scripts = [
        (path, {other.stem for other, held in installer if held == folder})
        for path, folder in installer
    ]
    folders = [
        root / source
        for source, _ in entries
        if (root / source).is_dir()
        and not any(
            root / source == shipped or shipped in (root / source).parents
            for shipped in SHIPPED_ROOTS
        )
    ]
    scripts += [
        (file, _local_names(file))
        for files in _shipped_python(folders).values()
        for file in files
    ]
    return scripts


def shipped_scripts() -> list[tuple[Path, set[str]]]:
    """Return each shipped script outside the shipped roots with the module names beside it, once per place it ships to."""
    return [
        *plugin_scripts(read_text(PACKAGER)),
        *branch_scripts(ROOT, read_text(BRANCH_PATHS)),
    ]


def script_import_hits(scripts: list[tuple[Path, set[str]]]) -> list[str]:
    """List the imports of each script that are neither the stdlib nor a module beside it."""
    hits: list[str] = []
    for file, local in scripts:
        try:
            tree = ast.parse(read_text(file), str(file))
        except (SyntaxError, ValueError):
            # The syntax step owns and aggregates unparseable files.
            continue
        hits.extend(_third_party_imports(file, tree, local))
    # A script that ships to two places reports a hit once.
    return list(dict.fromkeys(hits))


def check_stdlib_only(b: Battery) -> None:
    """Refuse any third-party import or dependency manifest in the shipped runtime."""
    b.note("stdlib-only shipped runtime (no third-party imports)")
    roots = list(SHIPPED_ROOTS)
    missing = [path for path in [*roots, PACKAGER, BRANCH_PATHS] if not path.exists()]
    if missing:
        # An absent tree must not report "no third-party import" unscanned.
        b.fail(f"{', '.join(rel(m) for m in missing)} missing — cannot scan imports")
        return
    try:
        by_root = _shipped_python(roots)
        empty = [root for root, files in by_root.items() if not files]
        if empty:
            b.fail(
                f"{', '.join(rel(r) for r in empty)} holds no .py — "
                "refusing to report 'stdlib only' having scanned nothing"
            )
            return
        scripts = shipped_scripts()
        absent = sorted({rel(path) for path, _ in scripts if not path.is_file()})
        if absent or not scripts:
            b.fail(
                f"{rel(PACKAGER)} or {rel(BRANCH_PATHS)} names no script, or one "
                f"that is absent ({', '.join(absent) or 'none named'}) — "
                "cannot scan imports"
            )
            return
        files = [file for files in by_root.values() for file in files]
        hits = _stdlib_only_hits(files, roots) + script_import_hits(scripts)
    except ScanSetError as exc:
        # A list read short would report "stdlib only" over fewer scripts.
        b.fail(f"{exc} — cannot scan imports")
        return
    except (OSError, SyntaxError) as exc:
        b.fail(f"could not scan the shipped runtime for imports: {exc}")
        return
    if hits:
        shown = "\n".join(f"    {hit}" for hit in hits[:SHOWN_IMPORT_HITS])
        b.fail(
            "the shipped runtime is stdlib-only by contract (stdlib or a "
            f"module in the same directory; no dependency manifest):\n{shown}"
        )
    else:
        b.record_pass("shipped runtime imports stdlib only")


# Shipped modules a producer script also loads by path, without the packages
# beside them; a name bound only under a guarded import must not reach a
# signature unquoted there.
LOADED_BY_PATH = ("doctor.py",)


def check_annotation_evaluation(b: Battery) -> None:
    """Evaluate every shipped signature annotation on this interpreter."""
    b.note("annotation evaluation (shipped runtime)")
    scripts = HERE / "core" / "scripts" / "agent-team"
    modules = sorted(
        path
        for path in scripts.rglob("*.py")
        if "tests" not in path.parts and "__pycache__" not in path.parts
    )
    by_path = [str(scripts / name) for name in LOADED_BY_PATH]
    probe = HERE / "verify_harness" / "probe_annotations.py"
    proc = subprocess.run(
        [
            sys.executable,
            "-I",
            "-B",
            str(probe),
            str(scripts),
            *map(str, modules),
            "--by-path",
            *by_path,
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        detail = (proc.stdout + proc.stderr).strip()
        b.fail(f"an annotation in the shipped runtime does not evaluate:\n    {detail}")
        return
    b.record_pass(proc.stdout.strip())


TEST_NAME_TARGETS = ("harness", "tools", "evals")
_TEST_AFFIX = re.compile(r"^Tests?(?=[A-Z]|$)|Tests?$")
# A capital and a lower-case letter after the article, so ADRIndex is no article.
_LEADING_ARTICLE = re.compile(r"^(?:A|An|The)[A-Z][a-z]")
FEWEST_OUTCOME_WORDS = 3


_FRAMEWORK_BASES = frozenset(
    {
        "TestCase",
        "unittest.TestCase",
        "IsolatedAsyncioTestCase",
        "unittest.IsolatedAsyncioTestCase",
    }
)
# The project classes test classes still inherit, as path:name. An entry leaves
# with its last subclass; none is added.
STANDING_BASES = frozenset(
    {
        "evals/tests/test_compare_tools.py:VersionFolderCase",
        "evals/tests/test_progress.py:SweepCase",
        "evals/tests/test_run_codex.py:FilesCase",
        "evals/tests/test_run_eval.py:LedgerWorkdirCase",
        "evals/tests/test_session_timing.py:FolderCase",
        "evals/tests/test_tool_runs.py:RecordedRunCase",
        "evals/tests/test_tool_runs.py:RecordedRunContract",
        "evals/tests/test_tools_page.py:RunsDirCase",
        "harness/core/.claude/hooks/test_rules_file_guard.py:GuardCase",
        "harness/core/.codex/hooks/test_codex_agent_guard.py:ProjectCase",
        "harness/core/.vibe/hooks/test_vibe_spawn_guard.py:ProjectCase",
        "harness/core/scripts/agent-team/tests/support.py:HandoffCase",
        "harness/core/scripts/agent-team/tests/support.py:RouteCase",
        "harness/core/scripts/agent-team/tests/test_accounting.py:TranscriptCase",
        "harness/core/scripts/agent-team/tests/test_doctor.py:DoctorCase",
        "harness/core/scripts/agent-team/tests/test_handoff.py:RecordedRefactorCase",
        "harness/core/scripts/agent-team/tests/test_project.py:EngineCase",
        "harness/core/scripts/agent-team/tests/test_review_baseline.py:ReviewCase",
        "harness/tests/rules-file/test_migrate_rules_file.py:MigrationCase",
        "harness/tests/test_agent_team_branch.py:AgentTeamCase",
        "harness/tests/test_engine_copies.py:CopiesCase",
        "harness/tests/test_engines_notice.py:NoticeCase",
        "harness/tests/test_plugin_approval.py:ApprovalCase",
        "harness/tests/test_push_gate.py:PushGateCase",
        "harness/tests/test_release_branch.py:BranchCase",
        "harness/tests/test_release_version.py:ReleaseCase",
        "harness/tests/test_render_branch_baseline.py:BranchBaselineCase",
        "harness/tests/test_scan_baseline.py:ScanBaselineCase",
        "harness/tests/test_scan_record.py:ScanRecordCase",
        "harness/tests/test_setup.py:SetupCase",
        "harness/tests/test_skills_tree.py:InstallCase",
        "harness/tests/test_upgrade_from_release.py:UpgradeCase",
        "harness/tests/test_verify_install.py:InstallCase",
    }
)


def test_name_problems(
    modules: dict[str, str], standing: frozenset[str] = frozenset()
) -> list[str]:
    """List what breaks the testing brief's rules in a test tree's modules, by path: a name, or a test class that inherits a project class not in `standing`."""
    nodes = {path: list(ast.walk(ast.parse(text))) for path, text in modules.items()}
    classes = _classes(nodes)
    imports = {path: _imported_names(found) for path, found in nodes.items()}
    parents = {
        key: _parents(key[0], node, imports[key[0]], classes)
        for key, node in classes.items()
    }
    problems = []
    for key, node in classes.items():
        methods = _test_methods(node)
        found = _test_class_problems(node, methods) if methods else []
        if methods or _is_test_case(key, classes, parents):
            found += _foreign_base_problems(node, parents[key], standing)
        problems += [f"{key[0]}:{problem}" for problem in found]
    return problems


def stale_bases(modules: dict[str, str], standing: frozenset[str]) -> list[str]:
    """List the entries of `standing` whose class no scanned class inherits any more."""
    nodes = {path: list(ast.walk(ast.parse(text))) for path, text in modules.items()}
    classes = _classes(nodes)
    inherited = {
        f"{path}:{name}"
        for key, node in classes.items()
        for path, name in _parents(
            key[0], node, _imported_names(nodes[key[0]]), classes
        ).values()
    }
    return [
        f"{entry} is inherited by no test class: remove it from STANDING_BASES"
        for entry in sorted(standing - inherited)
    ]


def _classes(nodes: dict[str, list[ast.AST]]) -> dict[tuple[str, str], ast.ClassDef]:
    """Map each class of the parsed modules by its module's path and its name."""
    return {
        (path, node.name): node
        for path, found in nodes.items()
        for node in found
        if isinstance(node, ast.ClassDef)
    }


TestMethod = ast.FunctionDef | ast.AsyncFunctionDef


def _imported_names(nodes: list[ast.AST]) -> dict[str, tuple[str, str]]:
    """Map each name a module imports to the file stem and the name it comes from."""
    names: dict[str, tuple[str, str]] = {}
    for n in nodes:
        if isinstance(n, ast.ImportFrom):
            stem = (n.module or "").rsplit(".", 1)[-1]
            names |= {a.asname or a.name: (stem, a.name) for a in n.names}
        elif isinstance(n, ast.Import):
            names |= {
                a.asname or a.name: ("", a.name.rsplit(".", 1)[-1]) for a in n.names
            }
    return names


def _parents(
    path: str,
    node: ast.ClassDef,
    imported: dict[str, tuple[str, str]],
    classes: dict[tuple[str, str], ast.ClassDef],
) -> dict[str, tuple[str, str]]:
    """Map each base, as written, to the scanned class it names: by its module, else by its name alone."""
    found = {}
    for base in node.bases:
        if isinstance(base, ast.Name):
            stem, name = imported.get(base.id, (Path(path).stem, base.id))
        elif isinstance(base, ast.Attribute):
            module = ast.unparse(base.value)
            stem, name = imported.get(module, ("", module))[1], base.attr
        else:
            continue
        # A package may hand on a class its module does not define.
        namesakes = [k for k in classes if k[1] == name]
        named = [k for k in namesakes if Path(k[0]).stem == stem] or namesakes
        # Two trees may hold a support module of one name; the nearest is meant.
        if named:
            nearest = max(named, key=lambda k: len(commonprefix((k[0], path))))
            found[ast.unparse(base)] = nearest
    return found


def _is_test_case(
    key: tuple[str, str],
    classes: dict[tuple[str, str], ast.ClassDef],
    parents: dict[tuple[str, str], dict[str, tuple[str, str]]],
) -> bool:
    """Return whether a class descends from unittest's TestCase through the scanned classes."""
    if any(ast.unparse(base).endswith("TestCase") for base in classes[key].bases):
        return True
    return any(
        _is_test_case(p, classes, parents) for p in parents[key].values() if p != key
    )


def _test_methods(c: ast.ClassDef) -> list[TestMethod]:
    """Return the test methods a class defines itself."""
    return [
        n for n in c.body if isinstance(n, TestMethod) and n.name.startswith("test")
    ]


def _foreign_base_problems(
    c: ast.ClassDef, parents: dict[str, tuple[str, str]], standing: frozenset[str]
) -> list[str]:
    """List the bases of a test class that are neither unittest's own nor in `standing`."""
    allowed = {base for base, (p, n) in parents.items() if f"{p}:{n}" in standing}
    allowed |= _FRAMEWORK_BASES - parents.keys()
    return [
        f"{c.lineno}: test class {c.name} inherits {base}; what tests share is "
        "a function or an object the test holds"
        for base in map(ast.unparse, c.bases)
        if base not in allowed
    ]


def _test_class_problems(c: ast.ClassDef, methods: list[TestMethod]) -> list[str]:
    """List what is wrong with the name of a class that carries tests, and with its methods' names."""
    problems = []
    if _TEST_AFFIX.search(c.name):
        problems.append(f"{c.lineno}: class {c.name} carries a Test affix")
    if _LEADING_ARTICLE.match(c.name):
        problems.append(f"{c.lineno}: class {c.name} starts with an article")
    if c.name.endswith("Case"):
        problems.append(f"{c.lineno}: class {c.name} is named a base and carries tests")
    problems += [
        f"{m.lineno}: {c.name}.{m.name} names a topic, not an outcome"
        for m in methods
        if len(m.name.split("_")) - 1 < FEWEST_OUTCOME_WORDS
    ]
    return problems


def check_test_names(b: Battery) -> None:
    """Hold the Python tests to the testing brief's rules on names and shared code."""
    b.note("test names")
    problems = []
    scanned: dict[str, str] = {}
    for target in TEST_NAME_TARGETS:
        modules = {
            rel(file): read_text(file)
            for file in sorted((ROOT / target).rglob("*.py"))
            if (file.name.startswith("test_") or "tests" in file.parts)
            and not any(p in ("__pycache__", ".runs") for p in file.parts)
        }
        problems += test_name_problems(modules, STANDING_BASES)
        scanned |= modules
    problems += stale_bases(scanned, STANDING_BASES)
    b.report(problems, "every scanned test name and test class fits the brief")


def check_python_syntax(b: Battery) -> None:
    """Compile every harness Python file in memory."""
    b.note("python syntax")
    problems = []
    for file in sorted((ROOT / "harness").rglob("*.py")):
        if "__pycache__" in file.parts:
            continue
        try:
            compile(file.read_text(encoding="utf-8"), str(file), "exec")
        except (SyntaxError, ValueError, UnicodeDecodeError) as exc:
            problems.append(f"python syntax error in {rel(file)}: {exc}")
    b.report(problems, "ok")
