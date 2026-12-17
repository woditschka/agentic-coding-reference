# Every Stack Runs Its Checks Through One Command

**Status:** Accepted

## Context

The generic stack runs its checks through one script, `gate.sh`, and binds them in the project-owned `scripts/stack.sh`. Go and Java name `make` and `./gradlew` in their briefs, skills and settings. Three things follow.

- **Three vocabularies.** Go has seven build checks, Java three, generic five. The recorded eval ledgers hold `autofix-audit`, `audit-autofix` and `autofix-autofix` for one check, since the agent writes the names.
- **Maven gets Gradle's commands.** A `pom.xml` selects the Java stack, whose briefs then say `./gradlew`.
- **A project's own reviewer** has no command it can name on every stack.

The generic names do not say enough either. `format` checks, where most tools rewrite. `deps` does not say what happens to the dependencies.

## Options Considered

1. **Keep the commands per stack.** Every rule about running a check is then written three times, and Maven needs a fourth.
2. **Bind Go and Java inside the harness.** A project that changes a check would have to edit a harness-owned file.
3. **One command, bound by the project on every stack.**

## Decision

**Option 3: agents run checks through `scripts/agent-team/gate.sh <verb>` on every stack, and `scripts/stack.sh` says what each verb runs.**

Something is a verb when an agent needs to run it alone.

| Verb | Intention | In `verify` |
|---|---|---|
| `check-dependencies` | Dependencies are tidy and allowed | yes |
| `check-format` | Formatting is right | yes |
| `lint` | Static analysis, type checks included | yes |
| `test [name]` | All tests, or the one named | yes |
| `build` | The artifact is produced | yes |
| `apply-fixes` | Formatting and the linter's safe fixes are written | no |
| `scan-vulnerabilities` | Known vulnerabilities are looked up | no |
| `clean` | Build output is removed | no |

- **Only `apply-fixes` changes source.** Every other verb reports, or writes build output. A reviewer runs any verb but that one.
- **`verify --feature <id>` is the whole gate:** the five build checks, then the handoff log, the autofix audit and the design-doc sync. The conventions map stays its own command, since it lists and does not judge.
- **`stack.sh` translates a test's name** into the build tool's form, so no brief carries that syntax.
- **A build that formats its source is told not to.** Some builds run the formatter before they compile. `stack.sh` leaves that step out of every verb but `apply-fixes`.
- **Gradle runs without its file watching.** In a temporary folder on macOS it kept an old state: 20 of 20 checks failed on a file already repaired. With `--no-watch-fs` none of 40 did, in no more time.
- **A verb that does not apply says so** in `stack.sh`. A project adds its own check inside a verb.
- **`init` writes a filled `stack.sh`** for Go and for Gradle. Maven follows as its own step, after a trial.
- **An upgrade loses no step.** It writes a missing `stack.sh`, shows a gate command the project changed, and asks how to bind it. The names `deps` and `format` stay valid in `stack.sh`, in `[gate].verbs`, in a call and in a record, so no project has to rename anything.

The `[gate]` table of `layout.toml` stays. Build files do not change, and people keep `make`, `./gradlew` and `./mvnw`.

## Consequences

**Positive**

- A brief, a skill and a project's own reviewer name the same command on every stack.
- A project changes a check in one file it owns.

**Negative**

- Each Go and Java project gains a file to own, and edits `layout.toml` and `AGENTS.md` once.
- The Go and Java briefs and skills that name a build command change.
- An agent may still type the build tool's own command.

## Open Before Go and Java Use It

- That `verify` runs every step the Go and Java gates run today.
- The verbs held against a Python and a TypeScript project.

## References

- [Layout Declares the Project](2026-06-14-layout-declares-the-project.md): the verb contract this extends, and the Go and Java gates it amends
- [Checks Take Turns and Always End](2026-12-17-checks-take-turns-and-always-end.md): what the one command makes possible
