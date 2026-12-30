"""Run the sample, harness, tools, and eval suites, and hold the generated branches to their release."""

import ast
import fnmatch
import re
import subprocess
import sys
import tempfile
import tomllib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import registry
from registry import ALL_TOOLS, STACKS
from task_runner import worker_count

from verify_harness.battery import (
    Battery,
    git_status,
)
from verify_harness.suite_runner import (
    Outcome,
    run_jobs,
    script_jobs,
    tree_jobs,
)
from verify_harness.text import HERE, ROOT, read_text, rel

# Control bytes minus newline and tab, stripped from subprocess output before
# the battery re-prints it.
_CTRL_RE = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]")
# The most tests of each suite that may start a process.
PYRAMID_LIMITS = HERE / "pyramid-limits.toml"
DISCOVER = (sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", ".")
SCRIPT_SUITE_FLOOR = 16
# The branches harness/release-branch.sh generates from a release tag.
RELEASE_BRANCHES = ("marketplace", "agent-team")
HOOK_SUITE_FLOOR = 4
PINNED_TOOLS = ("mypy", "bandit")
CONFINEMENT_BINARIES = ("squid", "socat")
# The sandbox-off declaration lives in the profiles module, whose claude
# profile emits the one --settings document; the launcher must ask for that
# document and pass it through verbatim, so all three links are pinned.
SANDBOX_OFF_NAME = "SANDBOX_OFF"
SANDBOX_OFF = {"sandbox": {"enabled": False, "failIfUnavailable": False}}
CLAUDE_PROFILE_NAME = "CLAUDE"
SETTINGS_FLAG = "--settings"
SETTINGS_SOURCE = 'SESSION_SETTINGS="$(config_py session-settings "$CONFIG"'
SETTINGS_PASSTHROUGH = 'SESSION_CMD+=("$SETTINGS_FLAG" "$SESSION_SETTINGS")'

# Per-stack build-binding file. Project builds carry no harness suite wiring,
# so zero .py references is the norm; a reference that exists must resolve.
BUILD_BINDINGS = {
    "go": "Makefile",
    "java-spring-boot": "build.gradle",
    "generic": "scripts/stack.sh",
}


def _printable(text: str) -> str:
    """Strip terminal control bytes from subprocess output."""
    return _CTRL_RE.sub("", text)


def _tests_under(scripts: Path) -> set[str]:
    """Return the sample-relative test files under one scripts tree."""
    return {
        f"{registry.ENGINE_DIR}/" + path.relative_to(scripts).as_posix()
        for path in (scripts / "tests").rglob("test_*.py")
    }


def _script_suites() -> tuple[str, ...]:
    """Derive the scripts-suite roster every sample receives from the source tree."""
    # Core ships most suites; the suite of the stack's shipped defaults comes
    # from each stack layer under the same path, so the intersection keeps only what every
    # sample receives. The floor keeps a shrunken source tree loud.
    core = _tests_under(HERE / "core" / "scripts" / "agent-team")
    per_stack = [
        _tests_under(HERE / "stacks" / stack / "scripts" / "agent-team")
        for stack in STACKS
    ]
    suites = tuple(sorted(core | set.intersection(*per_stack)))
    if len(suites) < SCRIPT_SUITE_FLOOR:
        raise RuntimeError(
            f"derived scripts-suite roster holds {len(suites)} files under "
            f"core+stacks scripts/agent-team/tests — below the {SCRIPT_SUITE_FLOOR}-suite "
            "floor; source tree broken?"
        )
    return suites


def _hook_suites() -> tuple[str, ...]:
    """Derive the hook-suite roster from the test siblings beside the shipped hooks."""
    suites = tuple(
        sorted(
            f"{directory}{path.name}"
            for directory in registry.HOOK_DIRS.values()
            for path in (HERE / "core" / directory).glob("test_*.py")
        )
    )
    if len(suites) < HOOK_SUITE_FLOOR:
        raise RuntimeError(
            f"derived hook-suite roster holds {len(suites)} files under "
            f"the hook directories of core — below the {HOOK_SUITE_FLOOR}-suite floor; "
            "source tree broken?"
        )
    return suites


SAMPLE_SCRIPT_SUITES = _script_suites()
SAMPLE_HOOK_SUITES = _hook_suites()
SAMPLE_SUITES = SAMPLE_SCRIPT_SUITES + SAMPLE_HOOK_SUITES


def _run_suite(
    b: Battery, argv: tuple[str, ...], cwd: Path, label: str
) -> subprocess.CompletedProcess[str] | None:
    """Run one suite process, reporting a failure and returning None when it fails."""
    result = subprocess.run(
        list(argv), capture_output=True, text=True, cwd=cwd, check=False
    )
    if result.returncode != 0:
        b.fail(label)
        b.show_fail(result.stdout + result.stderr)
        return None
    return result


def _sample_suite_passes(b: Battery, stack: str) -> bool:
    """Run one sample's scripts discovery and hook suites, reporting each failure."""
    sample = ROOT / "samples" / stack
    passing = True
    for suite in SAMPLE_SUITES:
        if not (sample / suite).is_file():
            b.fail(
                f"samples/{stack}/{suite} missing — every sample ships all "
                f"{len(SAMPLE_SUITES)} suites"
            )
            passing = False
    # Discovery skips a non-package directory without error, so a run that
    # collects zero tests is a failure, not a pass; the runner reports both.
    ran = _tree_suite_passes(
        b,
        sample / registry.ENGINE_DIR,
        f"samples/{stack}/{registry.ENGINE_DIR} test discovery",
    )
    if ran is None:
        passing = False
    for suite in SAMPLE_HOOK_SUITES:
        if not (sample / suite).is_file():
            continue
        if (
            _run_suite(b, (sys.executable, suite), sample, f"samples/{stack}/{suite}")
            is None
        ):
            passing = False
    return passing


def _commits_suites(stack: str) -> bool:
    """Say whether a sample declares its suites committed; any other sample holds none in git."""
    layout = ROOT / "samples" / stack / "scripts" / "layout.toml"
    try:
        harness = tomllib.loads(read_text(layout)).get("harness", {})
    except (OSError, tomllib.TOMLDecodeError):
        return False
    return isinstance(harness, dict) and harness.get("suites") == "committed"


def _scratch_install(stack: str) -> tuple[str, str] | None:
    """Install one stack into an empty directory, every tool surface on, and let the install run its suites.

    Returns the failed step's label and output, or None when both steps pass.
    It reports nothing itself, so installs can run beside each other.
    """
    with tempfile.TemporaryDirectory() as scratch:
        for label, argv in (
            (
                "init",
                (
                    sys.executable,
                    str(HERE / "init.py"),
                    stack,
                    scratch,
                    "scratch",
                    "the suites of a scratch install",
                    "",
                    ",".join(ALL_TOOLS),
                    "copy",
                ),
            ),
            (
                "materialize",
                (sys.executable, str(HERE / "materialize.py"), stack, scratch),
            ),
        ):
            result = subprocess.run(
                list(argv), capture_output=True, text=True, cwd=ROOT, check=False
            )
            if result.returncode != 0:
                return (
                    f"scratch install of {stack}: {label}",
                    result.stdout + result.stderr,
                )
    return None


def check_sample_suites(b: Battery) -> None:
    """Run every shipped suite: in place where a sample commits them, through a scratch install elsewhere."""
    b.note("sample test suites")
    if b.quick:
        b.skip("--quick: samples/ proven untouched by the guard")
        return
    committed = [stack for stack in STACKS if _commits_suites(stack)]
    if not committed:
        b.fail(
            'no sample declares [harness] suites = "committed" — one sample '
            "keeps the committed form under test"
        )
        return
    scratch = [stack for stack in STACKS if stack not in committed]
    # Each scratch install works in a directory of its own, so the installs
    # run beside each other and beside the committed samples' suites. Their
    # failures are reported afterwards, in the stacks' order. One worker runs
    # everything in order.
    if worker_count() == 1:
        passing = [_sample_suite_passes(b, stack) for stack in committed]
        failures = [_scratch_install(stack) for stack in scratch]
    else:
        with ThreadPoolExecutor(max_workers=max(len(scratch), 1)) as pool:
            installs = [pool.submit(_scratch_install, stack) for stack in scratch]
            passing = [_sample_suite_passes(b, stack) for stack in committed]
            failures = [install.result() for install in installs]
    for failure in failures:
        if failure is not None:
            b.fail(failure[0])
            b.show_fail(failure[1])
        passing.append(failure is None)
    if all(passing):
        b.record_pass(
            f"all suites pass (committed: {', '.join(committed)}; "
            f"scratch install: {', '.join(scratch) or 'none'})"
        )


def _build_file_references(build_file: Path) -> list[str]:
    """List the distinct .py paths a build file names."""
    return sorted(set(re.findall(r"[A-Za-z0-9_./-]+\.py", read_text(build_file))))


def _build_file_problems(b: Battery, stack: str) -> list[str]:
    """Check that one sample's build file exists and names only scripts that exist."""
    binding = BUILD_BINDINGS.get(stack)
    if binding is None:
        return [
            f"stack '{stack}' has no build-binding file declared — extend "
            "BUILD_BINDINGS in the sample build-file check"
        ]
    build_file = ROOT / "samples" / stack / binding
    if not build_file.is_file():
        return [
            f"samples/{stack}/{binding} missing — the stack's declared "
            "build-binding file"
        ]
    references = _build_file_references(build_file)
    if not references:
        b.record_pass(
            f"{stack}: 0 .py refs in {binding} — project builds carry no harness wiring"
        )
    return [
        f"samples/{stack}/{binding} references missing script '{reference}'"
        for reference in references
        if not (ROOT / "samples" / stack / reference).is_file()
    ]


def check_build_file_refs(b: Battery) -> None:
    """Refuse a dangling .py reference in any sample's build file."""
    b.note("sample build-file script refs")
    problems = [
        problem for stack in STACKS for problem in _build_file_problems(b, stack)
    ]
    b.report(problems, "build-file script paths resolve")


def check_deps_report(b: Battery) -> None:
    """Hold every tracked version pin consistent across its restatements."""
    b.note("pinned-version sync (deps-report, local half)")
    result = subprocess.run(
        [sys.executable, str(HERE / "deps-report.py")],
        capture_output=True,
        text=True,
        cwd=ROOT,
        check=False,
    )
    if result.returncode != 0:
        # deps-report echoes excerpts of agent-editable repo files.
        output = _printable(result.stdout + result.stderr).rstrip()
        b.fail(
            "deps-report found inconsistent version pins "
            f"(harness/deps-report.py)\n{output}"
        )
    else:
        b.record_pass("all pins consistent")


def check_sample_doctors(b: Battery) -> None:
    """Run the doctor inside every sample."""
    b.note("sample doctors")
    if b.quick:
        b.skip("--quick: samples/ proven untouched by the guard")
        return
    results = [
        _run_suite(
            b,
            (sys.executable, "scripts/agent-team/doctor.py", "check"),
            ROOT / "samples" / stack,
            f"doctor failed in samples/{stack}:",
        )
        for stack in STACKS
    ]
    if all(result is not None for result in results):
        b.record_pass("green")


def _harness_unit_suites() -> list[Path]:
    """List the maintainer-side test files under harness/tests, the renderer self-test aside."""
    return [
        path
        for path in sorted(HERE.glob("tests/**/test_*.py"))
        if not any(
            part in ("core", "stacks", "init", "__pycache__")
            for part in path.relative_to(HERE).parts
        )
        and path.name != "test_render_agent_mirrors.py"
    ]


def check_unit_suites(b: Battery) -> None:
    """Run every maintainer-side unit suite."""
    b.note("harness unit suites")
    if b.quick:
        b.skip(
            "--quick: harness/ untouched by the guard; the full battery covers "
            "what the suites read outside the guarded trees"
        )
        return
    suites = _harness_unit_suites()
    if not suites:
        b.fail("no harness unit suites found — the step went vacuous")
        return
    outcome = run_jobs(script_jobs(suites, ROOT), workers=worker_count())
    b.add_suite_times(
        [(rel(t.label), t.seconds, t.parallel) for t in outcome.times], outcome.wall
    )
    for script, output in outcome.failures:
        b.fail(f"{rel(script)} did not pass:")
        b.show_fail(_printable(output))
    if not outcome.failures and _holds_pyramid(b, "harness/tests", outcome):
        b.record_pass(f"{len(suites)} suites pass")


def _unshipped_modules(install_sh: Path) -> list[str]:
    """List the tool's modules its installer never names in a copy line."""
    # A filename surviving only in a comment, echo, or printf row is
    # reporting, not shipping.
    reporting = re.compile(r"^\s*(#|echo\b|printf\b)")
    code = "\n".join(
        line
        for line in install_sh.read_text().splitlines()
        if not reporting.match(line)
    )
    shipped = [
        *sorted(install_sh.parent.glob("*.py")),
        *sorted(install_sh.parent.glob("*.sh")),
    ]
    return [
        f"{rel(install_sh)} does not ship {module.name}"
        for module in shipped
        if not module.name.startswith("test_")
        and module.name != "install.sh"
        and module.name not in code
    ]


def check_tools_install_complete(b: Battery) -> None:
    """Hold every tool's installer to shipping each of its non-test modules."""
    b.note("tools install completeness")
    problems = [
        problem
        for install_sh in sorted((ROOT / "tools").glob("*/install.sh"))
        for problem in _unshipped_modules(install_sh)
    ]
    b.report(problems, "every shipped tools/*/*.py and *.sh is named in its install.sh")


def _toolchain_pin_problems(dockerfile_text: str, required_ruff: str) -> list[str]:
    """Check the dev image's Python toolchain pins and its confinement binaries."""
    pins = dict(re.findall(r"'(ruff|mypy|bandit)==([0-9][0-9.]*)'", dockerfile_text))
    problems = []
    if pins.get("ruff") != required_ruff:
        problems.append(
            f"Dockerfile pins ruff=={pins.get('ruff')} but pyproject "
            f"required-version is {required_ruff}"
        )
    problems.extend(
        f"Dockerfile does not ==-pin {tool}"
        for tool in PINNED_TOOLS
        if tool not in pins
    )
    # The tripwire guards the removed curl|bash installer idiom returning; it
    # is not a general remote-execution barrier.
    if re.search(
        r"\|\s*(sudo\s+|env\s+)?(/usr/bin/|/bin/)?(ba|da|z)?sh\b", dockerfile_text
    ):
        problems.append("Dockerfile pipes into a shell (curl|bash-style idiom)")
    problems.extend(
        f"Dockerfile does not install {binary} — a confinement control, not a dev tool"
        for binary in CONFINEMENT_BINARIES
        if not re.search(rf"^\s*(?!#).*\b{binary}\b", dockerfile_text, re.MULTILINE)
    )
    return problems


def _workflow_pin_problems(dockerfile_text: str) -> list[str]:
    """Hold the CI workflow's Python tool pins equal to the dev image's."""
    workflow = ROOT / ".github/workflows/checks.yml"
    if not workflow.is_file():
        return [f"{rel(workflow)} missing — the push-time gate has no workflow to pin"]
    image = dict(re.findall(r"'(ruff|mypy|bandit)==([0-9][0-9.]*)'", dockerfile_text))
    ci = dict(
        re.findall(
            r'"(ruff|mypy|bandit)==([0-9][0-9.]*)"',
            workflow.read_text(encoding="utf-8"),
        )
    )
    problems = [
        f"checks.yml does not ==-pin {tool}"
        for tool in ("ruff", *PINNED_TOOLS)
        if tool not in ci
    ]
    problems.extend(
        f"checks.yml pins {tool}=={ci[tool]} but the Dockerfile pins {image.get(tool)}"
        for tool in ci
        if tool in image and ci[tool] != image[tool]
    )
    return problems


EVAL_EGRESS_NAME = "BUILD_EGRESS_HOSTS"
ALLOW_FLAG = "--allow"


def _bindings(tree: ast.Module, name: str) -> int:
    """Count the places that bind the name, in any form of assignment."""
    return sum(
        isinstance(node, ast.Name)
        and node.id == name
        and isinstance(node.ctx, ast.Store)
        for node in ast.walk(tree)
    )


def _stated_hosts(tree: ast.Module) -> tuple[str, ...]:
    """Return the hosts the runner's one tuple of literal strings states, none when it states them any other way."""
    if _bindings(tree, EVAL_EGRESS_NAME) != 1:
        return ()
    try:
        hosts = ast.literal_eval(_assigned(tree, EVAL_EGRESS_NAME) or ast.Tuple([]))
    except (ValueError, TypeError):
        return ()
    literal = isinstance(hosts, tuple) and all(isinstance(h, str) for h in hosts)
    return hosts if literal else ()


def _flag_uses(tree: ast.Module) -> int:
    """Count the places that spell the allow flag."""
    return sum(
        isinstance(node, ast.Constant) and node.value == ALLOW_FLAG
        for node in ast.walk(tree)
    )


def egress_subset_problems(run_eval_text: str, policy_text: str) -> list[str]:
    """Check that the hosts the eval runner allows sit inside the shipped egress policy."""
    # A check that reads no host passes every host, so a runner whose hosts
    # cannot be read is a problem itself.
    try:
        tree = ast.parse(run_eval_text)
    except SyntaxError:
        return ["evals/run_eval.py does not parse, so its --allow hosts are unchecked"]
    hosts = _stated_hosts(tree)
    # One tuple and one place that passes it on: a second of either could
    # allow a host this check never reads.
    if not hosts or _flag_uses(tree) != 1:
        return [
            f"evals/run_eval.py must state its --allow hosts in one {EVAL_EGRESS_NAME} "
            "assignment, a tuple of literal strings, and spell --allow once; "
            "its hosts could not be read"
        ]
    try:
        allowed = set(tomllib.loads(policy_text)["egress"]["allow"])
    except (tomllib.TOMLDecodeError, KeyError, TypeError) as exc:
        return [f"claude-dev.toml lacks egress.allow ({exc!r})"]
    stray = sorted(set(hosts) - allowed)
    if stray:
        return [
            "eval runner --allow hosts missing from claude-dev.toml "
            f"egress.allow: {', '.join(stray)}"
        ]
    return []


def _egress_subset_problems() -> list[str]:
    """Check the eval runner in this tree against the shipped egress policy."""
    run_eval = ROOT / "evals" / "run_eval.py"
    policy = ROOT / "tools/agent-dev/claude-dev.toml"
    if not (run_eval.exists() and policy.exists()):
        return []
    return egress_subset_problems(
        run_eval.read_text(encoding="utf-8"), policy.read_text(encoding="utf-8")
    )


def _assigned(tree: ast.Module, name: str) -> ast.expr | None:
    """Return the value one module-level assignment gives a name."""
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == name
            for target in node.targets
        ):
            return node.value
    return None


def _is_literal(node: ast.expr | None, value: object) -> bool:
    """Check that an expression is the literal spelling of one value."""
    if node is None:
        return False
    try:
        return bool(ast.literal_eval(node) == value)
    except ValueError:
        return False


def _reads_name(tree: ast.Module, function: ast.expr | None, name: str) -> bool:
    """Check that the module-level function an expression names reads a name."""
    if not isinstance(function, ast.Name):
        return False
    return any(
        isinstance(node, ast.Name) and node.id == name
        for definition in tree.body
        if isinstance(definition, ast.FunctionDef) and definition.name == function.id
        for node in ast.walk(definition)
    )


def _profile_declares_sandbox_off(profiles_text: str) -> bool:
    """Check that the claude profile delivers by --settings a document built on the declaration."""
    # The syntax tree, never the text: a declaration inside a comment, or a
    # settings flag on another tool's profile, proves nothing about claude.
    try:
        tree = ast.parse(profiles_text)
    except SyntaxError:
        return False
    profile = _assigned(tree, CLAUDE_PROFILE_NAME)
    if not isinstance(profile, ast.Call):
        return False
    keywords = {keyword.arg: keyword.value for keyword in profile.keywords}
    return (
        _is_literal(_assigned(tree, SANDBOX_OFF_NAME), SANDBOX_OFF)
        and _is_literal(keywords.get("settings_flag"), SETTINGS_FLAG)
        and _reads_name(tree, keywords.get("session_settings"), SANDBOX_OFF_NAME)
    )


def _launcher_passes_settings(launcher_text: str) -> bool:
    """Check that the launcher fetches the settings document and passes it to the session."""
    code = "\n".join(
        line for line in launcher_text.splitlines() if not line.lstrip().startswith("#")
    )
    return SETTINGS_SOURCE in code and SETTINGS_PASSTHROUGH in code


def check_pod_toolchain_pins(b: Battery) -> None:
    """Hold the dev image's toolchain pins and confinement controls to their sources."""
    b.note("claude-dev toolchain and confinement pins")
    dockerfile = ROOT / "tools/agent-dev/Dockerfile"
    launcher = ROOT / "tools/agent-dev/agent-dev"
    profiles_module = ROOT / "tools/agent-dev/agent_dev_profiles.py"
    pyproject = ROOT / "pyproject.toml"
    missing = [
        path
        for path in (dockerfile, launcher, profiles_module, pyproject)
        if not path.exists()
    ]
    if missing:
        b.fail(f"pod-toolchain gate: {', '.join(rel(m) for m in missing)} missing")
        return
    try:
        required = tomllib.loads(pyproject.read_text(encoding="utf-8"))["tool"]["ruff"][
            "required-version"
        ]
    except (tomllib.TOMLDecodeError, KeyError) as exc:
        b.fail(f"pyproject.toml lacks tool.ruff.required-version ({exc!r})")
        return
    problems = _toolchain_pin_problems(dockerfile.read_text(encoding="utf-8"), required)
    problems.extend(_workflow_pin_problems(dockerfile.read_text(encoding="utf-8")))
    # Claude's in-process sandbox needs bubblewrap, which cannot create a user
    # namespace under Docker's default seccomp profile.
    if not (
        _profile_declares_sandbox_off(profiles_module.read_text(encoding="utf-8"))
        and _launcher_passes_settings(launcher.read_text(encoding="utf-8"))
    ):
        problems.append(
            "the sandbox-off --settings injection is broken: the claude profile "
            "must declare it and deliver it by --settings, and the launcher must "
            "fetch and pass its document "
            "(bubblewrap cannot create a user namespace under the default "
            "seccomp profile; see the Dockerfile)"
        )
    problems.extend(_egress_subset_problems())
    b.report(
        problems,
        f"ruff {required} matches pyproject; mypy/bandit pinned; checks.yml pins "
        "match the image; no pipe-to-shell idiom; squid/socat present; sandbox-off "
        "injection present; eval --allow hosts within the shipped egress policy",
    )


def _quick_skip_proof(b: Battery) -> str | None:
    """Return the joint clean-tree proof that lets the tools and eval suites skip, or None."""
    # The proof is joint: the eval suites are the only executable coverage of
    # tools/harness-stats/accounting.py, so a per-tree skip would leave a
    # tools/ edit untested.
    if not b.quick:
        return None
    if git_status("tools/", "evals/"):
        return None
    return "tools/ and evals/ clean vs HEAD (joint proof; full battery at push)"


def _dev_artifacts() -> list[str]:
    """List the gitignored dev-run artifacts, the one input class git status cannot see."""
    results = ROOT / "evals" / "results"
    candidates = [
        results / "TREND-dev.md",
        *sorted(results.glob("TRIAL-*-dev.md")),
        *sorted((results / "runs").glob("dev-*")),
    ]
    return [path.relative_to(ROOT).as_posix() for path in candidates if path.exists()]


def _summarize_check(b: Battery) -> bool:
    """Re-render every derived eval view and report drift."""
    return (
        _run_suite(
            b,
            (sys.executable, "evals/summarize.py", "--check"),
            ROOT,
            "eval derived views drifted from the run folders:",
        )
        is not None
    )


def _discovered_suite_passes(b: Battery, cwd: Path, label: str) -> str | None:
    """Run unittest discovery from cwd, returning the test count or None on failure or vacuity."""
    result = _run_suite(b, DISCOVER, cwd, f"{label} did not pass:")
    if result is None:
        return None
    ran = re.search(r"Ran (\d+) tests?", result.stderr)
    if ran is None or int(ran.group(1)) == 0:
        b.fail(f"{label} collected zero tests — the suite went vacuous")
        return None
    return ran.group(1)


def _tree_outcome_passes(b: Battery, label: str, outcome: Outcome) -> str | None:
    """Report one tree's run, returning the test count or None on failure."""
    b.add_suite_times(
        [
            (f"{label}: {_printable(t.label)}", t.seconds, t.parallel)
            for t in outcome.times
        ],
        outcome.wall,
    )
    for job, output in outcome.failures:
        b.fail(f"{label} did not pass: {_printable(job)}")
        b.show_fail(_printable(output))
    if outcome.failures:
        return None
    if outcome.dropped() or outcome.ran == 0:
        b.fail(
            f"{label} ran {outcome.ran} of the {outcome.listed} tests discovery "
            "lists — a job dropped tests or the suite went vacuous"
        )
        return None
    return str(outcome.ran)


def pyramid_problem(label: str, outcome: Outcome, limits: dict[str, int]) -> str | None:
    """Say how a suite breaks its limit of tests that start a process; None when it holds it."""
    if outcome.starting is None:
        return f"{label}: a job printed no count of the tests that start a process"
    limit = limits.get(label)
    if limit is None:
        return f"{label} has no limit in {rel(PYRAMID_LIMITS)}; it has {outcome.starting} tests that start a process"
    if outcome.starting > limit:
        return (
            f"{label}: {outcome.starting} tests start a process, the limit is {limit}. "
            "Fix: test the rule apart from its I/O, or remove a higher test a lower "
            f"one covers. Raising the limit in {rel(PYRAMID_LIMITS)} needs its reason there"
        )
    return None


def _holds_pyramid(b: Battery, label: str, outcome: Outcome) -> bool:
    """Hold one suite to its limit, and print its share and any room the limit leaves."""
    limits = tomllib.loads(read_text(PYRAMID_LIMITS))["starts-a-process"]
    problem = pyramid_problem(label, outcome, limits)
    if problem is not None:
        b.fail(problem)
        return False
    share = round(100 * (outcome.starting or 0) / outcome.ran)
    room = limits[label] - (outcome.starting or 0)
    hint = f"; {room} below the limit on this machine" if room else ""
    print(f"  {label}: {share}% of {outcome.ran} tests start a process{hint}")
    return True


def _tree_suite_passes(b: Battery, cwd: Path, label: str) -> str | None:
    """Run a discovery tree through the suite runner, returning the test count or None on failure."""
    jobs = tree_jobs(cwd)
    if jobs is None:
        # The classes could not be listed, a failed import among the causes;
        # plain discovery runs the tree and reports what is wrong with it.
        print(
            f"  {label}: the classes could not be listed; run in order, with no process count"
        )
        return _discovered_suite_passes(b, cwd, label)
    outcome = run_jobs(jobs, workers=worker_count())
    ran = _tree_outcome_passes(b, label, outcome)
    if ran is None or not _holds_pyramid(b, label, outcome):
        return None
    return ran


def _toolboxes() -> list[Path]:
    return sorted(d.parent for d in (ROOT / "tools").glob("*/tests") if d.is_dir())


def check_tools_suites(b: Battery) -> None:
    """Run every toolbox's suite tree from its root, marked classes side by side."""
    b.note("tools unit suites")
    proof = _quick_skip_proof(b)
    if proof:
        b.skip(f"--quick: {proof}")
        return
    toolboxes = _toolboxes()
    if not toolboxes:
        b.fail("no tools unit suites found — the step went vacuous")
        return
    results = [_tree_suite_passes(b, box, f"{rel(box)}/tests") for box in toolboxes]
    if all(result is not None for result in results):
        b.record_pass(f"{len(toolboxes)} toolbox suites pass")


def _tracked_dev_runs() -> list[str]:
    """List the dev-run artifacts git tracks despite their local-only contract."""
    tracked = subprocess.run(
        ["git", "ls-files", "--", "evals/results"],
        capture_output=True,
        text=True,
        cwd=ROOT,
        check=False,
    )
    return [
        path
        for path in tracked.stdout.splitlines()
        if path.startswith("evals/results/runs/dev-")
        or path == "evals/results/TREND-dev.md"
        or fnmatch.fnmatchcase(path, "evals/results/TRIAL-*-dev.md")
    ]


def _eval_gates_pass(b: Battery) -> str | None:
    """Run the eval suites and the three gates over the committed run folders."""
    tests_dir = ROOT / "evals" / "tests"
    suites = (
        [
            path
            for path in sorted(tests_dir.rglob("test_*.py"))
            if "__pycache__" not in path.parts
        ]
        if tests_dir.is_dir()
        else []
    )
    if not suites:
        b.fail("no eval bench suites found — the step went vacuous")
        return None
    ran = _tree_suite_passes(b, ROOT / "evals", "evals/tests")
    if ran is None or not _summarize_check(b):
        return None
    leak = _run_suite(
        b,
        (sys.executable, "evals/run_eval.py", "--leak-scan"),
        ROOT,
        "committed eval run folders carry host identity:",
    )
    if leak is None:
        return None
    dev_tracked = _tracked_dev_runs()
    if dev_tracked:
        b.fail("dev eval runs are local-only but git tracks:")
        b.show_fail("\n".join(dev_tracked))
        return None
    return (
        f"{len(suites)} suites pass ({ran} tests), derived views current,"
        " run folders leak-free, no dev run tracked"
    )


def check_eval_suites(b: Battery) -> None:
    """Run the eval bench suites and the derived-view, leak, and dev-run gates."""
    b.note("eval bench unit suites")
    proof = _quick_skip_proof(b)
    if proof:
        # The dev artifacts are git-invisible, so the derived-view gate still
        # runs over them before the rest skips.
        dev = _dev_artifacts()
        if not dev:
            b.skip(f"--quick: {proof}")
        elif _summarize_check(b):
            b.skip(
                f"--quick: {proof}; derived views validated first for the "
                f"git-invisible dev artifacts: {', '.join(dev)}"
            )
        return
    verdict = _eval_gates_pass(b)
    if verdict:
        b.record_pass(verdict)


def check_generated_branches(b: Battery) -> None:
    """Hold the local marketplace and agent-team branches to the latest release tag.

    Run under --quick too: the branches are built from a tag, so no pending
    change in the tree can alter them.
    """
    b.note("generated branches")
    for branch in RELEASE_BRANCHES:
        proc = subprocess.run(
            ["sh", str(HERE / "release-branch.sh"), "check", branch],
            capture_output=True,
            text=True,
            cwd=ROOT,
            check=False,
        )
        if proc.returncode:
            b.fail(f"{branch} branch: {proc.stderr.strip()}")
        else:
            b.record_pass(proc.stdout.strip())
