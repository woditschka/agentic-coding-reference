# A Push Runs the Battery Before It Connects

**Status:** Accepted

> Amendment 2026-12-17: the record is `.scratch/battery-pass`, in the one ignored folder for what the maintainer scripts write. A link in place of the folder is refused like a link in place of the record.

## Context

The pre-push hook ran the full battery under `--strict` ([ADR 2026-07-02](2026-07-02-tiered-maintainer-workflow.md)). Git opens the connection to the remote before it runs a pre-push hook. The remote closed the idle connection while the battery ran, and the push failed with `Connection to github.com closed by remote host`. The owner reported it on most pushes.

The root pushes often: the trunk is `main`, and a tag marks the state that is a release. A push that fails after a full battery run costs that run each time.

The confinement gate scanned shell under `harness/` and `tools/` and allowed no git network subcommand in it.

## Options Considered

1. **An SSH keepalive for the remote's host.** Rejected: it lives in the owner's `~/.ssh/config`, outside the repository, and a hard limit on the remote's side would ignore it.
2. **A script that runs the battery, then pushes with `--no-verify`.** Rejected: the hook stops being a gate, and a bare `git push` still times out.
3. **Keep the battery in the hook and record its pass, so a second push returns at once.** Rejected: the first bare push of every tree still times out.
4. **Record the pass under `.git/`.** Rejected by the owner: `.git/` belongs to git, and no tooling writes there.
5. **The script outside the confinement scan.** Rejected: a network command at the repo root would then need no recorded reason.
6. **A push command that runs the battery first, and a hook that only reads its record.** Chosen.

## Decision

**`scripts/push.sh` is how the root pushes. It evaluates, asks once, then executes. The hook runs no battery.**

- **Evaluate.** One `git ls-remote` reads the remote the branch pushes to. The list is the branch's commits the remote lacks and every release tag (`v*`) on the branch the remote lacks. A remote branch this clone does not build on stops the run.
- **Ask.** The list is printed and one answer starts the rest. Without a terminal the script pushes only under `--yes`.
- **Execute.** The battery runs under `--strict` with no connection open. Branch and tags then leave in one atomic push, the branch at the commit that was listed.
- **The record.** A green run on a clean tree writes the committed tree's hash to `.battery-pass` at the repo root, a file git ignores. A tree already recorded is not run again. Nothing writes under `.git/`.
- **The hook.** `.githooks/pre-push` passes a clean tree whose hash is recorded and refuses any other, naming the script. A branch is pushed at the checked-out commit or refused. A release tag may sit on an earlier commit of the same history. A deletion passes.
- **What the record is.** It is a note the checkout leaves for itself. Any process that can write the checkout can write it. The script and the hook refuse a tracked or linked record. The server-side workflow stays the attestation that a push passed.
- **The confinement gate reads the script.** The bash scan covers `scripts/` and `.githooks/` beside `harness/` and `tools/`. A script runs a git network subcommand only under a `sanctioned_shell_egress` entry naming the script and its subcommands, checked for stale and dead entries. `scripts/push.sh` holds the one entry, for `ls-remote` and `push`. The gate refuses a command-running git option on a sanctioned command.
- **The battery covers the script.** Shellcheck, ruff, and bandit read `scripts/`. `--quick` refuses while `scripts/` or `.githooks/` carries a pending change, since a harness unit suite exercises both.

## Consequences

**Positive**

- A push opens its long-lived connection only after the battery is green.
- One command pushes the branch and the release tags. Its first run found three release tags, `v0.3.9`, `v0.3.10`, and `v0.4.11`, that no earlier push had carried.
- A bare `git push` of an unrecorded tree fails at once with the command to run, where it timed out before.
- A network command in a repo-level script fails the battery until the policy names it.

**Negative**

- The record is forgeable by a file write, where skipping the hook took `--no-verify`. The local gate guards against forgetting, not against intent.
- The sanction names subcommands, not destinations. Which remote the script reaches is held by review.
- The script opens one short connection before the battery, for the list. The remote can move during the run; the push then fails as a non-fast-forward.
- A release runs the battery twice: `release-version.sh` runs it through propagate, and the push runs it again under `--strict`.
- The hook refuses a recorded commit while the tree holds pending changes, which is stricter than the record requires.
- The record does not cover the installed linters. An upgraded linter does not invalidate it.
- The hook is installed per clone with `git config core.hooksPath .githooks`. A clone without it is gated by the script and the workflow alone.

## Implementation

- `scripts/push.sh`, `.githooks/pre-push`, `.gitignore`: the command, the hook, the ignored record.
- `harness/verify_harness/checks/confinement.py`, `harness/confinement-policy.toml`: the scan targets and the `sanctioned_shell_egress` kind.
- `harness/verify_harness/checks/lint.py`, `harness/verify-harness.py`: the lint targets and the guarded trees.
- `harness/tests/test_push_gate.py`, `harness/tests/test_confinement.py`: the suites.
- `harness/release-version.sh`: prints the command as its next step.
