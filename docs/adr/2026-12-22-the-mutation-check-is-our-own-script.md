# The Mutation Check Is Our Own Script

**Status:** Accepted

## Context

A test is removed or moved only when planted defects show that nothing is lost ([ADR](2026-12-22-a-test-is-judged-by-the-defects-it-catches.md)). That needs a tool for the Python engines, and two maintained libraries exist. A tool that rewrites source code and runs it is trusted with the maintainer's machine.

Both were examined on 2026-12-22 from their package pages, documentation, source and issue lists. Neither was installed, so how each would behave on these suites is a conclusion from those sources, not a trial.

| | [mutmut](https://github.com/boxed/mutmut) 3.10.0 | [cosmic-ray](https://github.com/sixty-north/cosmic-ray) 8.9.0 |
|---|---|---|
| Licence | BSD-3-Clause | MIT |
| Known vulnerabilities, the package and its direct dependencies | none | none |
| Direct dependencies on Python 3.11 and later | 6, `pytest` and `libcst` among them | 13, `sqlalchemy`, `aiohttp` and `gitpython` among them |
| Maintainers on PyPI | 1 | 2 |
| Release with a verifiable origin | no | yes |
| Test runner | `pytest` | any command, `python -m unittest` included |
| Where a defect is planted | a copy, `mutants/` | the files on disk; the documentation advises a commit first |
| A command a test starts | sees the defect, but its calls are not credited to the test ([#687](https://github.com/boxed/mutmut/issues/687)) | sees the defect, since it reads the changed file |
| Names every test that catches a defect | yes | not documented |
| Compares with the tests of an earlier commit | no | not documented |

The vulnerability figures are PyPI's and Snyk's for the latest versions. Dependencies of dependencies were not examined.

## Options Considered

1. **mutmut.** It plants more kinds of defects than a small script, and its list of the tests that catch each one shows overlap directly. It picks the tests for a defect by the calls it records in the test's own process. A test that reaches the code through a command is not picked for it, and a quarter of the runtime tests start a process. Defects only those tests catch are expected to be reported as missed. Two open reports name wrong verdicts, [#632](https://github.com/boxed/mutmut/issues/632) and [#641](https://github.com/boxed/mutmut/issues/641).
2. **cosmic-ray.** It takes the command these suites run by, and has a release with a verifiable origin. It rewrites the source in place, so a run here would need a clone. A run takes a configuration file, a session database and four commands. The comparison with earlier tests would still be a script of ours, over two sessions.
3. **Our own script.** `harness/mutation-check.py`, 352 lines on the standard library and git.

## Decision

Option 3. No security flaw rules out either library. The amount of code to trust, and the fit with these suites, decide.

- **No outside code to trust.** The script imports the standard library alone, plants defects only in temporary copies, and refuses a module path outside the engine.
- **It answers the question asked.** `--against REF` names, among the defects it tried, those the tests at a commit caught and today's tests miss.
- **Its answer is a hint, never a proof.** A lost defect is looked at before anyone acts on it. The suites, the contract nets and the review still have to agree.
- **It stays small.** Many more kinds of defects, a check of the whole code base, or steady growth reopens this decision.

cosmic-ray is the first candidate then: it covers tests that start a command. A library that replaces the script meets five conditions:

- no known vulnerability;
- a release with a verifiable origin;
- more than one maintainer;
- a pinned version with hashes;
- a run in an isolated environment.

This decision covers the Python engines of this repository. A project that uses the harness chooses its own tool.

## Consequences

**Positive**

- Nothing is installed, pinned or updated for the check.
- Tests that start a process are covered: the process runs the defective copy.

**Negative**

- **Its bugs are ours.** The review of its first version found false losses and a path that overwrote a source file. Both have a test now.
- **It plants four kinds of defects:** a comparison negated, `and` and `or` swapped, a branch never taken, a result dropped. A run without a miss says nothing about other kinds, such as a changed number or text.
- **A run is bounded.** It covers one module and stops at its time limit, two minutes by default. The comparison leaves out a test module that is new since the commit, and says so.
- **It does not name redundant tests.** Overlap is found by removing a test and running the check.

## Implementation

- `harness/mutation-check.py`, `harness/tests/test_mutation_check.py`, and its entry in `harness/confinement-policy.toml`.
- `docs/harness-testing-principles.md` § Mutation Testing: when it runs.

## References

- [2026-12-22-a-test-is-judged-by-the-defects-it-catches](2026-12-22-a-test-is-judged-by-the-defects-it-catches.md) — why defects decide, and why the check stays out of the battery
