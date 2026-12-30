# Autofix Eligibility on Owned Doc Paths

The closed eligibility rules for `tag: "autofix"` findings on the expert-owned doc paths, shipped once from the harness core beside the stack's `review-checks.md`, whose checklist applies them. Root's apply procedure lives in the `handoff-routing` skill § Root-Applied Autofix on Doc Paths; `scripts/agent-team/handoff.py audit-autofix` re-checks the bounds mechanically at gate time.

## Autofix on Design-Doc Paths

Design-doc paths are `docs/system-design.md` and any file under `docs/adr/`. Only the system-design-expert may make substantive edits to these files. The autofix protocol exists so root can apply mechanical fixes without redispatching system-design-expert for every typo.

A finding may carry `tag: "autofix"` on a design-doc path only when **every** condition below holds:

1. The finding's check category is one of: **writing-standards** (sentence length, prohibited words without data, vague adjectives, missing periods on bullet points) or **structural** (missing `<a id="...">` anchor for an existing REQ-ID, missing language tag on a code fence, em-dash vs hyphen in ADR refs, table column-count fix, broken intra-file link, a restated list count where the fix removes the count clause).
2. The `fix` field is present and is a literal replacement string — not a description of what to change, not a sketch, not a TODO. Root applies it verbatim via Edit.
3. The proposed change is bounded: ≤5 lines and ≤200 characters of file content, measured from its first changed character to its last.
4. The proposed change does NOT modify any `## ` heading line, any `<a id="..."></a>` anchor value, any REQ-ID reference, any provenance mark (`derive-briefs` forms), any content inside a fenced code block, or any markdown link target (link text is fixable).
5. The finding names one file. The same defect in two files is two findings, each with its own `location` and `fix`. A finding that spans paths fails root's static check and redispatches the owner for a mechanical edit.

Findings that fail any of these conditions on a design-doc path must use `tag: "blocked"` or `tag: "clarify"` with `clarify_target: "system-design-expert"`. Coherence, PRD-boundary, and project-specific coherence findings on design-doc paths are **never** autofix-eligible — regardless of how mechanical the fix appears, they exercise architectural judgement and route to system-design-expert.

`python3 scripts/agent-team/handoff.py audit-autofix` (the `code-quality-gate` skill's autofix audit) re-checks part of the conditions mechanically at gate time. It checks the path, the category, the size, and that the applied text is the finding's `fix`. It fails a change that touches a `## ` heading line or a code-fence line, or that changes an anchor id, a REQ-ID or a link target. It reads the whole lines the fix sits in. Where the file does not hold the fix text exactly once, it reads the recorded text alone. Beside an open PRD fix, a Non-Goals row that differs from the last commit fails unless a `prd-entry` carries its scope override. A mis-tagged finding that breaks one of these checks fails the gate. A provenance mark and the content inside a code block are not checked there: the owning expert's audit judges them.

## Autofix on a README and a Member's Design Docs

`README.md` and, in a product workspace, a member's `README.md`, `docs/system-design.md` and `docs/adr/*.md` at the member's declared path, follow § Autofix on Design-Doc Paths. Root records the fix as a `design-doc-autofix`, and the system-design-expert audits it.

A README takes one more category, **restatement**. A README restates what the design doc or a contract file already records, such as a module's role or a contract's fields. When the change under review made such a line stale, the fix copies the recorded fact into it, under conditions 2 to 5. A restatement is the one coherence finding that is eligible, and on a README alone.

```text
contract file   the call returns fields a, b and c
README          says the call returns a and b; the fix adds c   <- restatement: the contract file records c
README          names no limit; the fix adds "at most three"    <- no restatement: no document records a limit
```

The finding quotes the line of the design doc or contract file that records the fact. A fix that states something no document records is a decision: it is `blocked`, or `clarify` with `clarify_target: "system-design-expert"`. A member's module design takes no restatement, because its statements are design content.

## Autofix on the PRD Path

The PRD path is `docs/prd.md`. Only the product-requirements-expert may make substantive edits to this file. The same protocol applies: root fixes mechanically, recording a `prd-autofix` record. The record keeps a doc-only PRD fix in the current review round — the alternative, a fresh `prd-entry`, re-enters the pipeline at design triage.

A finding may carry `tag: "autofix"` on `docs/prd.md` only when every condition in § Autofix on Design-Doc Paths holds for the PRD path. In addition, these are **never** autofix-eligible on the PRD, regardless of how mechanical the fix appears:

1. Any change to a "Done when" bullet's meaning — its conditions, outcomes, or given/when/then content.
2. Any change to requirement scope, a non-goal, an edge-case item, or lifecycle status (the narrative's active set, the `## Superseded` list). For a Non-Goals table row this is also enforced mechanically: `audit-autofix` rejects a `prd-autofix` touching a `| NG-n |` line, and Gate 1's scope-lock reads such an edit as an uncovered row change.
3. Any PRD-boundary content — mechanism moving in or out of the PRD is a boundary finding, not a style fix.

Findings that fail any condition on the PRD path must use `tag: "blocked"` or `tag: "clarify"` with `clarify_target: "product-requirements-expert"`. The gate re-checks the mechanical bounds via the same `audit-autofix` command; the product-requirements-expert judges every applied record on its next dispatch (`prd-authoring` skill § Autofix Audit).
