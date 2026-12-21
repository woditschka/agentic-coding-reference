---
name: release-version
description: >-
  Cut a new harness version. Evaluates the semantic-version bump from the
  conventional commits since the last v* tag, proposes it with reasoning, and
  asks you to confirm or override (forward-only). Requires a plugin scan
  (/scan-plugins static) without a difference first. On confirmation it runs
  harness/release-version.sh, which stamps harness/VERSION (+ release date),
  runs propagate-harness.sh (propagate + full battery), then creates the local
  chore(release) commit and the annotated v<VERSION> tag, and builds the
  release's commit on the local branches marketplace, with the tag
  mp-v<VERSION>, and agent-team, with the tag cp-v<VERSION>. It STOPS there and
  prints the push command; it never pushes or publishes unasked. Run on a
  clean tree once the feature work is committed. Root-only (Claude Code).
compatibility: claude-code
metadata:
  version: "2.0"
  author: team
---

# release-version

Cut one lockstep version for the whole plugin set: evaluate the bump (judgment,
below), then hand the mechanical rest to `harness/release-version.sh`. The
version stamps every `plugin.json` and the marketplace; its release date
(`harness/VERSION-DATE`) stamps every consumer's `AGENTS.md`; the `v<VERSION>`
tag is the reproducible snapshot and rollback point
([the marketplace ADR](../../../docs/adr/2026-06-14-distribution-channels.md)).

## Precondition

A **clean working tree** — the script refuses anything else, so the release
commit holds only the bump, its restamp, and any retired-paths append this
cycle produced. Commit the feature work first.

No **pending acceptance arm**. An ADR since the last tag that declares an
acceptance arm names a recorded result, or the cut waits for the result. The
plan-file ADR of 2026-10-20 is the form such an arm takes.

A **current plugin scan**. Run `/scan-plugins static` here, unless this
session already ran it on this commit: it reports no difference from
`harness/marketplace/scan-record.json`. The script holds the other half:
it refuses a cut when a plugin's files, or the tree of the branch
`marketplace` or `agent-team`, differ from the digest the record carries.
It compares at the starting commit and again on the staged tree, so neither
ships changed after its scan. A
difference is read and closed there, in a commit before the cut: a defect
fixed, a capability explained in the shipped baseline, the record and the
plugins' `SECURITY.md` figures written. A machine without the scanner stops
here and says so. With plugins and branch trees unchanged since the record the owner decides
whether the cut goes on; with a changed plugin or branch tree the script
refuses it. Offer
the model stage once (`/scan-plugins model`): its findings are read before the
cut and never block it.

**Current generated branches**. The release adds one commit to each of the
branches `marketplace` and `agent-team`, on top of the published one. Run
`git fetch <push remote>` first, or have the owner run it, so that remote's
two branches are current. A clone
that builds without them cannot push: `scripts/push.sh` refuses it
and names the remedy.

## Process

1. **Find the baseline.** The latest release tag:
   ```bash
   git tag --list 'v*' | sort -V | tail -1
   ```
   If none exists, survey from the commit that introduced `harness/VERSION`.

2. **Evaluate the bump** from the conventional commits since the baseline
   (`git log --pretty='%s' <baseline>..HEAD`):

   | Signal | Trigger |
   |---|---|
   | **breaking** | a removed or renamed skill / agent / channel, an API `spec_version` change, a record contract that refuses what the previous version accepted, or a commit marked `!` / `BREAKING CHANGE` |
   | **feature** | a `feat:` commit — a new skill, agent, capability, or channel |
   | **fix** | only `fix:` / `docs:` / `refactor:` / `chore:` / `build:` |

   **The current major is 0, so the pre-1.0 rule applies:** breaking → bump
   MINOR; feature or fix → bump PATCH. The `1.0.0` jump is a deliberate
   stability decision the user makes; never propose it automatically. (At
   `>= 1.0.0`, standard semver: breaking → major, feature → minor, fix → patch.)

3. **Propose and confirm.** Present the computed version with the commits that
   drove it, and name any ADR since the baseline that declares an acceptance
   arm with its recorded result; a pending arm stops here. Ask the user to
   confirm or override.

   **The version number never moves the upgrade floor**
   ([ADR](../../../docs/adr/2026-12-17-the-upgrade-floor-moves-by-decision.md)).
   `harness/UPGRADE-FLOOR` names the oldest release an upgrade starts from:
   v0.2.0, at least until 2027-06-30. After that it moves only when the owner
   decides it, to a release at least six months old, in a commit before the cut
   that also trims the manifest. An earlier release's changelog has announced
   the move.

4. **Write the changelog notes.** `CHANGELOG.md` at the root says what each
   release means for a project that uses the harness. The notes of this
   release sit under `## [Unreleased]`; the script stamps them and refuses a
   cut without any.
   - The style is stated once, in § Changelog style below. Follow it; the
     battery fails a section that leaves the form.
   - Read what is already under the heading, then the commits since the
     baseline. Add a line for each change a project notices that has none,
     and order the list with the most disruptive first.
   - Check every line against the tree: the rule it names exists in this
     release, under the name written.
   - Show the section to the user and apply their wording. Commit it as
     `docs: write the changelog notes for <version>` before the cut, so the
     tree is clean.

5. **Run the script** with the agreed version:
   ```bash
   harness/release-version.sh <new-version>
   ```
   It guards: MAJOR.MINOR.PATCH shape, strictly greater than `harness/VERSION`,
   clean tree, plugins and branch trees unchanged since the recorded scan, changelog notes
   waiting. It stamps those notes as the
   release's section, records the cycle's runtime retirements
   (`harness/retired_paths.py update`), stamps `VERSION` + `VERSION-DATE` (and
   the adoption guide's team-pinning `ref` example), runs
   `propagate-harness.sh`, then creates the `chore(release)` commit and the
   annotated tag. Last it runs `harness/release-branch.sh build` twice. The
   first builds the release's plugins from the tag and adds them as one commit to the local `marketplace`
   branch and tags it `mp-v<VERSION>`
   ([ADR](../../../docs/adr/2026-12-17-the-plugins-leave-main.md)).
   The second adds its installer to the local `agent-team` branch and tags it
   `cp-v<VERSION>`
   ([ADR](../../../docs/adr/2026-12-16-the-agent-team-ships-as-files-on-a-branch.md)).
   A failure there leaves the release commit and tag in place; the script
   names the command to repeat.
   `VERSION-DATE` is the deterministic release date `materialize` writes into
   consumer `AGENTS.md` files; a wall-clock-at-materialize value would break
   the faithfulness battery. A step that fails up to and including the
   release commit, or a signal that ends the cut there, reverts the tree to
   the last commit and aborts with nothing committed. Tracked files are
   restored, so an edit another session made to one during the cut is
   discarded: no other session writes in this tree during a cut. A new file
   under `samples/` is removed. Every other new file is moved under
   `.scratch/release-revert/<UTC stamp>/` with its path kept, and the script
   names each. Fix at source, then re-run the same version.

6. **Stop.** Relay the push command the script prints — do not execute it
   ([push requires approval](../../../AGENTS.md)). `scripts/push.sh` lists the
   release commit and the tag, the `marketplace` and `agent-team` branches and
   their tags, asks once, runs the battery, then pushes all six.
   After the tag is pushed, a GitHub Release can be promoted from it later.
   Say when a recording on Codex CLI and Mistral Vibe is due: at the first
   release of a minor line, and when the range touches either tool's target
   or the managed rules chapter
   ([`evals/README.md` § A recorded run on Codex CLI or Mistral Vibe](../../../evals/README.md#a-recorded-run-on-codex-cli-or-mistral-vibe)).
   It runs on the new tag and spends model usage: name it, never start it.

## Changelog style

`CHANGELOG.md` is written for a person whose project uses the harness, not for a maintainer. This section is the one statement of its style. The root `AGENTS.md` summarizes it, and the battery checks its form. It holds for a line written with a change as for the notes of a release.

- **One flat list per release.** One line per change, the most disruptive first. No category headings: a rename or a refusal is a change and sits in the list.
- **Only what a project notices.** A command, a file in the project, a refusal, a rename, a supported tool. The deck, the eval bench, the battery and the maintainer tooling stay in the milestone timeline.
- **The project's terms.** A line says what the reader sees or does. The mechanism behind it belongs in the docs, behind a link when steps exist.
- **One closing `**To upgrade:**` line.** The command, then anything the upgrade asks beyond it. Every release from 0.5.0 on has one, also when the command is all. The sections before 0.5.0 were written from the commit history and carry the list alone.
- **Short.** One or two sentences per line. A release with two lines is complete.
- **Written when the change is made.** The line goes under `## [Unreleased]` in the commit that makes the change. The release headings are stamped by `harness/release-version.sh`, never by hand.

```markdown
## [0.6.1] - 2026-12-05

- `/ship` is now `/ship-it`. Claude Code reserves the name `/ship` and no longer loads the old skill.
- `/new-feature` and `/next` ask before they drop a slice in progress.

**To upgrade:** run `/materialize`, or `marketplace-setup` after the plugin update. It lists the old `ship` skill for removal.
```

The battery fails a release section with a sub-heading, with prose above the upgrade line, or without that line.

## Verdict format

```
## release-version: <date>

Baseline:  <last tag or "first release">
Bump:      <current> → <new> (<major|minor|patch>) — <one-line reason>
Propagate: propagate-harness PASS | FAIL (<step>)
Created:   commit chore(release): v<new>  +  tag v<new>  +  branch marketplace, tag mp-v<new>  +  branch agent-team, tag cp-v<new>  (local, unpushed)

Next (run manually): scripts/push.sh
```

## What it does NOT do

- **Does not push or publish.** The script creates the commit and the local tag, then prints the push command.
- **Does not bump to `1.0.0` on its own** — that is a deliberate stability decision.
- **Does not run on a dirty tree** — the script enforces this.
- **Does not re-stamp project-owned sample briefs** — those carry their `init`-time version by the decoupled-version rule; the restamp covers only the harness-owned runtime and the plugins.
