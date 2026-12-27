---
name: handoff-append
description: >-
  The writer contract for the handoff log: how every pipeline agent appends
  records to .scratch/handoff.jsonl through scripts/agent-team/handoff.py.
  Load when producing any handoff record — dispatch-start, a substantive
  record, or a consultation. The routing side lives in handoff-routing.
compatibility: claude-code, github-copilot, opencode, mistral-vibe, openai-codex
metadata:
  version: "1.1"
  author: team
---

The scratch-directory reference — the `.scratch/` layout, the record roster with producers and schemas, the templates, and the rules — lives in [`scratch-contract.md`](scratch-contract.md).

## The One Sanctioned Write

All writes to `.scratch/handoff.jsonl` go through `scripts/agent-team/handoff.py` (Python 3 stdlib). Writing the file directly — shell redirection onto it (`>>`, `cat >>`, `echo >>`, `tee`), or a file-editing tool call — is prohibited. It skips validation and corrupts the log: a missing trailing newline glues two records onto one line, and the file stops parsing. Feeding a record to `append` on stdin is distinct from a raw write: a heredoc piped into `append` is the sanctioned input mechanism.

Append the record by piping it to stdin through a **quoted** heredoc — the quotes (`<<'EOF'`) keep the body literal so nothing in the JSON is shell-expanded:

```bash
python3 scripts/agent-team/handoff.py append <type> <<'EOF'
{"type":"<type>","req_id":"<req-id>","author":"<agent>", …}
EOF
```

**The heredoc must sit directly on the `python3` command, exactly as above.** The command line must *begin* with `python3 scripts/agent-team/handoff.py append <type>`. Do not wrap it as `cat <<'EOF' | python3 …`, and do not feed the record with `echo …|`, `printf …|`, or `cat file |`. A producer before the pipe makes the command start with `cat`/`echo`/`printf`, which no tool's auto-allow matches — the append then stalls on a permission prompt. The temptation is strongest for large records, where `cat <<'EOF' |` looks convenient. The direct heredoc above is the one shape a tool's pre-approval covers, at any record size.

**The command runs from the project's top folder.** Its engine path is relative, so in any other folder it names another file, and the pre-approval does not apply there. After a `cd` elsewhere, a separate call returns to the top folder first; `cd … && python3 …` is not pre-approved either.

## Validation and the Receipt

`append` stamps `ts` from the system clock — never compose one; a supplied value is overwritten. Ledger time is wall-clock time by construction, which the board's durations and cost windows depend on. It then validates the stamped record against `schemas/scratch/<type>.schema.json` before writing. An invalid record is rejected with the schema error — **fix the record, never the file**. Accepted records are written in canonical form: fields in schema declaration order (`type`, `req_id`, `ts`, `author` first, payload next, optional fields last), one record per line, newline-terminated.

On success `append` prints the new record's line number — use it for later `responding_to` and `in_response_to` references.

A `design-block` append is refused when an uncommitted `docs/system-design.md` or `docs/adr/*` change has no covering record; the refusal names the paths. Re-append with every path this dispatch wrote in `primary_paths` or `supporting_paths`. A path a consultation dispatch wrote is covered by its `consultation-response` `memory_updates` entry. A path the dispatch did not write is an unrecorded design-doc edit for its owner to record or revert, never a path to claim.

## Append-Only Discipline

Never edit, reorder, or delete a prior record. If a prior record has a mistake, append a new record that supersedes it (`supersedes_record_at` where the schema carries it, a fresh record otherwise). Prior records are the audit trail; the **latest record per `(req_id, type)`** is the active state.

## Dispatch-Start (First Tool Call)

Every dispatched project-defined agent except `pipeline-coordinator` and the terminal `change-grader` appends one `dispatch-start` record as its **first tool call**. Where the dispatch runs a Scoping Pre-Check, its reads follow that append. Skipping it leaves the harness blind to the dispatch's outcome: the record is the start half of the dispatch-event contract, and truncation detection keys on it (`handoff-routing` skill § Dispatch Truncation Detection). The append enforces the reviewer half: a `review-feedback` appended after a `build-pass` with no `dispatch-start` by its author since that build-pass is refused, with the fix named.

A `dispatch-start` refused as "not named by the routing decision" ends the dispatch. Do no work and append nothing more. Report the refusal as the final message. Never run `route` or `route-override`: both are root's.

```bash
python3 scripts/agent-team/handoff.py append dispatch-start <<'EOF'
{"type":"dispatch-start","req_id":"<active req>","author":"<your agent name>","responding_to":[<line>]}
EOF
```

`author` is your agent name. `responding_to` lists the 1-indexed line number(s) of the inbound record(s) the dispatch responds to — your agent definition names the typical anchor; a fresh feature dispatch anchors to its `intake-decision` line, and `[0]` is only for a dispatch with no inbound record at all.

## Build-Pass Coverage Trace

A `build-pass` carries `coverage`: the trace from what the slice owes to the tests that prove it. The slice owes each entry of the active `prd-entry`'s `acceptance_criteria` and each numbered edge case of the requirement's group in `docs/prd.md`. `python3 scripts/agent-team/grading.py coverage-map --feature <req_id>` lists both with their numbers.

| Item field | Value |
|---|---|
| `criterion` | 1-based index into `acceptance_criteria`. An item names a criterion or an edge case, never both. |
| `edge_case` | The edge case's number in the PRD group. |
| `tests` | The test functions that prove it. Each matches `test_name_pattern` in `scripts/layout.toml` and is defined under the layout's test globs. |
| `reason` | In place of tests. On an edge case: why the case is outside this slice. On a criterion: how it is proven where no test can prove it, as in a documentation, schema, or configuration slice. |

```json
{"type":"build-pass","req_id":"REQ-XX-099","author":"feature-implementer","gate_checks_run":["test","build"],"cycles":4,"coverage":[{"criterion":1,"tests":["<test proving criterion 1>"]},{"criterion":2,"tests":["<first test>","<second test>"]},{"edge_case":1,"tests":["<test proving edge case 1>"]},{"edge_case":2,"reason":"the import path ships in the next slice"}]}
```

The test names are placeholders: use the names of the tests that prove the item, new or existing. The trace maps items to tests many-to-many: one item may name several tests, and one test may prove several items that overlap (`tdd-workflow` § TDD Cycle, step 1 defines overlap). A distinct behavior keeps its own test; a second test through the same equivalence class stays a review finding.

The append gate checks the trace and refuses the record, naming each gap:

- a criterion or an edge case with no item, or with neither tests nor a reason;
- a named test the test tree does not define;
- a number the slice does not carry.

The gate runs a presence check on text. A name counts as defined when a file under the test globs carries it as a whole word or as a quoted test title. A subtest named `Parent/case` is found by `Parent`. A commented-out or disabled test passes the check, so the test reviewer reads each named test. Whether a test proves its criterion, and whether a reason holds, is that reviewer's judgment. A criterion carried by a reason is a finding unless no test can prove it.

Every `build-pass` of a fix round carries the full trace; the latest one counts. The gate applies to every `build-pass` append of a slice with a `prd-entry`, whatever ledger path the append names. An append is also refused when the check itself cannot run; the refusal says so and names the cause.

## Writer Commands

| Operation | Command |
|---|---|
| Append a record | `python3 scripts/agent-team/handoff.py append <type>` — record JSON on stdin (canonical form above). A `build-pass` append also runs the review-plan engine and echoes its `review-plan: appended …` line; an engine warning leaves the append green (`route` fails closed to the full battery). It is refused while a `product-requirements-expert` consultation-response naming `docs/prd.md` in `memory_updates` has no `system-design-expert` consultation-response or `design-block` after it; the refusal names the line and the consultation to raise (`tdd-workflow` § TDD Cycle, step 2). It is also refused while its coverage trace leaves a criterion or an edge case open (§ Build-Pass Coverage Trace) |
| Next retry counter | `python3 scripts/agent-team/handoff.py next-retry --req-id <id>` — build-failure records for the `req_id` after the latest `design-block` line, plus one |
| Anchor a response (`responding_to`, `in_response_to`) | `python3 scripts/agent-team/handoff.py latest --type <type> [--req-id <id>]` |
| Whole-file check | `python3 scripts/agent-team/handoff.py validate` |
| Human inspection (raw records) | `python3 scripts/agent-team/handoff.py show [--last N]` |
| Slice board | `python3 scripts/agent-team/handoff.py view [--req-id <id>]` — the `handoff-board` skill |

Reading the whole log for context is fine. Routing decisions belong to the router — `route` and the coordinator (`handoff-routing` skill); writers read to anchor their own records, not to route.

Exit codes: 0 success, 1 validation or parse error, 2 usage error, 3 no matching record. `view` exits 0 on a missing or dirty log and 3 only for `--req-id` with no records. Engine-authored records bypass the append command under their own determinism contracts: `grading.py extract` appends `grader-features`, `grading.py review-plan` appends the engine's `review-plan`, and `route --record` and `route-override` append `route-decision`. Root appends these records on the human's behalf: the `consultation-response` closing a `human-consultation` halt (`author: "human"`, `in_response_to` the request's line), the `intake-decision` recording an intake exit (`author: "human"`, the `intake` skill's protocol), and the `human-decision` answering a recorded halt (`handoff-routing` § Blocking). The intake's `owner_present` flag is a field root sets from the owner's statement rather than quotes. Each transcribes words the human actually supplied, never text root composed: the response carries the human's reply; the intake record carries the request and decisions as stated; the `human-decision` carries the answer to a halt. A `consultation-response` exists only when a human replied; absent a reply the halt stands.

## Permission Setup (One-Time, Per Tool)

`append` is pre-approved per tool at adoption time — one-time consumer setup, not dispatch-time work; the reference's Adoption Guide § Handoff Append Pre-Approval holds the per-tool table. On Claude Code, `append human-decision` keeps the ordinary permission flow. Under the default permission mode it asks before the record lands; auto or bypass mode may approve it without a person. What holds at runtime: `append` is the only sanctioned agent write to the log, a raw write is denied (Claude Code hooks) or caught deterministically — the quality gate runs `python3 scripts/agent-team/handoff.py validate` (see the `code-quality-gate` skill), so a corrupted log fails the gate before review on every tool.
