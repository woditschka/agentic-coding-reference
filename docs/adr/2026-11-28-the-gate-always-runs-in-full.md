# The Gate Always Runs in Full

**Status:** Accepted

## Context

A fix round that rewrites a requirement or a design document runs the quality gate again: build, lint and tests against code that did not change. In one project the full gate takes 13 minutes, and 8 of 12 fix rounds in one session changed only documentation.

An engine feature was built on 2026-11-28 to skip the build in that case. The engine compared the working tree with the tree of the slice's last green build. When every changed path was documentation, the implementer ran three documentation checks and recorded a reduced gate. The append refused the record unless the engine agreed.

A review the same day reproduced four ways a code change received the reduced gate:

- The layout file that defines the documentation paths was edited in the same round.
- Source sat under a documentation path, such as a generated `docs/docs.go`.
- The change was in files git ignores, filters, or holds as a nested repository.
- A plan run by hand after a code change stood in as the last green build.

Two of the four cannot be closed by the engine. It cannot see a build input git ignores, and it cannot tell a Markdown file the build reads from one it does not.

An acceptance arm of fifteen runs produced no reduced gate: every fix round changed code or tests beside its documentation.

The harness also runs on Mistral Vibe, a weaker model than the two Claude tiers. A check matters more there, not less.

## Options Considered

1. **Keep the engine feature and close what can be closed.** Rejected: two gaps remain, and a skipped test run is a silent loss.
2. **Keep it as a project opt-in, off by default.** Rejected: the owner would vouch for facts about the build that the build tool already tracks.
3. **Let the agent declare a documentation-only round.** Rejected before the feature was built: a self-declared scope is unverified.
4. **Run the gate in full and let the build tool skip what its inputs leave unchanged.** Chosen.

## Decision

**The harness never skips part of the gate.**

- **A step is skipped only on proof.** The harness skips a pipeline step only when it can prove the step's input did not change. A model's confidence is never the reason, and neither is a path pattern.
- **The build tool holds the proof for a build.** Gradle marks a task up to date from its declared inputs. Go caches a package's test result on the same basis. Each knows its real inputs, the ignored ones and the documentation it reads among them.
- **The gate command lets that work.** The gate skills name the flags that force a full rebuild and keep them out of the gate. A forced full run stays the diagnostic for a failure that looks stale.
- **The doctor warns, and does not fail,** on a gate command that carries such a flag. A project may clean on purpose.
- **A `build-pass` means the full gate passed.** No record carries a reduced scope.

## Consequences

**Positive**

- No path in the harness leads to a weaker gate. The worst case is the time and spend of v0.5.1.
- A documentation-only round costs what the build tool needs to find nothing to do.
- The implementer's dispatch carries one sentence where the withdrawn feature carried a passage and an engine call.

**Negative**

- A gate whose slow part the build tool cannot cache keeps its full cost. Tests against a live cluster, a database or containers run every round.
- A build that declares its inputs wrongly can skip a task it should run. That defect is the project's and exists without the harness; a clean build is its cure.
- The saving is unmeasured. The bench's suite takes about a minute, and no arm has timed a cached gate.
- The doctor's warning reads a command string. A wrapper script that cleans inside is not seen.

## Implementation

- `harness/stacks/*/.claude/skills/code-quality-gate/SKILL.md` — the passage and each stack's flags.
- `harness/core/scripts/doctor.py` — the warning on the gate command.
- `docs/adoption-guide.md`, `docs/harness-project-api.md` — the gate is run in full each time.
