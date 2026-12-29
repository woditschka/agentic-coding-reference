---
name: code-quality-gate
description: >-
  Build, test, and format requirements that must pass before
  code review. Load when checking implementation completeness or
  running the quality gate.
compatibility: claude-code, github-copilot, opencode, mistral-vibe, openai-codex
reads:
  - docs/testing-principles.md
  - docs/architecture-principles.md
metadata:
  version: "1.0"
  author: team
---

## Quality Gate

Before invoking reviewers, all checks must pass. The same gate runs once per dispatch of two or more cycles, at the planned checkpoint (`tdd-workflow` § Partial-Artifact Contract). Green there appends no `build-pass`. A red check there appends the partial `build-failure`, unless its procedure prescribes its own record. At the final gate a red check appends the ordinary `build-failure`. Run `scripts/agent-team/build-tool.sh verify --feature <req_id>` to execute the gate. It runs the five build checks through the project's bindings in `scripts/stack.sh`, then the handoff log, the autofix audit and the design-doc sync, and names each result. The conventions map is the one check beside it.

**The gate runs in full on every build.** Gradle's up-to-date checks skip work whose inputs are unchanged. Neither the gate command nor an invocation of its checks carries `clean`, `--rerun-tasks`, `--rerun` or `--no-build-cache`. Force one only to diagnose a failure that looks stale, and say so in the final message; no record field carries it.

**Run checks through `build-tool.sh`; it takes care of checks that run at the same time.** Exit 75 means another check was still running and this one was not started: go on reading and call again. Exit 124 means the check was stopped at its limit. Neither is a result: there is no `build-pass` without one. A check can take minutes, so the call gets the longest time limit the tool allows.

**A gate without a result ends the dispatch in one of two ways.** A check the change itself keeps from ending, such as a test that waits forever, is a defect of the change: an ordinary `build-failure`. A limit too short for this project's build, or a tenth exit 75 in a row, is nothing the implementer can repair. It appends a `build-failure` with `abort_reason: "prerequisite-missing"`, which halts the slice for the human. Its `error_output` carries what `build-tool.sh` printed and names the `[checks]` table in `scripts/layout.toml`, where the limits are set.

### Required Checks

| Check | Verb | Command | What It Verifies |
|---|---|---|---|
| Dependencies | `check-dependencies` | `scripts/agent-team/build-tool.sh check-dependencies` | Every runtime dependency resolves |
| Format | `check-format` | `scripts/agent-team/build-tool.sh check-format` | Code follows the build's formatter |
| Lint | `lint` | `scripts/agent-team/build-tool.sh lint` | The build's static checks pass |
| Test | `test` | `scripts/agent-team/build-tool.sh test` | All tests pass; `test <name>` runs the one test of that name |
| Build | `build` | `scripts/agent-team/build-tool.sh build` | The artifact compiles or assembles |
| Handoff log | `handoff-log` | `python3 scripts/agent-team/handoff.py validate` | Every record in `.scratch/handoff.jsonl` parses and passes its schema — a raw write that corrupted the log fails here, on every tool. A failure appends a `build-failure` with `failed_check: "handoff-log"`. Absent log (no pipeline work yet): the check passes vacuously. |
| Autofix audit | `autofix-audit` | `python3 scripts/agent-team/handoff.py audit-autofix` (procedure below) | Every `design-doc-autofix` and `prd-autofix` record stays within bounds; every uncommitted change to a design-doc path is covered by a `design-doc-autofix` or `design-block` record since last commit. |
| Design-doc sync | `contracts-sync` | `python3 scripts/agent-team/grading.py contracts-sync --feature <req_id>` | The slice's requirement id appears in `docs/prd.md` and `docs/system-design.md` — the Contracts table names its implementer. Vacuous without the design brief. |
| Conventions map | `conventions-map` | `python3 scripts/agent-team/grading.py conventions-map` | Lists the change's added comment blocks, raw constructions, and literal-bearing lines per changed file. The listing carries no verdict on its rows: the self-review's Test-Conventions Walk (`tdd-workflow` § Test-Conventions Walk) works from them. The final gate runs it first, as its own command with nothing chained or piped, and its whole output is read; the checkpoint gate omits it. Exit 0 says the listing ran, never that its rows pass: each row that breaks a brief rule is fixed, or named in `.scratch/escalations.md` (`tdd-workflow` § Self-Review Pass). Exit 0 is green; record `conventions-map` in `gate_checks_run`, a verb of `scripts/layout.toml` `[gate].verbs`. A non-zero exit is an environment fault, an unresolved base or head, a malformed `[conventions]` table, or a git failure: append the `build-failure` with `failed_check: "conventions-map"` and `abort_reason: "prerequisite-missing"`. |

The Verb column is the name a check carries in `gate_checks_run`: the `[gate].verbs` vocabulary of `scripts/layout.toml`.

### Verbs Outside the Gate

| Verb | What It Does |
|---|---|
| `apply-fixes` | Writes formatting and the linter's safe fixes. The only verb that changes source files; a reviewer never runs it |
| `scan-vulnerabilities` | Looks the dependencies up in the project's advisory source |
| `clean` | Removes the build output |

### Autofix Audit Procedure

`verify --feature` runs this command. It must pass before `build-pass` is appended:

```bash
python3 scripts/agent-team/handoff.py audit-autofix
```

The command executes the audit mechanically; the protocol's prose home is `handoff-routing` § Root-Applied Autofix on Doc Paths. The audit is log-global — a record under any slice is audited. Step 1 re-validates every autofix record not superseded by its own slice's latest owning-expert record — a `design-doc-autofix` by a later `design-block`, a `prd-autofix` by a later `prd-entry`. The checks: eligible path per record type, a declared member for a file beside the project, eligible category, the 5-line/200-char caps counted from the record's content, no heading/anchor/REQ-ID/code-fence/link-target change, `new_content` byte-identical to `source_finding.fix`, and no changed Non-Goals row beside an open `prd-autofix` without a scope override. Step 2 confirms every uncommitted design-doc change is covered by a `design-doc-autofix` or `design-block` record newer than the last commit. The scan is design-doc-scoped by decision — `docs/prd.md` has its own `prd-autofix` trail and stays outside it. A `prd-entry` carrying `scope_overrides` covers the non-goal ADR its change records. The product expert's `prd-entry` also covers a non-goal ADR the last commit does not hold, the record of a newly added row. `docs/adr/README.md` is covered whenever every other dirty ADR path is. The design-block append runs this coverage check itself, so an uncovered path here means a design-doc edit no record claims.

Exit 0 declares the autofix-audit check green; record the outcome alongside the other quality-gate results. On a non-zero exit do NOT declare gate-pass. Append a `build-failure` record with `failed_check: "autofix-audit"`, its `error_output` carrying the command's stderr. Set `abort_reason` by the failing record type: `"design-mismatch"` for a `design-doc-autofix` failure or an uncovered design-doc edit; `"prd-mismatch"` for a `prd-autofix` failure. When both classes fail, abort `"design-mismatch"` first — the re-run surfaces the PRD failures. Build-Failure Recovery's abort short-circuit routes the record to the owning expert, who reverts or correctly re-applies the change under its own doc ownership. It then appends its superseding record — a `design-block` with `supersedes_record_at`, or a `prd-entry` — the substantive record that closes its dispatch and restarts the gate. Records at or before that superseding record are superseded on the re-run; the supersession is what terminates the audit loop. Never author a `review-feedback` record — its schema admits reviewer authors only.

### Design-Doc Sync Procedure

`verify --feature` runs `python3 scripts/agent-team/grading.py contracts-sync --feature <req_id>`. Exit 0 declares the design-doc sync green; record `contracts-sync` in `gate_checks_run`. On a non-zero exit do NOT declare gate-pass and do not edit `docs/system-design.md` — the design doc has its own writers. Append a `build-failure` with `failed_check: "contracts-sync"` and `abort_reason: "design-mismatch"`, its `error_output` carrying the command's stderr. Build-Failure Recovery's abort short-circuit routes it to the `system-design-expert`, whose superseding `design-block` places the requirement in the design doc and restarts the gate.

### Optional Checks

| Check | Command | When Required |
|---|---|---|
| Fuzz tests (Jazzer) | `scripts/agent-team/build-tool.sh test` (runs `@FuzzTest` targets) | When the build declares the Jazzer dependency for untrusted-input decoders |

The JVM ships no race detector. Concurrency confidence comes from the deterministic-interleaving tests `docs/testing-principles.md` § Concurrency Testing requires; they run inside the `test` verb.

## IDE Static Analysis (optional)

When an IDE semantic oracle is available, run its static-analysis pre-check on the diff before declaring the gate passed: inspection **errors** fail the gate (treat like a compile error); **warnings** seed self-review findings. Accelerator only — `scripts/agent-team/build-tool.sh verify --feature <req_id>` stays authoritative, and a client without an oracle relies on the checks above. Procedure, error/warning classification, and the stale-index caveat live in the `intellij-idea` skill. Report this pre-check honestly: claim it only if the IntelliJ MCP tool `get_file_problems` actually ran this run (see `intellij-idea` § Report only checks you actually ran). An un-run pre-check is reported as "not run / IDE not consulted", never as clean.

## Configuration Sync

After implementing a feature that adds or changes configuration properties, verify:

- [ ] New properties appear in `application.yml`
- [ ] `@ConfigurationProperties` record updated if needed
- [ ] Default values consistent across all locations

## Completion Criteria

A feature is complete when:

- [ ] All TDD cycles finished
- [ ] Self-review pass complete (see `tdd-workflow` § Self-Review Pass — the clause walk and the walked listing)
- [ ] The full gate passes (`scripts/agent-team/build-tool.sh verify --feature <req_id>`) — every check green
- [ ] IDE static-analysis pre-check clean on touched files — check this box only if the IntelliJ MCP tool `get_file_problems` actually ran this run; otherwise mark it "n/a (IDE not consulted)" (see "IDE Static Analysis" above)
- [ ] Handoff log validates (`python3 scripts/agent-team/handoff.py validate`; skip when `.scratch/handoff.jsonl` does not exist)
- [ ] `build-pass` carries `gate_checks_run` naming the check verbs that ran (schema-required, min one item) — the evidence the reviewer fan-out gates on
- [ ] `build-pass` carries `coverage`, the trace of `handoff-append` § Build-Pass Coverage Trace. Each acceptance criterion and each numbered edge case names its tests, or the reason in their place. The append is refused while one is open
- [ ] Review plan emitted after `build-pass` — automatic: the append runs the engine; verify its `review-plan: appended …` line, and on an engine warning run `python3 scripts/agent-team/grading.py review-plan --feature <req_id>` by hand. See `review-workflow` § Risk-Proportional Roster
- [ ] Autofix audit passes (see "Autofix Audit Procedure" above)
- [ ] Design-doc sync passes (`contracts-sync`; presence is the floor — the right Contracts rows stay reviewer judgment)
- [ ] Conventions map listed (`conventions-map`) and walked; each rule-breaking row fixed, or named with its reason in `.scratch/escalations.md`; a fix re-runs the gate before `build-pass` (`tdd-workflow` § Self-Review Pass)
- [ ] Configuration synced (if config changed)
- [ ] Every reviewer in the active pass's roster holds a latest `approved` (`route-spec` § Gate 5); the plan names that roster, and the full floor plus declared extras is the fail-closed default
- [ ] No escalation waits on a human decision, or the human approved. A conventions row left standing with its reason is a note for the human and holds nothing

## Stop at done

Once every box above is checked, stop. Polish past the bar — extra refactors, additional tests for the same behavior, prose tightening on a passing PR — spends tokens without raising quality and is explicitly out of scope. The nine-clause bar is defined across the `tdd-workflow` skill's `tdd-principles.md`, `docs/testing-principles.md`, `docs/architecture-principles.md`, and `docs/security-principles.md`. The canonical slug list is the `review-workflow` skill's `reference.md` § Quality-Bar Clause Mapping; if the diff meets the nine clauses, the work is done.
