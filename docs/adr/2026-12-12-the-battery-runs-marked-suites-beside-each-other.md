# The Battery Runs Marked Suites Beside Each Other

**Status:** Accepted

> Amendment 2026-12-17: the times are written to `.scratch/battery-times/`, in the one ignored folder for what the maintainer scripts write.

## Context

A full battery run took 18 minutes on the maintainer's eight-core machine, and nothing showed where the time went. The maintainer loop runs it after every `/harness` edit, and the push command runs it again.

Step times, once recorded, named four steps for nine tenths of a run: the tools suites, the sample suites, the harness suites and the eval suites. Each ran its tests in one process, one after the other.

Tests in this repository were written to run alone. A test may share a port, a fixed path, the checkout's git state or the process environment with another. Running all of them at once would trade a slow battery for one that fails by chance.

## Options Considered

1. **A third-party runner with a parallel mode.** Rejected: the shipped runtime and its suites are stdlib-only, and the battery would then run the suites differently from a project.
2. **Every test beside every other, with the failing ones fixed as they appear.** Rejected: a test that fails one run in fifty is found by a red battery, at the cost of that run.
3. **Whole steps beside each other.** Rejected on measurement: starting the tools jobs beside other steps gave 869 s against 875 s.
4. **A mark a test file or class carries, read by one runner. Unmarked tests run in order.** Chosen.

## Decision

**A test runs beside others only when it carries the `parallel_safe` mark. The mark is a claim, made after repeated runs, and the default is in order.**

- **The mark.** `suite_mark = parallel_safe` marks every class of a file, `@parallel_safe` one class, `@parallel_safe(False)` takes one class back out. Two test trees, `harness/tests` and `tools/agent-dev/tests`, each hold their own `marks.py`, and a test holds the copies equal.
- **The runner.** `harness/verify_harness/suite_runner.py` plans jobs from a discovery tree or from a list of suite scripts. Marked jobs run on up to one worker per logical core. Unmarked classes run in one process, sorted by name.
- **The count.** A tree's run is held to the number of tests its listing names. A tree that cannot be listed runs through plain discovery, and the step says so.
- **In order on request.** `VERIFY_HARNESS_WORKERS=1` runs every job in order, for a failure that appears only in company.
- **Steps stay one after the other.** Inside a step, work that is independent by construction runs side by side: the sample step's scratch installs, and the eval view check's run folders.
- **The times are kept.** Every run writes its step and job times to `.battery-times/`, a folder git ignores. A step of a second or more prints its time as it ends.
- **A failure in company is fixed at its cause.** The mark is never removed to hide one.

## Consequences

**Positive**

- A full run on an idle machine takes 617 s side by side against 945 s in order, two runs each, alternated, with a five-minute pause before each. The spread within a mode was under 5 s.
- The sample step falls from 253 s to 105 s with its installs side by side, and the eval step from 83 s to 41 s. A full run with both takes 460 s.
- The times name the next step worth work. No further change needs a guess.
- A marked test documents its own isolation: it writes only under its own temporary folder.

**Negative**

- Eight logical cores do 3.7 times the work of one on this machine: 2 busy processes did 1.5 times, 4 did 2.6 times. Job time summed across a step overstates what a faster machine would save.
- The mark is a claim no check proves. A marked test that shares state fails by chance, and the battery finds it late.
- Company exposed one defect outside the tests. bash 3.2 fails a print when a child has just ended and the print waits on its pipe. The launcher's `access` listing failed that way in two of nine runs, and now prints through a file.
- Two `marks.py` files are held equal by a test, where one module would need a shared import path across the trees.
- `.battery-times/` grows by one small file per run and nothing removes them.
- `VERIFY_HARNESS_WORKERS=1` puts the suites and the scratch installs in order. The eval view check loads its run folders on threads under either setting.

**Measured and set aside**

- Sustained load does not slow the steps that follow it. The steps that run in order took the same time after a side-by-side step as after an in-order one, within 2 s. Earlier runs between 788 s and 924 s were taken while the machine did other work.

## Implementation

- `harness/verify_harness/suite_runner.py`, `harness/verify_harness/checks/suites.py`: the runner and the four suite steps.
- `harness/verify_harness/battery.py`, `harness/verify-harness.py`: the step times, the run record, the printed summary.
- `harness/tests/marks.py`, `tools/agent-dev/tests/marks.py`: the mark.
- `evals/summarize.py`: the run folders load on threads.
- `harness/tests/test_suite_runner.py`, `harness/tests/test_verify_harness.py`, `harness/tests/test_code_checks.py`: the suites.

## References

- [Tiered maintainer workflow](2026-07-02-tiered-maintainer-workflow.md): names when the battery runs, which sets what a minute of it costs.
- [A push runs the battery before it connects](2026-12-05-a-push-runs-the-battery-before-it-connects.md): the second run of every push.
- [`docs/harness-system-design.md` § Suites Beside Each Other](../harness-system-design.md#suites-beside-each-other): the mark's rule for a test author.
