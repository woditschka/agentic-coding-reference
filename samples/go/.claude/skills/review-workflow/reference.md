# Review Workflow Reference

Consulted on demand from the `review-workflow` skill — when a finding needs a `bar_clause` slug, a severity default, or an owner to route to, and when the feature-implementer processes findings. Routine dispatches (a clean `approved` record) never need this file.

## Quality-Bar Clause Mapping (`bar_clause` field)

The nine clauses below are the conjunctive "done" definition for any change. The clauses themselves are defined in [`tdd-principles.md`](../tdd-workflow/tdd-principles.md) (§ Scope Discipline, § Code That Reads Cold, § Operationally Honest, § Secure by Design), with mechanics in [`docs/testing-principles.md`](../../../docs/testing-principles.md), [`docs/architecture-principles.md`](../../../docs/architecture-principles.md), and [`docs/security-principles.md`](../../../docs/security-principles.md). This file owns the *canonical slug list* — the schema enum on `review-feedback.bar_clause` references back to this table.

When a finding violates one of these clauses, set the optional `bar_clause` field on the finding to the matching slug. The `change-grader`'s reviewer_hedging facet reads the flagged clauses as a hedge signal; reviewers and operators thereby get a shared frame for what part of the bar came under pressure.

| `bar_clause` | Set when the finding shows… | Reviewers that typically raise it | Defined in |
|---|---|---|---|
| `fit-for-purpose` | Speculative generality, abstractions without two real call sites, defensive code for impossible cases, scope creep | code-quality, test, security | `tdd-principles` § Scope Discipline |
| `spec-grounded` | Behavior outside the requirement, silently absorbed scope drift, unresolved spec ambiguity | code-quality, doc | `tdd-principles` § Scope Discipline |
| `legible-cold` | Inaccurate names, structure that obscures intent, mixed abstraction levels in one function, non-obvious decisions without why-comments or ADRs | code-quality, doc | `tdd-principles` § Code That Reads Cold |
| `correct` | Spec cases not handled, listed failure modes not handled, boundary inputs not validated | test, security | `tdd-principles` § Code That Reads Cold; `testing-principles` § Edge Case and Boundary Testing |
| `tested-as-spec` | Tests of implementation detail, mocks of internal code, test names that do not read as specification, missing failure-mode coverage, pure logic covered only through a framework-booted test, a collaborator's case table repeated through a client's suite, a test per private function | test | `tdd-principles` § Code That Reads Cold; `testing-principles` § Tests Are Specifications, § Test Naming, § Mocking Policy |
| `consistent-with-codebase` | Pattern or naming mismatch with neighboring code, unjustified style deviation, unjustified divergence from the neighboring implementation of a secured concern, extension of a neighbor's weakness to a new path | code-quality, security | `tdd-principles` § Scope Discipline; `architecture-principles` § Naming |
| `operationally-honest` | Errors without actionable context; a structure that does not fit its `system-design.md` § Scale and Load row; a hand-written routine a library provides; a performance claim without measurement or reasoned marker; a missing rollback note | code-quality (workload fit), security (error context, rollback) | `tdd-principles` § Operationally Honest; `architecture-principles` § Domain Core |
| `human-maintainable` | Artifacts that only make sense to re-prompt, comments addressed to the agent, code shape that depends on the harness being present | doc, code-quality | `tdd-principles` § Operationally Honest |
| `secure-by-design` | Unvalidated input crossing a trust boundary, secrets reaching logs/errors/URLs, excess privilege, error paths that fail open, resource use without bounds | security | `tdd-principles` § Secure by Design; `security-principles` |

Procedural findings (lint, typo, missing language tag on a fence) carry `tag` but no `bar_clause` — they are mechanical and do not target a clause. A single finding may carry both `tag` and `bar_clause` when both apply: a `blocked` finding for a missing rollback note also carries `bar_clause: "operationally-honest"`.

## Artifact Ownership

Review feedback targets the artifact, not a fixed agent. A `truncation` finding is the exception: a checkpoint is the implementer's, whatever its location names. `route` dispatches the owners one at a time, the most upstream first. Route fixes to the owning agent:

| Artifact | Owner Agent | Autofix Exception |
|---|---|---|
| `docs/prd.md` | product-requirements-expert | Root applies `tag: "autofix"` per `handoff-routing` § Root-Applied Autofix on Doc Paths; all other tags route to product-requirements-expert |
| `docs/system-design.md`, `docs/adr/*.md` | system-design-expert | Root applies `tag: "autofix"` per `handoff-routing` § Root-Applied Autofix on Doc Paths; all other tags route to system-design-expert |
| `README.md`, and in a product workspace a member's `README.md`, `docs/system-design.md` and `docs/adr/*.md` (`../<member>/…`) | system-design-expert | Root applies `tag: "autofix"` per `handoff-routing` § Root-Applied Autofix on Doc Paths; all other tags route to system-design-expert |
| `docs/architecture-principles.md` | system-design-expert, as the brief's steward | The steward proposes the wording to the owner by `consultation-request`; with the owner absent it records the proposal as an open point in its record's `notes`. A reviewer states a recorded open point in one clause and does not re-block on it |
| `docs/ubiquitous-language.md` | product-requirements-expert, as the brief's steward | An entry for a term the change introduces is a direct write (`prd-authoring` § Ubiquitous Language Discipline); any other change follows the architecture brief's rule |
| `docs/testing-principles.md`, `docs/security-principles.md` | feature-implementer records the open point in `.scratch/escalations.md` | The brief's owner is its reviewer, which edits it only as a consented diff after the run; the same one-clause rule applies on re-review |
| Production source (`prod_roots` in `scripts/layout.toml`) | feature-implementer | — |
| Test source | feature-implementer | — |
| Resource/config files, templates | feature-implementer | — |

Do not bundle doc fixes into a feature-implementer call. Do not send code fixes to doc agents.

## Root-Applied Autofix Eligibility

Root may apply `tag: "autofix"` findings on `docs/system-design.md`, `docs/adr/*.md`, `docs/prd.md`, a README and a member's design docs directly, without redispatching the owning expert — the apply procedure, its bounds, and the audit records (`design-doc-autofix`, `prd-autofix`) live in the `handoff-routing` skill § Root-Applied Autofix on Doc Paths. What the reviewer owns is eligibility: the rules live in the `document-writing` skill's `autofix-protocol.md` — § Autofix on Design-Doc Paths, § Autofix on a README and a Member's Design Docs, and § Autofix on the PRD Path. Doc-reviewer never tags a finding `autofix` on these paths unless every condition there holds, and names one file per autofix finding. The quality bar lives in the `blocked` and `clarify` paths (with `clarify_target` naming the owning expert), which still route to the owning expert.

## Issue Classification

| Checklist Category | Default Severity | Tag |
|--------------------|-----------------|-----|
| Cross-document coherence | Critical | `blocked` |
| README line restating a recorded fact that the change made stale (§ Root-Applied Autofix Eligibility) | Fixable | `autofix` |
| PRD boundary violations (source code, signatures, internal references) | Critical | `blocked` |
| PRD carrying mechanism (flag/exit-code tables, output layouts) or per-requirement scaffolding (`Input`/`Output`/`Constraints`/`Depends On`) | Critical | `blocked` |
| system-design.md mirroring source — field/parameter/key enumeration in a table OR in prose | Critical | `blocked` |
| A document granting itself a reviewer-check exemption ("reviewers may skip X here") | Critical | `blocked` |
| Security vulnerabilities (CRITICAL/HIGH per `security-checks` skill) | Critical | `blocked` |
| Structural issues (missing anchors, broken links) | Fixable | `autofix` |
| Writing standards | Fixable | `autofix` |

`severity` is mandatory on `autofix` and `blocked` findings; Gate 4 bounces a record that omits it. This table gives the default for its categories; outside them, `blocked` defaults to `critical` and `autofix` to `fixable`. A finding that is `blocked` only because its fix adds a business rule keeps the severity its defect earns; the default does not apply to it. Defaults never cap judgment: a finding that must not merge is `critical` whatever its tag — on a critical-only round that question decides the verdict (`SKILL.md` § Review-Round Convergence).

## Processing Reviews

After all reviewers complete — and after the Reviewer Stall Check (`handoff-routing` skill § Reviewer Stall Check: `route` detects, root re-dispatches) confirms every pass-roster record is present:

1. feature-implementer reads all `review-feedback` records in the roster (latest per reviewer for the active `req_id`).
2. `tag: "autofix"` findings: fix immediately using the `fix` field. Steps 2 and 3 share the holds each states. A fix whose delta would change behavior on a route or flow the slice's bullets do not name is a requirement gap. Append a `consultation-request` targeting `product-requirements-expert` naming the finding's line, and apply the fix only under the response, which `route` returns once the request has closed the dispatch (`handoff-routing` § Mid-Implementation Consultation). When a fix raises both holds, the design question goes first.
3. `tag: "blocked"` findings: fix immediately; escalate when the fix stays unclear after the holds. A finding that contradicts the design doc's assignment or the slice's `design-block` is a design question, whatever its tag. So is one whose fix adds a business rule that no row of `docs/system-design.md` or `docs/architecture-principles.md`, no `design-block`, and no `consultation-response` places. A brief row places a rule when it assigns the rule's kind a layer. A `design-block` or `consultation-response` places only a rule it names with its layer. A neighboring rule's home places nothing, in a record or a brief row. Append a `consultation-request` to the system-design-expert naming the finding's line, and land the fix where the response places it. Never carry such a finding silently into a build-pass.
4. `tag: "escalate"` findings: the router halted on the finding before this dispatch, and the human answered. The dispatch prompt relays that answer verbatim; resolve the finding as it directs. With no answer in the prompt, read the slice's latest `human-decision` record in the ledger. An answer the artifacts contradict is a pushback, not a silent fix: append a `consultation-request` targeting `human` and stop.
5. `tag: "clarify"` findings: request clarification from the agent named in `clarify_target`.
6. `tag: "truncation"` findings: nothing to fix — the finding marks unreviewed surface; step 9's re-run re-invokes the reviewer for it.
7. (No consolidated summary file needed; the roster's `review-feedback` records are the canonical record.)
8. If every reviewer with feedback in the current review cycle holds a latest `"approved"` verdict, the feature is complete (`route-spec.md` § Gate 5 — only a superseding `design-block` resets the cycle).
9. If any `verdict` is `"changes_requested"` or `"blocked"`, apply the edits the `autofix` and `blocked` findings owe, then run the quality gate (a fresh `build-failure` or `build-pass` record) and re-invoke reviewers. The gate runs once per dispatch beyond the checkpoint § Partial-Artifact Contract names; a red gate is record-and-exit. The re-review ladder is bounded: from round 3 the pass is critical-only, and dissent past 3 fix rounds halts for the human (`SKILL.md` § Review-Round Convergence).
