# Harness Testing Principles

The harness ships a testing brief to every consumer and expects its tests to read as a specification. This document applies that brief to the harness's own suites. Those are the runtime tests under `scripts/agent-team/tests/`, the hook tests, the producer tests under `harness/tests/`, the eval bench and tools suites, and the three bash end-to-end suites. The language-agnostic principles live in the transported [`testing-principles.md`](../harness/core/.claude/skills/doctor/templates/testing-principles.md) template and are not restated here. This document carries the Python realization, the suite layout, and the rules on what not to test.

The suites are the harness's executable specification. The battery runs them on every edit, so a test that asserts implementation detail taxes every later refactor. A rule with no test is a rule the next refactor is free to break. The brief therefore pushes in two directions at once: every rule the code enforces has one test that names it, and nothing else is tested.

Where the goals pull apart, the order is protection, readability, speed. A faster suite is welcome when it follows from a clearer one. No test loses its real collaborator, and no rule its test, to save time.

Sections follow: the pyramid and its measure, the mocking policy, the naming school, shared test code, data construction, and what not to test. Then fixtures, running beside other tests, and the suite layout the battery runs.

## Test Pyramid

| Layer | Scope | I/O | Target share | Runner |
|---|---|---|---|---|
| Unit | one function or record over in-memory input | none | at least 70% | `unittest` |
| Integration | one script or package against a real temporary tree, real git, real subprocess | temporary directory only | at most 25% | `unittest` |
| End-to-end | one channel installed and exercised as a consumer would | throwaway clone or `HOME` | the three bash suites and the battery's render-faithfulness steps | bash under the battery |
| Contract nets | every command's printed contract, held across a refactor | a baseline checkout beside the tree | `harness/contract-nets.py`, which runs the three at the same time: `replay-ledgers.py` over the recorded eval ledgers, `fuzz-handoff.py` over synthetic ones, `fuzz-grading.py` over synthetic projects | the maintainer, before a refactor commit |

The layers are the code's levels of abstraction, and the transported brief's Test Pyramid, Seams, Coverage, and Cost sections state the rules; this document names where each lands here. The units are the pure engines over records and text: ledger arithmetic, schema checks, the tier derivation, the board's fix-source resolution, feature classification over a diff. The integration layer holds the parse boundaries and the process boundaries: reading a ledger from disk, running `git`, spawning a script. Tests at every layer are sociable, real collaborators below; the integration layer asserts the wiring, one representative decision per branch, never a collaborator's case table. The code side of the same rule is the Single Level of Abstraction Principle in [`harness-code-standards.md`](harness-code-standards.md#single-level-of-abstraction).

A suite reaches its units through the seam it tests. `handoff` is the one package that declares a surface, so its suites import that surface and a module split or merge there changes one re-export and moves no test. The `grading` and `changeset` suites import the submodule under test. The contract nets are what let the suites move under a refactor: they compare every command's output between a baseline checkout and the tree, and they never name a module. The measure of the suites is the coverage table below, never their count.

The battery counts the tests that start a process while it runs each suite, and prints their share. `harness/pyramid-limits.toml` holds the most each suite may have; one more fails the battery. A limit goes down as tests move, and raising one needs its reason in the file.

The 70% target sits below the shipped brief's 80%, because much of this code drives git and files.

### Decisions Apart From I/O

A rule reaches the unit layer when its code reads no file, runs no git and starts no process. This is the Humble Object pattern: one function gathers the facts, and a second, pure function decides over them.

- The decision takes records and values, and its cases are unit tests.
- The gathering function holds no rule. One integration test shows that it reads the real source and passes the facts on.
- A rule that only a repository or a child process can reach is separated first. Patching the package's own functions is no substitute.
- The separation is a refactor of the engine: the contract nets print no difference.

Every engine starts git through `gitcall.py`, the gateway that guards the engines against git's mechanics. Its suite holds how each operation answers, against real git. The readers of a diff or a numstat hold the format cases, over text. A suite above both tests its own rules over values, and each connection once.

The commit a slice starts from shows the steps. While one function asks git and decides, the rule is reachable only through the command and a real repository:

```python
def test_a_commit_in_the_intakes_own_second_is_the_start(self):
    self.write_log(an_intake())
    same_second = self.commit(self.root, SOME_TS)

    self.assertEqual(self.recorded_starts(), [{"commit": same_second}])
```

1. Name the facts the decision needs: the moment the slice opened, and for each repository its commit and commit time.
2. Give them a type, `Head`, and write the test against a function that takes it. The test fails, because the function does not exist.
3. Move the comparison into that function, `starting_commits` in `handoff/slice_start.py`. The entry keeps the git calls.
4. State each case with a value in place of a commit.
5. Keep one test through the command for each connection: the project's repository, a member's, and the ledger.
6. Run `harness/mutation-check.py --against` the last commit, then the contract nets.

The same case over values:

```python
def test_a_commit_in_the_openings_own_second_is_the_start(self):
    head = a_head(seconds=int(THE_OPENING))

    self.assertEqual(starting_commits(THE_OPENING, head, {}), {"commit": A_COMMIT})
```

## Coverage

The shipped runtime is standard-library only, so no coverage tool runs. Coverage is semantic: a rule is covered when breaking it fails a test in the suite of the unit that owns it. A test that only mentions the rule covers nothing. The targets are counted by rule and by input shape, never by line or by test count:

| Target | Measure | Current |
|---|---|---|
| 100% of reachable route rules | breaking the rule fails a test in the routing suites | not measured; a test names 67 of the 68 rules in the generated inventory, and `unroutable-state` is unreachable by construction |
| 100% of battery checks | every check function has a producer test that drives it on a synthetic tree | the lint, confinement, import-boundary, retired-paths, toolchain-pin, prose, stack-token, root-link, spec-version, and tools/eval sub-suite checks |
| 100% of decoders | every reader of agent-written input has a test per input shape in [Adversarial Inputs](#adversarial-inputs) | every decoder the design's threat-model table names has its own suite; no gate counts shapes |

A rule the inventory lists and no test names is untested. A rule a test names is covered only once a planted defect shows it. The remaining check functions, the rendered-parity, content-invariant, and sample steps, run against the real tree on every battery invocation; nothing drives them on a synthetic one.

### Mutation Testing

Whether two tests overlap is decided by the defects they catch, never by their names. The check runs before a test is removed or moved, and on a rule that changed:

1. Plant one defect at a time in the code the test covers: a condition negated, a branch never taken, a result dropped.
2. Record which tests fail for each defect, in the old suite and in the new one.
3. A defect that only the old suite catches gets a test at the lowest layer that can hold it.
4. A defect that neither suite catches is an open gap when it changes behavior, and it gets a unit test.
5. A higher test is redundant when lower tests catch every defect it catches. It stays when it is the one test of a connection.

`harness/mutation-check.py` plants the defects of step 1 in a scratch copy of a runtime engine and lists the ones the tests miss. `--against REF` tries those on the tests at a commit and marks what the change lost. It plants no new defect after two minutes unless told otherwise, and the battery never runs it. There is no score to reach: a missed defect that no caller can see needs no test.

## Mocking Policy

Ordered preference, first applicable wins:

1. **Real records.** Construct the frozen dataclass through its constructor. A record is cheap and immutable; a dict stand-in tests the wrong type.
2. **Real files.** A temporary directory per test holds a real ledger, a real `layout.toml`, a real git repository. The script under test reads them the way it reads a consumer's. The developer's own git settings decide no result: `tests/git_settings.py` of the engine's tests takes them out of the process, called by the test package or the shared loader. A shell suite exports the same variables.
3. **Real subprocess.** A composition root is tested by running it, through `sys.executable`, against the temporary tree, and asserting on exit code and output.
4. **Injected fake.** A boundary the code already injects as a callable, such as the planner's git readers, receives a hand-written function returning fixed facts.
5. **Patched boundary attribute.** `unittest.mock.patch` on a module's `subprocess`, `shutil.which`, `datetime`, or `os.environ`, when a real process, tool, or clock cannot be arranged.

Never patch a function of the package under test, and never assert on how a double was called when the behavior it produced is already asserted. `MagicMock` appears only as the return value of a patched boundary. No mock framework beyond the standard library enters the tree.

## Test Naming

A failure report reads as a broken specification. The class names the subject or scenario as a noun phrase; the method names the outcome as a sentence. The naming style is inspired by John Ferguson Smart's *JUnit Kung Fu*.

The class is the context, and the method is what holds in it. Class and method read together as one statement, so the method does not repeat the class. `WriteGate` with `test_a_rename_outside_the_tree_is_refused` tells a reader what broke without opening the file.

| Element | Convention | Example |
|---|---|---|
| Module | `test_<seam family>.py`; the suite imports the seam it tests, through the package surface where the package declares one | `tests/handoff/test_routing.py` |
| Class | the subject or scenario as a bare noun phrase: no article, no `Test` affix | `ReviewRoundConvergence`, `WriteGate` |
| Method | `test_` plus the outcome in plain words | `test_two_silent_starts_block_as_stalled` |
| Rule test | the method states the outcome and its body asserts the route rule or check name it pins | `test_an_unknown_abort_reason_escalates`, asserting `abort-unknown` |

The bash end-to-end suites follow the same style. Each check hands its helper one sentence that states the outcome, as in `expect "a former name still calls its verb"`. A failure prints that sentence.

A suite groups its tests by the subject a class names: one class per check, rule family, or scenario, so a report reads by subject. A method name says what is true, not what is looked at: `test_a_folder_without_commits_has_no_head`, never `test_head_commit`.

Battery step 1j holds the part a scan can judge under `harness/`, `tools/`, and `evals/`. It reads every module of the test trees and follows a base imported by name across files. It refuses a `Test` affix, a leading article, a `Case` suffix on a class that carries tests, and a method name of one or two words. Whether a longer name states an outcome is the reviewer's question.

## Shared Test Code

Test classes share code by composition. A test class inherits `unittest.TestCase` and nothing else, so its own body shows every world it builds and every step it takes.

| What is shared | Form | Example |
|---|---|---|
| The world a test acts in | a function that takes the test, registers its cleanup there and returns an object the test holds | `self.world = a_world(self)` |
| The tested object, ready for use | a function that builds a new one per call and hides only what no expectation depends on | `self.ledger = a_ledger(self)` |
| A step on that world | a method of the object | `self.tool.access("--rw", path)` |
| A variation of a world | a further function or object that is given the first; never a subclass | `Tool(self.world, "claude-dev")` |
| An assertion | a function that takes the test first | `assert_refused(self, result, "filesystem root")` |
| An irrelevant value | a constant of the test tree's `support` module, imported by name | `from tests.support import SOME_REQ_ID` |
| One behavior of several implementations | one test that loops over them with `subTest` | `for command in COMMANDS:` |

A `SOME_` constant that a second file needs moves to `support`; a value that decides an outcome stays in the file of its tests, even when two files repeat it.

A shared object holds no test and asserts nothing about the behavior under test. A step the test depends on raises when it fails. A class asks for the parts it uses: a test that needs a folder does not receive a repository.

Battery step 1j refuses a test class with any other base, including one it cannot find on a class that defines a test.

## Test Data

The three-tier convention applies with Python spelling:

| Tier | Form | Example |
|---|---|---|
| Meaningful | an uppercase module constant named for its role | `CAPPED_ROUND = REVIEW_ROUND_CAP` |
| Irrelevant | a `SOME_` or `ANY_` constant, or a named default function | `SOME_REQ_ID`, `a_build_pass()` |
| Mystery | a bare literal in a test body | eliminated |

A value that a rule compares or calculates with is meaningful. A value that only passes through, the same going in and coming out, may carry `SOME_`: a policy allows `SOME_DOMAIN`, and the printed list holds `SOME_DOMAIN`.

A named default is a function that calls the type's constructor with irrelevant values. A test that cares about one field starts from the default and applies `dataclasses.replace`. A raw ledger record is a dict, and its default takes the fields as keywords: `a_slice_record("build-pass", author=IMPLEMENTER)`. After the test handle, one positional value is allowed where the function's name makes it plain; every further value is a keyword. A ledger fixture is built from records and written through the same serializer production uses, so a schema change moves one named default, not fifty JSON strings. The exception is a parse-boundary test, where the malformed bytes are the point and are written raw.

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

## Test Smells

Most names follow Gerard Meszaros, *xUnit Test Patterns*. A review names the smell and its fix:

| Smell | Sign in these suites | Fix |
|---|---|---|
| General Fixture | a shared world builds files that most of its tests never read | each test builds the minimal world it needs, through named defaults |
| Test Code Duplication | several suites define the same `git` or `commit` helper, or the same `SOME_` constant | one creation method in the test tree's support module |
| Eager Test | one test drives several behaviors, and its name covers only one | one test per behavior; an end-to-end test may assert one run's several outputs |
| Conditional Test Logic | a loop or branch in the test decides what is asserted | a linear body; a simulator the test needs is a unit with its own tests |
| Slow Test | a rule is proven through a child process or a repository | the decision apart from its I/O, and a unit test |
| Fragile Test | a rearrangement that keeps behavior fails the test | an assertion at the public seam, with real collaborators |
| Poor defect localization | one broken rule fails many tests | the rule proven once, at the unit that owns it |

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
- Each test works in its own git repository, with `user.name` and `user.email` set locally; no test depends on the operator's git configuration. Where the tests of a class share a starting history, the history is built once and copied for each test.
- No test writes outside its temporary directory or the repository's ignored scratch paths.
- Immutable module-level fixtures are allowed; a mutable module-level fixture is a defect.

## Running Beside Other Tests

The battery runs its Python test trees and the harness test scripts through one runner, `harness/verify_harness/suite_runner.py`. The hook suites of the sample step run one after the other, outside it. A test runs after the one before it unless it carries the `parallel_safe` mark its test tree defines:

```python
from tests.marks import parallel_safe

suite_mark = parallel_safe        # every class of the file


@parallel_safe                    # one class of an unmarked file
class ProtectedPaths(unittest.TestCase): ...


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
| Stack slices | `harness/stacks/<stack>/scripts/agent-team/tests/grading/` | same, on the stack's shipped defaults; the project's layout only through the loader | 4 |
| Hooks | `harness/core/.claude/hooks/test_<hook>.py`, `harness/core/.vibe/hooks/test_<hook>.py`, `harness/core/.codex/hooks/test_<hook>.py` | runs the hook as a subprocess on stdin JSON | 4 |
| Producer | `harness/tests/`, one file per script plus the skeleton-layout pin | `_loader.load` by path, since the scripts keep hyphenated names; the pin imports the core package | 6 |
| Tools | `tools/agent-dev/tests/` | direct import | 6b |
| Eval bench | `evals/tests/` | direct import | 6bc |
| End-to-end | `harness/tests/test-*.sh` | installs a channel into a throwaway tree | 6c, 8, 9 |

`tools/harness-stats/` ships no suite of its own, though it owns the canonical `accounting.py`. That module is covered by the vendored copy's suite, `harness/core/scripts/agent-team/tests/test_accounting.py`, and battery step 2d holds the two copies byte-identical.

Install-time verification in a consumer runs the exact installed module list, never discovery; the battery's steps run discovery. Both are described in [`harness-system-design.md`](harness-system-design.md#the-battery).

## Checklist

Before a test lands, in this order:

1. Does the name read as an outcome, and does the body assert the rule it pins?
2. Is every value named by role, declared irrelevant, or derived from an input?
3. Is the world built from real records and real files, with a double only at a process, tool, or clock boundary?
4. Does the test assert logic this unit adds, at the level that owns it, never a collaborator's case table?
5. Is the body linear: no branching, no loops, no try/except around the act? A `subTest` loop over cases of one outcome is a table, not a loop.
6. Which defect does this test catch that no other test catches? Without one, the test is redundant, unless it is the one test of a connection.
