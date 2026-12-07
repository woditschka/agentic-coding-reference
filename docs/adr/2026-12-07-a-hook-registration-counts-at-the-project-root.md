# A Hook Registration Counts at the Project Root

**Status:** Accepted

## Context

The doctor checks that every hook script under `.claude/hooks/` is registered in the project's settings, and the settings refresh adds a harness hook that is not. Both searched the settings text for the path `.claude/hooks/<name>` anywhere in a command.

A registration of `~/.claude/hooks/handoff-log-guard.py` contains that path. It names a script in the user's home, which another machine does not hold. The doctor passed it as the project's registration, and the refresh added nothing. A project in that state ran no ledger guard for anyone but its author.

## Options Considered

1. **Keep the substring match.** No project changes. The false pass stays.
2. **Resolve each command as a shell would.** Exact, and it needs a shell parser in a stdlib-only script that reads untrusted settings text.
3. **Accept a closed list of spellings that name the project root.**

## Decision

Option 3. A registration counts as the project's own when `.claude/hooks/<name>` stands alone, behind `./`, or behind `$CLAUDE_PROJECT_DIR/` or `${CLAUDE_PROJECT_DIR}/`, with or without a closing quote. Every other spelling is not recognised. The doctor and the settings refresh carry the same pattern, and a test holds the two copies equal.

## Consequences

**Positive**

- A hook registered only outside the project fails the doctor, and the refresh registers the project's copy.
- The rule is a fixed pattern over text. No command from the settings file is parsed or run.

**Negative**

- A hand-written registration that reaches the project another way is not recognised: an absolute path, `$PWD/`, `$(git rev-parse --show-toplevel)/`, `${CLAUDE_PROJECT_DIR:-.}/`. The doctor reports the script as unregistered.
- For a harness hook in such a form the refresh adds the standard registration beside it, and the hook then runs twice until the old entry is removed. The changelog says so.
- The pattern is kept in two files, since the shipped doctor imports nothing from the producer tooling.
- A mention of the path elsewhere in the settings text, such as a permission rule, still counts as a registration.

## Implementation

1. `_AT_PROJECT_ROOT` in the doctor and `AT_PROJECT_ROOT` in `harness/refresh-settings.py` anchor the hook path.
2. `harness/tests/test_refresh_settings.py` compares the two.
