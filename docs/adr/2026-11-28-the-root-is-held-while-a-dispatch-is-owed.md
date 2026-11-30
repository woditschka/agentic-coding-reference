# The Root Is Held While a Dispatch Is Owed

**Status:** Accepted

## Context

The router names the next dispatch when the main session asks. Nothing made the session ask before it ended. A [stop guard](2026-06-04-dispatch-lifecycle.md) covered one moment: the first dispatch after intake.

On 2026-11-28 a v0.5.1 eval run ended later in the pipeline. The implementer ran nine minutes and returned no record. The router's recovery for that case exists, and the main session ended without asking for it. The run was left built and unreviewed, with no message. It was one run in 21.

Two limits bound any answer. The main session is a conversation, and [a halt holds agents, not the human](2026-11-26-a-halt-stands-until-a-human-answers.md). A hook that keeps a session alive must not be able to loop.

## Options Considered

1. **Leave it to the session.** Rejected: the recorded run is the result.
2. **Put the rule in the router.** Rejected: the router answers when asked. The defect is that nobody asked.
3. **Widen the stop guard to the whole pipeline, as a convenience that fails open.** Chosen.
4. **Make the guard a guarantee.** Rejected: a hook exists on some tools only, and a guarantee belongs in the engine.

## Decision

**When the main session ends a turn, the guard asks the router, and nudges once if a dispatch is owed.**

- **The router is untouched.** The guard runs the read-only `route` and reads the answer. It writes no record.
- **It acts on one answer only:** a dispatch of named agents. A halt, a finished slice, a question to the human, no ledger and every error let the session end.
- **It stands down when the human has spoken.** A message typed after the ledger's latest record means the session is in conversation. "Wait" needs no keyword.
- **It cannot loop.** It nudges once per ledger position and at most five times a session. It does not read Claude Code's `stop_hook_active` flag: one turn chain spans a whole headless run, so the flag would cap that run at one nudge. Past that, the router's own ceilings halt a dispatch that returns nothing, and the guard lets the session end on a halt. The state file holds one entry per session id and keeps the newest 20, so two sessions on one project do not reset each other.
- **It fails open.** An unreadable ledger or transcript ends the session as before. An unreadable or damaged state file reads as empty, and a nudge is given only after the state is written.
- **The nudge names what the router said** and leaves the session free to stop with a reason.
- **It waits on a dispatch in flight.** While the ledger's latest record is a `dispatch-start` younger than ten minutes (`STALL_WINDOW`), the session ends without a nudge. An older one nudges.

**One script serves two tools.** Claude Code runs it as a `Stop` hook. Mistral Vibe runs it as a `post_agent` hook from a project-owned `.vibe/hooks.toml`, built from Vibe's source and not run. Vibe's payload carries no message times, so the stand-down rule is Claude Code's alone. The Vibe registration exits 0 when the script is not found from the working directory, so a turn that ends in a subdirectory is not refused. Copilot CLI and OpenCode have no adapter.

## Consequences

**Positive**

- A run that would end half-done continues to review and grading.
- The intake guard's weakness is gone: a message typed after the ledger's latest record stands the guard down.
- This decision changes no router code.

**Negative**

- The guard is a convenience. A session can still end with a dispatch owed: after the nudge, past the cap, or on a tool with no adapter.
- A message from the human that is unrelated to the pipeline stands the guard down until the next record.
- On Vibe the guard cannot tell a conversation from an unattended run, so it also nudges while a human is present.
- The guard reads the router's silent-dispatch halt one step before that halt is recorded. The next recorded decision records it.
- Whether an agent-teams message reads as human-typed is untested. If it does, the guard stands down more often than intended.
- The guard writes a state file and runs `route` at every turn end, about 0.2 s on a 5,000-record ledger.
- A message the human types that itself causes the latest record is earlier than that record, so that stop is nudged once.
- A message typed while a turn runs counts as typed. That transcript shape and the `origin` kinds are read from test fixtures, not from a recorded transcript. An unknown kind counts as typed.
- The file keeps the name `intake-stop-guard.py`, which describes its first job only. A rename touches every consumer's settings.

## Implementation

- `harness/core/.claude/hooks/intake-stop-guard.py` — the guard and both adapters.
- `harness/init/core/.vibe/hooks.toml` — the Vibe registration, project-owned.
- `docs/cross-tool-strategy.md` — the per-tool row.
