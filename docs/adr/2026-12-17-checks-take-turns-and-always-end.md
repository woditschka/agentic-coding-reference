# Checks Take Turns and Always End

**Status:** Accepted

## Context

The reviewers of a pass run in parallel, in one checkout. Two builds that write into one folder can damage each other's output. It happened in one recorded run: v0.6.5, `visit-edit`, third run on Claude Code. Two reviewers ran `./gradlew test` at the same time. The folder kept 577 top-level classes for 1,028 generated sources, and a later build took it as up to date. The figures are from the run's local work tree. Among the sweep's 16 runs on Claude Code, the local transcripts show no second case.

A scratch project of 4,000 classes reproduced it on 2026-12-17, with two Gradle 9.8.2 builds at once. In 2 of 5 rounds 227 and 300 classes were missing afterwards. The next build reported success both times.

A rule on who may build does not hold up. It needs an exception for toolchains that keep builds apart, one for checks that do not compile, and one for a project's own reviewer whose work is to run something.

Taking turns brings a risk of its own: a run that never ends would stop everyone behind it. A tool's command limit does not prevent that. Claude Code moves a command that reaches its limit to the background, where it keeps running.

## Options Considered

1. **The `test-reviewer` alone compiles and tests.** The rule above, with its exceptions.
2. **Wait, then run anyway and mark both results.** With tests longer than the wait, each reviewer damages the other's run, and the repeats collide again.
3. **A copy of the source, or an output folder, per reviewer.** The copy lacks the files git ignores. The folder needs a script per build tool.
4. **Take turns, with an end to every wait and every run.**

## Decision

**Option 4: one check runs at a time, and every run and every wait has a limit unless the project sets it to none.**

- **Wait, then hand back.** A run that finds another one active waits, 60 seconds by default. It then ends with its own exit code and says what runs and since when. The agent reads on and calls again.
- **Every run has a longest time,** 15 minutes by default. `build-tool.sh` starts the check in a process group of its own, stops that group at the limit, and reports `stopped`, never a failed test.
- **Stopping has an end too.** The stop asks the processes to end and kills them after 10 seconds by default. `build-tool.sh` does the same when the tool that called it ends it first.
- **One limit covers one call.** `verify` has the longest run time for all its checks together, the harness's own included.
- **The turn ends with the process.** The lock is on the project's directory, which no cleanup removes. The operating system releases it when `build-tool.sh` ends, by a crash as well. The build's own processes do not inherit it, so a build daemon cannot keep it.
- **A process left behind holds nothing up.** A check writes its output to `build-tool.sh`, not to the caller. `build-tool.sh` ends with the check, whether or not a detached process still has the output open. A caller that stops reading holds up an ended check for seconds, and its turn not at all. A check still writing then waits, as it would without `build-tool.sh`, until its limit.
- **A run never waits for itself.** A check that calls `build-tool.sh` inside a run proceeds at once, through another project's check as well.
- **No run waits for input.** Its standard input is closed.
- **In doubt, run.** Where the lock cannot be taken for any reason but another run, the check runs and says so.
- **On Windows outside WSL 2, a check runs directly.** The lock and the stop need system calls Windows does not have. `build-tool.sh` says so in one line, and the check runs without a turn and without a limit.
- **A review always ends.** A reviewer that did not get its turn after three calls, or whose check was stopped at its limit, names the check as not run and gives its verdict on what it read. The `build-pass` record stands.
- **An implementation always ends.** A check the change keeps from ending is an ordinary `build-failure`, three at most. A limit too short for the project's build, or a tenth call in a row without a turn, halts the slice for the human.
- **Exceptions are the project's.** `can_run_beside_others` names the verbs that share nothing. `apply-fixes` and `clean` are never among them.

The script enforces all of these but two: how often a reviewer and an implementer call again is an instruction. Without it the turn still frees, since every run ends. A reviewer that goes silent is `route`'s: one retry, then the human (`handoff-routing` § Reviewer Stall Check).

Every time is a setting in `scripts/layout.toml`, and each is optional. A check can have its own longest time; the others take `default`:

```toml
[checks]
max_wait_for_other_check_seconds = 60
max_shutdown_seconds = 10
can_run_beside_others = []

[checks.max_duration_seconds]
default = 900
# test = 1800
# scan-vulnerabilities = 0
```

`0` means no limit, for the wait and for a check. The stop always has one. A check without a limit can hold the turn for good, and the others then hand back after their wait. The defaults hold none.

The agents read one intention, "Run checks through `build-tool.sh`; it takes care of checks that run at the same time", and what follows an exit 75 or 124.

## Consequences

**Positive**

- Two checks run through `build-tool.sh` do not overlap, the project's exceptions aside.
- The longest time another run can hold the turn is a number the project sets.
- Any reviewer may run a check, a project's own included.

**Negative**

- A gate that takes longer than 15 minutes needs the setting raised.
- A tool's own limit can be the shorter one. On Claude Code and OpenCode it is two minutes unless the agent asks for more, so the gate and review skills tell the agent to ask for the longest limit.
- A review can end without its own test run. Its record says so.
- A direct call to the build tool is not seen, and can still damage the folder. The `clean` verb repairs it.
- A build daemon runs outside the process group. Gradle 9.8.2 ended the work in its daemon when the check was stopped, in a trial on 2026-12-17. A task that ignored the stop ran on for about 10 seconds, until the daemon ended. The turn was free in that time.
- Only macOS is tested. Linux has the same system calls, and the CI workflow runs the suite there. The Windows path is tested with a stand-in for `uname`, not on Windows.
- A container and its host on one folder may not see each other's lock.
- The lock needs a local file system. Where a network mount refuses it, the check runs without a turn and says so.
- When `build-tool.sh` is killed outright, its build may run on without the lock.

## Proof Before It Ships

Each of these is a test that fails when it does not end in a set time:

- a check that never returns, asks for input, calls `build-tool.sh` again, or leaves a process behind
- a killed `build-tool.sh`
- a project folder that cannot be opened, and a note that cannot be written
- three callers at once

## Not Known

- The command limits of Codex CLI and Copilot CLI; the pages read on 2026-12-17 do not state them.
- How long the test runs of reviewers take in a large Spring project. The sample's whole gate takes 25 seconds.

## References

- [Every Stack Runs Its Checks Through One Command](2026-12-17-every-stack-runs-its-checks-through-one-command.md): the command this builds on
- [The Reviewer Roster](2026-06-18-the-reviewer-roster.md): the parallel pass and the reviewers a project adds
- [Claude Code: tools reference](https://code.claude.com/docs/en/tools-reference): a command at its limit moves to the background
