# Architecture Decision Records

This directory is the reference's **decision log** — why the agentic harness is shaped the way it is, and how it evolved. Each ADR records the options considered, the trade-offs, and the choice.

These are decisions about the **reference harness itself** (the methodology described in [`../agentic-harness.md`](../agentic-harness.md) and [`../specialist-agent-workflow.md`](../specialist-agent-workflow.md)). The implementations that realize them live under `samples/`. The samples ship no ADRs — a consumer's `docs/adr/` starts with only the README stub, and its decision log is its own; they do not carry this evolution history.

This log pairs with the [Project History](../project-history.md): the history is the *what/when* timeline; these ADRs are the *why*.

**Governance:** See the [`document-writing` skill](../../harness/core/.claude/skills/document-writing/documentation-standards.md) for how documents relate and cross-reference; see the [`adr-template` skill](../../harness/core/.claude/skills/adr-template/SKILL.md) for when to create ADRs.

## Format

Each ADR is a markdown file named `YYYY-MM-DD-title-in-kebab-case.md`, one per standing decision. Keep it concise (aim under 110 lines), write in present tense, and link related ADRs when decisions interact. A published decision is one on the remote's default branch; when it changes, update the status and supersede rather than delete. An ADR not yet there is a draft and is edited in place; the `prepare-ship` skill folds a feature's drafts at feature close. At a publication boundary the maintainer may compact the published log to one ADR per standing decision ([the decision-log ADR](2026-06-07-the-decision-log.md)). A compacted ADR states the standing decision; the ADRs it replaced stay in git under their old paths. The filename date is the earliest decision the ADR holds.

New ADRs follow this skeleton:

```markdown
# <Decision as a Declarative Title>

**Status:** <see values below>

## Context              <!-- the forces; what made a decision necessary -->
## Options Considered   <!-- numbered; each rejected option carries its rejection reason -->
## Decision             <!-- the choice, bold first sentence, then the load-bearing details -->
## Consequences         <!-- Positive / Negative subsections when both exist -->
## Implementation       <!-- where the decision landed; omit when Decision already names the files -->
## References           <!-- related ADRs and docs, each with a clause saying why it relates -->
```

`Status` values: `Accepted`, `Accepted (<qualifier>)` when a later ADR amends part of it, or `Superseded by <linked ADR>`. When a later decision amends or supersedes an earlier one, update the earlier file's status line; it is the single source. The index below is generated from it (`harness/render-adr-index.py`, battery-gated), never hand-edited. Add a short blockquote note under the status saying what changed and what still holds. Keep the status line one compact clause chain (it renders as a table cell); qualify any section-anchor link with the ADR's own filename so it resolves from this index too.

Between compactions an accepted ADR is immutable apart from its status line: a new decision is a new ADR. A citation of a decision the compaction folded names the holding ADR; the folded text is read from git.

## Index

| Date | Decision | Status |
|------|----------|--------|
| 2026-03-22 | [Skill-Based Agent Architecture](2026-03-22-skill-based-agent-architecture.md) | Accepted |
| 2026-05-08 | [The Handoff Ledger Is Append-Only JSONL Written Through One Tool](2026-05-08-the-handoff-ledger.md) | Accepted (the approval hook defers two records and, in a plugin, compares the engines first, by [2026-12-10](2026-12-10-the-plugin-keeps-its-engines-in-the-project.md)) |
| 2026-06-03 | [Principles Over Rigid Rules in Harness Prose](2026-06-03-principles-over-rigid-rules.md) | Accepted (revisit item closed by 2026-07-14; see note) |
| 2026-06-04 | [The Dispatch Lifecycle Is Observable From the Ledger Alone](2026-06-04-dispatch-lifecycle.md) | Accepted (stop guard widened to every owed dispatch by [2026-11-28](2026-11-28-the-root-is-held-while-a-dispatch-is-owed.md)) |
| 2026-06-05 | [The Change-Grader: A Terminal Advisory Read That Names the Reading Depth](2026-06-05-the-change-grader.md) | Accepted |
| 2026-06-07 | [The Decision Log Lives at the Root, Is Rewritable Until Published, and Is Compacted at a Boundary](2026-06-07-the-decision-log.md) | Accepted (the regroup's groups amended by [2026-12-20](2026-12-20-a-regroup-is-rehearsed-before-the-branch-moves.md)) |
| 2026-06-11 | [Materialize Is a Complete Replacement Run From the Root](2026-06-11-materialize.md) | Accepted (the retired-paths manifest bounded to the upgrade window by [2026-12-06](2026-12-06-an-upgrade-moves-one-minor-line-at-a-time.md); the plugin install check moved to checksums by [2026-12-06](2026-12-06-plugins-ship-no-test-suites.md); the `harvest` skill retired by the amendment of 2026-12-23) |
| 2026-06-11 | [Judgment Roles Run the Premium Tier; the Ledger Routes Routine Work to the Checklist Tier](2026-06-11-model-tiering.md) | Accepted |
| 2026-06-12 | [The Project's Docs Are the Harness–Project API](2026-06-12-docs-as-harness-project-api.md) | Accepted (a chapter the project wrote before its first install is kept, by [2026-12-20](2026-12-20-a-projects-own-chapter-survives-first-contact.md)) |
| 2026-06-13 | [Documentation Standards Ship as Runtime, With a Budget, Provenance, and Stack Fragments](2026-06-13-documentation-standards.md) | Accepted (the empty testing and Go slots filled by [2026-12-22](2026-12-22-a-test-is-judged-by-the-defects-it-catches.md)) |
| 2026-06-14 | [Three Distribution Channels Deliver One Agent-Team](2026-06-14-distribution-channels.md) | Accepted (Mistral Vibe added as a fourth tool, not a plugin target, by [2026-11-28](2026-11-28-mistral-vibe-as-a-fourth-tool.md); the Copilot plugins retired by [2026-12-06](2026-12-06-the-marketplace-serves-claude-code-alone.md)) |
| 2026-06-14 | [layout.toml Declares the Project; Engines and Schemas Read It](2026-06-14-layout-declares-the-project.md) | Accepted |
| 2026-06-14 | [The Doctor Is a Project-Side Engine; audit-docs Runs It First](2026-06-14-the-doctor.md) | Accepted |
| 2026-06-16 | [The Nine-Clause Bar Carries Security and Workload Fit as Producer Law](2026-06-16-the-nine-clause-bar.md) | Accepted |
| 2026-06-18 | [The Reviewer Roster: A Doctor-Enforced Floor, Dispatched in Proportion to Risk](2026-06-18-the-reviewer-roster.md) | Accepted |
| 2026-06-19 | [The Product Expert and the Root Conversation](2026-06-19-the-product-expert-and-the-root-conversation.md) | Accepted |
| 2026-06-21 | [Fresh-Eyes Review Over a Canonical Change Set](2026-06-21-fresh-eyes-review-changeset.md) | Accepted (the `scripts/changeset.sh` verb retired by the [2026-07-17 amendment](2026-07-06-the-python-core.md); callers invoke `python3 scripts/changeset.py`, and the one-definition rule stands; plan file retired by [2026-10-20](2026-10-20-slice-sizing-and-the-checkpoint.md); base moved to the slice's start by [2026-11-28](2026-11-28-review-is-reduced-only-on-proof.md)) |
| 2026-06-26 | [Open-Closed DDD: An Opinionated Default Over a Closed Kernel](2026-06-26-ddd-open-closed.md) | Accepted |
| 2026-07-02 | [Pipeline Contracts Are Executed by Deterministic Engines](2026-07-02-deterministic-routing-engines.md) | Accepted |
| 2026-07-02 | [The Maintainer Workflow Is Tiered: a Deterministic Battery Under One Judgment Skill](2026-07-02-tiered-maintainer-workflow.md) | Accepted (the pre-push hook's battery run replaced by a push command, and the bash scan extended to `scripts/` and `.githooks/`, by [2026-12-05](2026-12-05-a-push-runs-the-battery-before-it-connects.md); the rule that prose is never gated narrowed by [2026-12-22](2026-12-22-a-test-is-judged-by-the-defects-it-catches.md)) |
| 2026-07-06 | [The Harness Core Is Typed, Stdlib-Only Python in Domain Packages](2026-07-06-the-python-core.md) | Accepted |
| 2026-07-12 | [Improvement Proposals Are Judged by Enforcement, With Cost as Tiebreaker](2026-07-12-resilience-first-improvement-doctrine.md) | Accepted |
| 2026-07-14 | [Review Convergence: Delta-Sized Fix Rounds, Bounded at Three, Scope Locked to the Owner's Words](2026-07-14-review-convergence.md) | Accepted (fix-round roster, approved findings and baseline amended by [2026-11-28](2026-11-28-review-is-reduced-only-on-proof.md)) |
| 2026-07-15 | [The Eval Bench Measures Cost per Pass, Attributed per Transcript File, on One Task Fingerprint](2026-07-15-the-eval-bench.md) | Accepted (bar 2 adds a finished pipeline from 2026-11-28, per [2026-11-28](2026-11-28-the-bar-requires-a-finished-pipeline.md)) |
| 2026-07-16 | [Confined Agent Tools](2026-07-16-confined-agent-tools.md) | Accepted (a third command, `vibe-dev`, and two version pins added by [2026-11-28](2026-11-28-mistral-vibe-as-a-fourth-tool.md); a third pin added 2026-12-07; the base stamp added 2026-12-22; a fourth command, `codex-dev`, and a third settings delivery added by [2026-12-12](2026-12-12-codex-dev-confines-codex-cli.md)) |
| 2026-07-17 | [Module Derivation: Named Layouts Expand to a Regex Primitive](2026-07-17-module-derivation.md) | Accepted |
| 2026-07-18 | [Design Truth Holds Mid-Slice Without a Pipeline Re-Flow](2026-07-18-design-truth-mid-slice.md) | Accepted |
| 2026-09-03 | [Test Conventions Are Decided at Write Time and Carry Their Evidence](2026-09-03-test-conventions-at-write-time.md) | Accepted (listing reading gated 2026-10-30; see note) |
| 2026-09-12 | [The Outer Loop Reads the Team's Board Through a Project-Owned Connector](2026-09-12-backlog-connector.md) | Accepted |
| 2026-09-13 | [A Product Workspace Holds the Product Truth; Module Repositories Are Members Checked Out on Demand](2026-09-13-product-workspace-with-member-modules.md) | Accepted (member placement decided 2026-09-18; spike half run 2026-09-18; change 1 of 3 landed 2026-09-19; see Implementation) |
| 2026-10-20 | [The Implementer Keeps No Plan File and the Checkpoint Runs the Gate](2026-10-20-slice-sizing-and-the-checkpoint.md) | Accepted (the size cap re-measured 2026-11-02; see note) |
| 2026-10-30 | [A Required Gate Check Is Checked Where the Project Declares It](2026-10-30-the-gate-vocabulary-is-checked.md) | Accepted |
| 2026-11-02 | [The Owner's Reach Is a Recorded Fact, and a Split Slice Routes Its Own Continuation](2026-11-02-the-owner-is-a-recorded-fact.md) | Accepted |
| 2026-11-24 | [AGENTS.md Is the Rules File](2026-11-24-agents-md-as-the-rules-file.md) | Accepted |
| 2026-11-26 | [A Recorded Halt Stands Until a Human Answers](2026-11-26-a-halt-stands-until-a-human-answers.md) | Accepted |
| 2026-11-26 | [A Findings Round Runs Its Owners Upstream First](2026-11-26-fix-owners-run-upstream-first.md) | Accepted |
| 2026-11-26 | [A Review Counts Only for Current Inputs, and Recovery Is Bounded](2026-11-26-review-reads-current-inputs.md) | Accepted (the bounce count reads the recorded decisions since 2026-12-13; see note) |
| 2026-11-26 | [The Routing Decision Is a Record](2026-11-26-the-routing-decision-is-a-record.md) | Accepted (the override refuses a name that is no agent of the project, by [2026-12-13](2026-12-13-an-override-names-an-agent-of-the-project.md)) |
| 2026-11-27 | [How the Harness Behaves Is Stated Once](2026-11-27-how-the-harness-behaves.md) | Accepted |
| 2026-11-28 | [Mistral Vibe Is a Fourth Tool, Shipped Experimental](2026-11-28-mistral-vibe-as-a-fourth-tool.md) | Accepted (one key held for every project by [2026-12-02](2026-12-02-vibe-dev-holds-one-key-for-every-project.md); the message guard added and the gap list superseded by [2026-12-03](2026-12-03-vibe-gets-the-message-guard-and-no-entry-text.md); the pinned release replaced by the 3.x line by [2026-12-04](2026-12-04-vibe-dev-follows-the-vibe-major-line.md); mouse capture declared off by [2026-12-04](2026-12-04-vibe-dev-leaves-selection-to-the-terminal.md); the experimental label dropped by the 2026-12-05 amendment; the model pin moved to `mistral-5-flash` by the 2026-12-18 amendment) |
| 2026-11-28 | [Review Is Reduced Only on Proof](2026-11-28-review-is-reduced-only-on-proof.md) | Accepted |
| 2026-11-28 | [The Bar Requires a Finished Pipeline](2026-11-28-the-bar-requires-a-finished-pipeline.md) | Accepted |
| 2026-11-28 | [The Gate Always Runs in Full](2026-11-28-the-gate-always-runs-in-full.md) | Accepted |
| 2026-11-28 | [The Root Is Held While a Dispatch Is Owed](2026-11-28-the-root-is-held-while-a-dispatch-is-owed.md) | Accepted |
| 2026-11-29 | [Instructions Are Rules and Steps](2026-11-29-instructions-are-rules-and-steps.md) | Accepted |
| 2026-11-29 | [Producers Check What Reviewers Check](2026-11-29-producers-check-what-reviewers-check.md) | Accepted |
| 2026-11-29 | [The Requirement States Intention](2026-11-29-the-requirement-states-intention.md) | Accepted |
| 2026-12-02 | [vibe-dev Holds One Key for Every Project](2026-12-02-vibe-dev-holds-one-key-for-every-project.md) | Accepted |
| 2026-12-03 | [Vibe Gets the Message Guard and No Entry Text](2026-12-03-vibe-gets-the-message-guard-and-no-entry-text.md) | Accepted |
| 2026-12-04 | [A Vibe Root Starts Agents From Their Definitions](2026-12-04-a-vibe-root-starts-agents-from-their-definitions.md) | Accepted |
| 2026-12-04 | [An Entry Skill Asks Before It Drops a Live Slice](2026-12-04-an-entry-skill-asks-before-it-drops-a-live-slice.md) | Accepted |
| 2026-12-04 | [Harness Engines Sit in One Directory](2026-12-04-harness-engines-sit-in-one-directory.md) | Accepted |
| 2026-12-04 | [vibe-dev Follows the Vibe Major Line](2026-12-04-vibe-dev-follows-the-vibe-major-line.md) | Accepted |
| 2026-12-04 | [vibe-dev Leaves Selection to the Terminal](2026-12-04-vibe-dev-leaves-selection-to-the-terminal.md) | Accepted |
| 2026-12-05 | [A Push Runs the Battery Before It Connects](2026-12-05-a-push-runs-the-battery-before-it-connects.md) | Accepted |
| 2026-12-05 | [The Commit-and-Push Skill Is `ship-it`](2026-12-05-the-commit-and-push-skill-is-ship-it.md) | Accepted |
| 2026-12-06 | [A Copy-Channel Project Chooses Whether to Commit the Suites](2026-12-06-a-copy-channel-project-chooses-whether-to-commit-the-suites.md) | Accepted |
| 2026-12-06 | [An Upgrade Carries a Project's Engine Changes Over](2026-12-06-an-upgrade-carries-a-projects-engine-changes-over.md) | Accepted |
| 2026-12-06 | [An Upgrade Moves One Minor Line at a Time](2026-12-06-an-upgrade-moves-one-minor-line-at-a-time.md) | Accepted (the count of minor lines replaced by a promised time, by [2026-12-17](2026-12-17-the-upgrade-floor-moves-by-decision.md)) |
| 2026-12-06 | [Plugins Ship No Test Suites](2026-12-06-plugins-ship-no-test-suites.md) | Accepted |
| 2026-12-06 | [The Marketplace Serves Claude Code Alone](2026-12-06-the-marketplace-serves-claude-code-alone.md) | Accepted |
| 2026-12-07 | [A Hook Registration Counts at the Project Root](2026-12-07-a-hook-registration-counts-at-the-project-root.md) | Accepted |
| 2026-12-07 | [A Release Scans Its Plugins First](2026-12-07-a-release-scans-its-plugins-first.md) | Accepted (the record is held to digests kept before the scan, not to file times, by [2026-12-20](2026-12-20-a-scan-is-held-to-digests-kept-before-it.md); the scan also reads both generated branch trees, by [2026-12-21](2026-12-21-each-generated-branch-carries-its-scan-reasons.md)) |
| 2026-12-07 | [A Scanner Finding Is Fixed or Explained](2026-12-07-a-scanner-finding-is-fixed-or-explained.md) | Accepted (each generated branch carries the reasons at its root as well, by [2026-12-21](2026-12-21-each-generated-branch-carries-its-scan-reasons.md)) |
| 2026-12-07 | [One Materialize Skill on Every Channel](2026-12-07-one-materialize-skill-on-every-channel.md) | Accepted |
| 2026-12-07 | [The OpenCode Target Moves to OpenCode 2](2026-12-07-the-opencode-target-moves-to-opencode-2.md) | Accepted |
| 2026-12-07 | [The Plugins Ship Alone on a Branch](2026-12-07-the-plugins-ship-alone-on-a-branch.md) | Accepted (`main` is no marketplace any more, by [2026-12-17](2026-12-17-the-plugins-leave-main.md); a root `.gitignore` joins the branch's content, by [2026-12-10](2026-12-10-the-plugin-keeps-its-engines-in-the-project.md)) |
| 2026-12-10 | [The Plugin Keeps Its Engines in the Project](2026-12-10-the-plugin-keeps-its-engines-in-the-project.md) | Accepted |
| 2026-12-12 | [Codex CLI Is a Fifth Tool, Shipped Experimental](2026-12-12-codex-cli-as-a-fifth-tool.md) | Accepted (the reviewer edit guard widened to three more agents, and the doctor's hook check to the mode, 2026-12-13; see note; the experimental label dropped by the 2026-12-19 amendment) |
| 2026-12-12 | [codex-dev Confines the Codex CLI](2026-12-12-codex-dev-confines-codex-cli.md) | Accepted (the install floats on the newest release by the 2026-12-18 amendment) |
| 2026-12-12 | [Prepare-Ship Rewinds Through a Guarded Command](2026-12-12-prepare-ship-rewinds-through-a-guarded-command.md) | Accepted (the move, the clean check, the detached HEAD, the backup and the failed move amended by [2026-12-12](2026-12-12-the-rewind-moves-by-a-checkout-that-overwrites-nothing.md)) |
| 2026-12-12 | [The Battery Runs Marked Suites Beside Each Other](2026-12-12-the-battery-runs-marked-suites-beside-each-other.md) | Accepted |
| 2026-12-12 | [The Rewind Moves by a Checkout That Overwrites Nothing](2026-12-12-the-rewind-moves-by-a-checkout-that-overwrites-nothing.md) | Accepted (the recovery from a failed pick amended by [2026-12-20](2026-12-20-a-regroup-is-rehearsed-before-the-branch-moves.md)) |
| 2026-12-12 | [The Skills Sit in `.agents/skills`, With a Copy for Claude Code](2026-12-12-the-skills-tree-follows-the-tools.md) | Accepted (decided by the owner on 2026-12-12) |
| 2026-12-13 | [An Override Names an Agent of the Project](2026-12-13-an-override-names-an-agent-of-the-project.md) | Accepted |
| 2026-12-14 | [The Bench Records Tagged Runs on Codex CLI and Mistral Vibe](2026-12-14-the-bench-records-tagged-runs-on-codex-cli-and-mistral-vibe.md) | Accepted |
| 2026-12-16 | [The Agent Team Ships as Files on a Branch](2026-12-16-the-agent-team-ships-as-files-on-a-branch.md) | Accepted |
| 2026-12-17 | [Checks Take Turns and Always End](2026-12-17-checks-take-turns-and-always-end.md) | Accepted |
| 2026-12-17 | [Every Stack Runs Its Checks Through One Command](2026-12-17-every-stack-runs-its-checks-through-one-command.md) | Accepted |
| 2026-12-17 | [The Plugins Leave Main](2026-12-17-the-plugins-leave-main.md) | Accepted |
| 2026-12-17 | [The Upgrade Floor Moves by Decision](2026-12-17-the-upgrade-floor-moves-by-decision.md) | Accepted |
| 2026-12-20 | [A Project's Own Chapter Survives First Contact](2026-12-20-a-projects-own-chapter-survives-first-contact.md) | Accepted |
| 2026-12-20 | [A Regroup Is Rehearsed Before the Branch Moves](2026-12-20-a-regroup-is-rehearsed-before-the-branch-moves.md) | Accepted |
| 2026-12-20 | [A Scan Is Held to Digests Kept Before It](2026-12-20-a-scan-is-held-to-digests-kept-before-it.md) | Accepted |
| 2026-12-21 | [Each Generated Branch Carries Its Scan Reasons](2026-12-21-each-generated-branch-carries-its-scan-reasons.md) | Accepted |
| 2026-12-22 | [A Test Is Judged by the Defects It Catches](2026-12-22-a-test-is-judged-by-the-defects-it-catches.md) | Accepted |
| 2026-12-22 | [The Mutation Check Is Our Own Script](2026-12-22-the-mutation-check-is-our-own-script.md) | Accepted |
| 2026-12-24 | [The Judge Rates Named Defects](2026-12-24-the-judge-rates-named-defects.md) | Accepted |
| 2026-12-25 | [claude-vm Confines a Session by Account in a Virtual Machine](2026-12-25-claude-vm-confines-by-account-in-a-virtual-machine.md) | Accepted |
| 2026-12-25 | [The Design Expert Keeps the README and the Member Designs](2026-12-25-the-design-expert-keeps-the-readme-and-member-designs.md) | Accepted |
| 2026-12-30 | [A Trial Measures One Generalist Against the Team](2026-12-30-a-trial-measures-one-generalist-against-the-team.md) | Accepted (runs on Codex CLI and Mistral Vibe recorded, and a stated reading per model and shape, by the 2026-12-31 amendment) |
