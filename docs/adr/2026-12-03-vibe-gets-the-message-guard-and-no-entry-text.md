# Vibe Gets the Message Guard and No Entry Text

**Status:** Accepted (a hook adds the spawn-form notice to a Vibe session by [2026-12-04](2026-12-04-a-vibe-root-starts-agents-from-their-definitions.md))

## Context

Runs on Mistral Vibe 3.2.0 from 2026-12-02 to 2026-12-04 showed two behaviours of a Vibe root that the harness does not want.

**A root skipped the pipeline.** Vibe closes the rules file in the root's prompt with the sentence "this context may or may not be relevant to your tasks". Headless runs gave a root one feature request in a scratch copy of the generic sample, cut at six turns. "Entered" means the root ran the router and loaded the `intake` skill within those turns.

| Variant | Runs | Entered the pipeline |
|---|---|---|
| The rules file as it stands | 1 | 0 |
| Entry stated in the rules file, in two wordings | 4 | 0 |
| An entry text in the rules file, and a `session_start` notice pointing to it | 8 | 8 |

**A root handed new work to a finished subagent.** Vibe keeps a subagent's name for the session and refuses a second start under it. In a by-hand run of the eval task `owners-page-param`, the root then sent every later dispatch to a first-round subagent by `agents.send_message`. On Claude Code a hook denies such a message: only the bare word `continue` passes, the resume of an interrupted subagent.

Five runs of the same eval task tested entry texts on a ledger that held an intake decision. The first two were set up by hand, the last three ran through `evals/run_vibe.py`:

- **One run on a rules-file section naming `python3 scripts/handoff.py route`, with the notice.** The root ran that form, which records nothing, and dispatched on its answer. The slice had no recorded start, and every review plan failed closed to the full roster.
- **One run on a section pointing to the `handoff-routing` skill, with the notice.** The root matched the bug report to the known-cause shortcut of the skill's Agent Selection table and started the implementer. It ran the router only afterwards.
- **Three runs with no section and no notice, and the bench's entry instruction in front of the request.** The root ran the router first and recorded its decision in each. The second and third recorded the slice start, and their review plans narrowed to three reviewers. In the third, the second review round covered the fix alone. All three passed the held-out test.

One fact about the bench bounds the reading. Every recorded Claude Code run carries that entry instruction, appended to the system prompt. No recorded run on any tool shows how a root enters on the rules file alone.

## Options Considered

1. **An entry section in the rules file.** Rejected after runs on two wordings. Every tool reads the section, and it was written to steer one. It moved no Vibe run on its own, and each wording misled the Vibe root in a different way.
2. **A Vibe `session_start` notice that states the entry rule.** Rejected after the runs above. It is an instruction no other tool receives, and the bench's instruction did the same work in the runs that had it.
3. **A numbering rule for subagent names.** Rejected: Vibe caps a session at 32 subagents and evicts idle ones, so a naming rule moves the problem and does not remove it.
4. **The message guard on Vibe, and no entry text.** Chosen.

## Decision

**A message to an existing Vibe subagent carries only the bare `continue`.**

- **The project-owned `.vibe/hooks.toml` skeleton registers `sendmessage-continue-only.py` as a `pre_tool` hook on `agents.send_message`, matched as `agents_send_message`.** It is the script Claude Code runs for the same rule, unchanged.
- **The entry is `strict`.** The script exits 2 with its reason. Vibe's hooks fail open by default; `strict` turns a failing hook into a denial, and Vibe returns the reason to the root as the tool error.
- **The command runs the script unchecked.** A missing script, or a working directory that is not the project root, fails the hook and so denies every message. The stop guard's entry passes in that case; a guard that denies cannot.
- **Agents exchange content through the ledger alone,** on Vibe as on Claude Code.
- **The doctor advises a Vibe project whose hook file lacks the entry.** The `vibe-config` check warns on a hook file with no `strict` `pre_tool` entry on that match running the script, and never fails on it.

**The harness ships no entry text for Vibe.** The rules file is the text v0.6.0 was measured with, and no hook adds context to a Vibe session.

**A Vibe run is measured with the bench's entry instruction.** `evals/run_vibe.py` repeats one bench cell for a Vibe root and puts the bench's routing sentences in front of the task prompt. Vibe has no option that appends to its system prompt.

This amends [ADR 2026-11-28](2026-11-28-mistral-vibe-as-a-fourth-tool.md). The harness uses two of Vibe's hook types where that record names one. Its list of known gaps is superseded by the one in `docs/cross-tool-strategy.md`.

## Consequences

**Positive**

- The rules file and every agent definition are the text v0.6.0 shipped, so no recorded measurement is put in question.
- In one run the guard denied the root's message, and the root started every later subagent under a new name.
- A Vibe run and a Claude Code run are measured on the same entry instruction.

**Negative**

- An interactive Vibe session has no entry help. A root on the shipped rules file skipped the pipeline in its one run, as did four on the rejected entry wordings.
- The same may hold for an interactive session on any tool: none has been measured without the bench's instruction.
- The entry instruction reaches Vibe in the first user message and Claude Code in the system prompt.
- The evidence for entry on Vibe is three runs of one task. Their run folders are local, as dev runs are, and no committed record holds them.
- The one observed denial came from an earlier registration, which checked that the script exists. The shipped command, which runs it unchecked, has not run on Vibe.
- The script reads the message from the payload shape Claude Code sends. Only the denial is observed on Vibe: a bare `continue` passing there is not.
- Nothing protects `.claude/hooks` on Vibe. A root that moves the script is denied every message; one that edits it or the hooks file removes the guard.
- The guard's allow side rests on one probe: a bare `continue` passed the hook. Its denial text names Claude Code's tools.
- `.vibe/hooks.toml` is project-owned and never overwritten. A project that installed the Vibe target before this change adds the guard's entry by hand, and the doctor says so.
- Whether a bare `continue` resumes a finished Vibe subagent is untested.

## Implementation

- `harness/init/core/.vibe/hooks.toml` — the `pre_tool` entry.
- `harness/core/scripts/doctor.py`, `tests/test_doctor.py` — the advisory on a hook file without the entry.
- `evals/run_vibe.py`, `evals/tests/test_run_vibe.py` — the Vibe run and its readings.
- `docs/cross-tool-strategy.md` — the hooks the harness uses on Vibe, and the gaps as observed.
- `docs/harness-system-design.md`, `docs/adoption-guide.md` — the guard's second caller.
