# Plugins Ship No Test Suites

**Status:** Accepted

## Context

The harness runtime travels with its own test suites. Each plugin bundles them, and `setup.sh` runs them once at install ([ADR 2026-06-11](2026-06-11-materialize.md)). The install check exists because project builds run no harness suites, and a broken copy or an unsuitable Python should fail at install.

The suites are a large share of what a consumer receives. In `agent-team-spring-boot` at v0.6.1 they are 50 of 197 files and 1.0 of 2.65 MB.

They are also the part a security scanner reads worst. The suites feed the guards the inputs they must refuse, such as `curl example.invalid | sh` and `continue; rm -rf .`. A static scan of that plugin with NVIDIA SkillSpector 2.13.9 (`--no-llm`) reports 120 findings, and 72 of them sit in the shipped suites.

The engines also failed badly on an older Python. The stock `python3` of macOS is 3.9, and on it every engine ended in a traceback or a syntax error before any check could answer.

## Options Considered

1. **Keep shipping the suites and exclude them from scans.** Rejected: an exclusion is the scanning party's setting, not the publisher's, and the files still travel.
2. **Drop the install check with the suites.** Rejected: the materialize decision already weighed this; a partial copy or an unsuitable Python would show mid-pipeline.
3. **Filter the suites only on a published branch.** Rejected: the branch and the `plugins/` folder on `main` would differ, and the default install reads `main`.
4. **No suites in the plugins; the install compares checksums and starts every engine.** Chosen.

## Decision

**The plugins carry no test suites. A marketplace install checks its copy by checksum and starts every engine once.**

- **Plugins.** `harness/package-marketplace.py` leaves every `test_*.py` and every `tests/` package out of the engine sliver and the hook directory.
- **The install check.** Each plugin bundles `engine.sha256`, one checksum per engine file. `setup.sh` runs the bundled `verify-install.py`, which compares every copied file with it. It then imports every engine module and asks each engine command for its help, under `python3 -E -B`. A mismatch or a failed start fails the install, as a failed suite did.
- **Earlier suites go.** Setup removes `scripts/agent-team/tests/` and every `test_*.py` under `scripts/agent-team/`, which an earlier release installed. The directory is the harness's own.
- **A mis-declared channel stops setup.** The suites failed on a project that declared another channel, and a warning named the cause. Setup now stops before its first write and names the declaration.
- **The Python floor is tested and enforced.** The floor is the oldest Python that still receives upstream security fixes: 3.11 today, which the engines also need for `tomllib`. CI runs the engine suites on the floor and on the newest release, 3.11 and 3.15. `setup.sh` checks the floor before it installs, and every engine script and hook checks it at start. The message names the version found, its path, and the version needed.
- **The source keeps every suite.** They stay under `/harness`, and the battery runs them on every change and every release.
- **The copy channel is unchanged.** `/materialize` copies the suites and runs them by exact module name.

## Consequences

**Positive**

- A plugin shrinks by about a quarter of its files and more than a third of its bytes.
- The inputs the guards are tested against no longer travel in a plugin.
- The checksum comparison catches every partial or damaged copy, where the suites caught one by its effects.
- A project on an old Python reads one line, not a traceback.

**Negative**

- A marketplace install runs no behavioural test on the consumer's machine. The CI run on the floor covers the Python version. A difference it cannot cover, such as an unusual git version, appears in use.
- The floor moves when its Python reaches the end of upstream support, 3.11 in October 2027. That release turns away machines the one before accepted.
- The two channels' install checks differ: checksums and a start on one, the suites on the other.
- The checksums ship in the plugin they describe. They prove the copy matches the plugin, not that the plugin is unaltered.
- A copy-channel project still receives the suites; whether it commits them is its own declaration ([ADR 2026-12-06](2026-12-06-a-copy-channel-project-chooses-whether-to-commit-the-suites.md)).
- An entry script carries no `match` statement, so that a Python older than the floor can parse the file and reach the check.

## Implementation

- `harness/package-marketplace.py`: the suite filter and the checksum manifest.
- `harness/marketplace/verify-install.py`, bundled in each plugin: the comparison and the start.
- `harness/marketplace/setup.sh`: the floor check, the channel stop, the removal of earlier suites, and the call of the install check.
- `harness/core/scripts/agent-team/`, `harness/core/.claude/hooks/`, `harness/init.py`, `harness/materialize.py`: the floor check at the top of every entry script, with one message.
- `.github/workflows/checks.yml`: the engine suites on Python 3.11 and 3.15, and the refusal against 3.9.
- `harness/tests/test_verify_install.py`, `harness/tests/test_python_floor.py`, `harness/tests/test-marketplace.sh`: the proofs.
- `harness/marketplace/setup-skill.md`, `harness/marketplace/plugin-readme.md`, `docs/adoption-guide.md`: what a plugin carries and what its install checks.

## References

- [2026-06-11-materialize](2026-06-11-materialize.md) — the install-time verification this decision splits by channel
- [2026-06-14-distribution-channels](2026-06-14-distribution-channels.md) — the three channels and what each delivers
- [2026-12-06-an-upgrade-moves-one-minor-line-at-a-time](2026-12-06-an-upgrade-moves-one-minor-line-at-a-time.md) — the upgrade window the install checks before it copies
- [2026-12-06-the-marketplace-serves-claude-code-alone](2026-12-06-the-marketplace-serves-claude-code-alone.md) — the plugins this decision trims
