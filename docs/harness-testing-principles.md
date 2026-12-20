# Harness Testing Principles

The harness ships a testing brief to every consumer and expects its tests to read as a specification. This document applies that brief to the harness's own suites. Those are the runtime tests under `scripts/agent-team/tests/`, the hook tests, the producer tests under `harness/tests/`, the eval bench and tools suites, and the three bash end-to-end suites. The language-agnostic principles live in the transported [`testing-principles.md`](../harness/core/.claude/skills/doctor/templates/testing-principles.md) template and are not restated here. This document carries the Python realization, the suite layout, and the rules on what not to test.

The suites are the harness's executable specification. The battery runs them on every edit, so a test that asserts implementation detail taxes every later refactor. A rule with no test is a rule the next refactor is free to break. The brief therefore pushes in two directions at once: every rule the code enforces has one test that names it, and nothing else is tested.

Sections follow: the pyramid and its measure, the mocking policy, the naming school, data construction, and what not to test. Then fixtures, running beside other tests, and the suite layout the battery runs.

## Test Pyramid

| Layer | Scope | I/O | Target share | Runner |
|---|---|---|---|---|
| Unit | one function or record over in-memory input | none | at least 70% | `unittest` |
| Integration | one script or package against a real temporary tree, real git, real subprocess | temporary directory only | at most 25% | `unittest` |
| End-to-end | one channel installed and exercised as a consumer would | throwaway clone or `HOME` | the three bash suites and the battery's render-faithfulness steps | bash under the battery |
| Contract nets | every command's printed contract, held across a refactor | a baseline checkout beside the tree | `harness/contract-nets.py`, which runs the three at the same time: `replay-ledgers.py` over the recorded eval ledgers, `fuzz-handoff.py` over synthetic ones, `fuzz-grading.py` over synthetic projects | the maintainer, before a refactor commit |

The layers are the code's levels of abstraction, and the transported brief's Test Pyramid, Seams, Coverage, and Cost sections state the rules; this document names where each lands here. The units are the pure engines over records and text: ledger arithmetic, schema checks, the tier derivation, the board's fix-source resolution, feature classification over a diff. The integration layer holds the parse boundaries and the process boundaries: reading a ledger from disk, running `git`, spawning a script. Tests at every layer are sociable, real collaborators below; the integration layer asserts the wiring, one representative decision per branch, never a collaborator's case table. The code side of the same rule is the Single Level of Abstraction Principle in [`harness-code-standards.md`](harness-code-standards.md#single-level-of-abstraction).

A suite reaches its units through the seam it tests. `handoff` is the one package that declares a surface, so its suites import that surface and a module split or merge there changes one re-export and moves no test. The `grading` and `changeset` suites import the submodule under test. The contract nets are what let the suites move under a refactor: they compare every command's output between a baseline checkout and the tree, and they never name a module. The measure of the suites is the coverage table below, never their count.

## Coverage

The shipped runtime is standard-library only, so no coverage tool runs. Coverage is logical, measured by rule and by input shape, never by line or by test count:

| Target | Measure | Current |
|---|---|---|
| 100% of reachable route rules | every rule name in the generated route-rule inventory appears in a test name or assertion | 67 of 68; `unroutable-state` is the exhaustive match's fallback and unreachable by construction |
| 100% of battery checks | every check function has a producer test that drives it on a synthetic tree | the lint, confinement, import-boundary, retired-paths, toolchain-pin, prose, and tools/eval sub-suite checks |
| 100% of decoders | every reader of agent-written input has a test per input shape in [Adversarial Inputs](#adversarial-inputs) | every decoder the design's threat-model table names has its own suite; no gate counts shapes |

A rule the inventory lists and no test names is untested, whatever the line count says. The remaining check functions, the rendered-parity, content-invariant, and sample steps, run against the real tree on every battery invocation; nothing drives them on a synthetic one.

## Mocking Policy

Ordered preference, first applicable wins:

1. **Real records.** Construct the frozen dataclass through its constructor. A record is cheap and immutable; a dict stand-in tests the wrong type.
2. **Real files.** A temporary directory per test holds a real ledger, a real `layout.toml`, a real git repository. The script under test reads them the way it reads a consumer's.
3. **Real subprocess.** A composition root is tested by running it, through `sys.executable`, against the temporary tree, and asserting on exit code and output.
4. **Injected fake.** A boundary the code already injects as a callable, such as the planner's git readers, receives a hand-written function returning fixed facts.
5. **Patched boundary attribute.** `unittest.mock.patch` on a module's `subprocess`, `shutil.which`, `datetime`, or `os.environ`, when a real process, tool, or clock cannot be arranged.

Never patch a function of the package under test, and never assert on how a double was called when the behavior it produced is already asserted. `MagicMock` appears only as the return value of a patched boundary. No mock framework beyond the standard library enters the tree.

## Test Naming

A failure report reads as a broken specification. The class names the subject or scenario as a noun phrase; the method names the outcome as a sentence.

| Element | Convention | Example |
|---|---|---|
| Module | `test_<seam family>.py`; the suite imports the seam it tests, through the package surface where the package declares one | `tests/handoff/test_routing.py` |
| Class | the subject or scenario as a bare noun phrase: no article, no `Test` affix | `ReviewRoundConvergence`, `WriteGate` |
| Shared fixture base | `<Subject>Case`: the world and the assertion helpers several classes share; it carries no test | `HandoffCase`, `DoctorCase` |
| Method | `test_` plus the outcome in plain words | `test_two_silent_starts_block_as_stalled` |
| Rule test | the method states the outcome and its body asserts the route rule or check name it pins | `test_an_unknown_abort_reason_escalates`, asserting `abort-unknown` |

A suite groups its tests by the subject a class names: one class per check, rule family, or scenario, so a report reads by subject. No `Test`-prefixed class and no topic-shaped method name (`test_ordering`, `test_invalid`) remains under `harness/`, `tools/`, or `evals/`; every class is a bare noun phrase and every method names an outcome.

## Test Data

The three-tier convention applies with Python spelling:

| Tier | Form | Example |
|---|---|---|
| Meaningful | an uppercase module constant named for its role | `CAPPED_ROUND = REVIEW_ROUND_CAP` |
| Irrelevant | a `SOME_` or `ANY_` constant, or a named default function | `SOME_REQ_ID`, `a_build_pass()` |
| Mystery | a bare literal in a test body | eliminated |

A named default is a zero-argument function that calls the type's constructor with irrelevant values; a test that cares about one field starts from the default and applies `dataclasses.replace`. A ledger fixture is built from records and written through the same serializer production uses, so a schema change moves one named default, not fifty JSON strings. The exception is a parse-boundary test, where the malformed bytes are the point and are written raw.

An expected value is derived from the inputs in the test body. A literal expected value that a reader cannot trace to an input is a mystery value.

## What Not to Test

The battery runs every suite on every edit, so an unnecessary test is a recurring cost. These shapes are removed when found and never added:

- **A test per private function.** Private helpers are covered through the public behavior that calls them. A private function that needs its own test is asking to become a module with a public contract. A rule reachable only by routing a whole ledger is the design smell: the unit that owns it gets a public seam and its own suite.
- **Interaction assertions.** Asserting that a double was called, in what order, or with which arguments, when the resulting behavior is already asserted.
- **A collaborator's case through its client.** A routing test does not re-assert schema validation or which round a cycle is in; a view test does not re-assert routing. Each case is tested once, at the unit that owns the logic; the client's test shows the collaborator was consulted.
- **The type checker's job.** No test passes a wrong type to see it rejected; `mypy --strict` owns that.
- **Duplicate levels.** A rule proven by a unit test is not proven again through the subprocess path. The integration test for a script asserts the wiring: exit code, output channel, one representative decision.
- **Whole-render snapshots.** A renderer test asserts the lines that carry the behavior under test. Byte-exact comparison is reserved for contracts whose bytes are the interface: canonical record serialization and generated inventories.
- **Combinatorial parametrization.** Boundary shapes from [Adversarial Inputs](#adversarial-inputs) appear once each; a cross product of them proves nothing further.
- **Narration.** No numbered guard list in a suite docstring, no phase comments, no assertion messages restating the assertion. The test names are the list.

## Adversarial Inputs

Every decoder of agent-written input has one test per applicable shape, named after the shape:

| Shape | Applies to |
|---|---|
| empty input | every reader |
| single item | every reader |
| missing file or first run | ledger, layout, notes, transcripts |
| truncated last line, missing trailing newline | ledger, transcripts |
| duplicate keys, NaN, deeply nested JSON | ledger |
| control bytes, direction marks, oversized line | ledger, diff, docs, connector output |
| CRLF line endings | rules file, ledger |
| symbolic or dash-prefixed git reference | change set, planner readers |
| unresolvable path, symlink escaping the tree | write guard, materialize, prune |

## Fixtures and Cleanup

- A test owns its world: one `TemporaryDirectory` registered with `addCleanup`, built in `setUp` or in the test body, never shared across tests.
- Environment isolation goes through `unittest.mock.patch.dict(os.environ, ...)`, including `HOME` and the transcript root, so a suite never reads the operator's `~/.claude`.
- A git repository fixture is created by the test with `user.name` and `user.email` set locally; no test depends on the operator's git configuration.
- No test writes outside its temporary directory or the repository's ignored scratch paths.
- Immutable module-level fixtures are allowed; a mutable module-level fixture is a defect.

## Running Beside Other Tests

The battery runs its Python test trees and the harness test scripts through one runner, `harness/verify_harness/suite_runner.py`. The hook suites of the sample step run one after the other, outside it. A test runs after the one before it unless it carries the `parallel_safe` mark its test tree defines:

```python
from tests.marks import parallel_safe

suite_mark = parallel_safe        # every class of the file


@parallel_safe                    # one class of an unmarked file
class ProtectedPaths(CommandFixture): ...


@parallel_safe(False)             # one class of a marked file that runs in order
class UsesAFixedPort(unittest.TestCase): ...
```

The mark is a claim about each test it covers: the test writes only under its own temporary directory and reads nothing another test changes. The rules of [Fixtures and Cleanup](#fixtures-and-cleanup) are what make the claim true.

- A class's own mark decides, then its file's `suite_mark`; with neither the class runs in order. A subclass does not inherit its parent's mark.
- In a discovery tree, each marked class runs as a process of its own, beside the others. All other classes run in one process, sorted by name.
- A suite script, as under `harness/tests/`, is one process and imports the mark as `from marks import parallel_safe`. It runs beside the others when its file is marked and no class in it opts out. The runner reads a script's source and does not import it. A form it is unsure of keeps the script in order: the mark under another name, a second assignment to `suite_mark`, the mark called with any argument.
- The decorator lives in the test tree, `tools/agent-dev/tests/marks.py` and `harness/tests/marks.py` today; a tree gets its own with its first marked test, and the copies are one text. The runner imports none of them. In a discovery tree it reads what the mark left on the class and the file, so the mark counts under any import name.
- The runner starts as many processes at once as the machine has cores. `VERIFY_HARNESS_WORKERS=1` runs them one after the other, which tells a test that fails only in company from one that fails alone.
- Steps run one after the other; the runner works inside a step.
- A discovery tree's run is held to its count: the tests that ran equal the tests discovery lists, or the step fails. A tree whose classes cannot be listed runs by plain discovery, in order; the step says so and fails on a run of no test. A suite script is held to its exit code.

A test is marked after repeated runs beside the others pass. A test that fails only in company is fixed at the test; the mark is never removed to hide it.

## Suite Layout

| Suite | Location | Loads the source how | Battery step |
|---|---|---|---|
| Runtime | `harness/core/scripts/agent-team/tests/`, mirroring `handoff/`, `grading/`, `changeset/` | package import from the engine directory | 4, per materialized sample |
| Stack slices | `harness/stacks/<stack>/scripts/agent-team/tests/grading/` | same, on synthetic layouts and the stack's shipped defaults; the project's layout only through the loader | 4 |
| Hooks | `harness/core/.claude/hooks/test_<hook>.py`, `harness/core/.vibe/hooks/test_<hook>.py`, `harness/core/.codex/hooks/test_<hook>.py` | runs the hook as a subprocess on stdin JSON | 4 |
| Producer | `harness/tests/`, one file per script plus the skeleton-layout pin | `_loader.load` by path, since the scripts keep hyphenated names; the pin imports the core package | 6 |
| Tools | `tools/agent-dev/tests/` | direct import | 6b |
| Eval bench | `evals/tests/` | direct import | 6bc |
| End-to-end | `harness/tests/test-*.sh` | installs a channel into a throwaway tree | 6c, 8, 9 |

`tools/harness-stats/` ships no suite of its own, though it owns the canonical `accounting.py`. That module is covered by the vendored copy's suite, `harness/core/scripts/agent-team/tests/test_accounting.py`, and battery step 2d holds the two copies byte-identical.

Install-time verification in a consumer runs the exact installed module list, never discovery; the battery's steps run discovery. Both are described in [`harness-system-design.md`](harness-system-design.md#the-battery).

## Checklist

Before a test lands, in this order:

1. Does the name read as an outcome, and does it contain the rule it pins?
2. Is every value named by role, declared irrelevant, or derived from an input?
3. Is the world built from real records and real files, with a double only at a process, tool, or clock boundary?
4. Does the test assert logic this unit adds, at the level that owns it, never a collaborator's case table?
5. Is the body linear: no branching, no loops, no try/except around the act?
6. Would deleting the test leave a rule in the inventory unnamed? If not, the test is redundant.
