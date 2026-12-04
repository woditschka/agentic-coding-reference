# vibe-dev Leaves Selection to the Terminal

**Status:** Accepted

## Context

Text could not be copied out of a `vibe-dev` session in macOS Terminal. A drag selected nothing the terminal could copy.

Vibe captures the mouse by default. Its `enable_mouse_capture` setting reads: "Capture the mouse for scrolling, clicks and in-app selection. Disable to keep the terminal's native text selection." With capture on, Vibe draws its own selection and copies it itself.

The copy path was read from the strings of the 3.2.0 client binary for macOS, not from source. It names `pbcopy` and the OSC 52 escape sequence. The session container has no `pbcopy`. OSC 52 asks the terminal to set the clipboard, and no copy arrived in macOS Terminal. The Linux client was not read.

## Options Considered

1. **Leave capture on and document a modifier key.** Vibe's own hint names Fn-drag in Terminal and Option-drag in iTerm2. Rejected as the default: copy stays broken until the operator finds the hint.
2. **Bridge the host clipboard into the session.** Rejected: any session could then write the operator's clipboard, and the launcher would hold one more channel out of the container.
3. **Turn capture off only for terminals without OSC 52.** Rejected for now: of the host environment only `USER`, `TERM` and `COLORTERM` cross, so the session cannot tell terminals apart.
4. **Declare capture off in every session.** Chosen.

## Decision

**Every `vibe-dev` session declares `VIBE_ENABLE_MOUSE_CAPTURE=false`, so the terminal selects and copies.**

- **The declaration rides in the settings document,** beside the update-check and experiments switches.
- **It has no opt-out.** The environment layer outranks the user's and the project's config, so `/config` cannot turn capture back on in a session.

## Consequences

**Positive**

- Selection and copy are the terminal's own, as in every other program run there.

**Negative**

- The effect is unconfirmed. The variable name is read from the 3.2.0 config schema, and no session has shown a copy working with it set.
- An operator on a terminal that acts on OSC 52 loses Vibe's in-app selection, which worked there.
- The mouse wheel scrolls the terminal's scrollback and not Vibe's conversation. Clicks inside Vibe go with capture, by the setting's own description.
- A policy switch in `vibe-dev.toml` would restore the choice. None exists.

## Implementation

- `tools/agent-dev/agent_dev_profiles.py`: the variable in `vibe_session_settings`.
- `tools/agent-dev/tests`: the settings document carries it.
- `tools/agent-dev/README.md`: the settings paragraph and the by-hand check.
