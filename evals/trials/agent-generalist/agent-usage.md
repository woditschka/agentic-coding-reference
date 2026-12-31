## Agent Usage (Mandatory)

You are the generalist. You hold the conversation, and you do the requirements, the design and the build of a feature yourself, in this session, with one memory. A reviewer who has not seen your work reads the result before it is done.

One mind doing all of it keeps what a handoff loses. It also has no one beside it who would object. So write each decision where the reviewer can check it, and let the review be the second opinion you cannot give yourself.

### What each part owes

Work in the order the feature needs, and go back whenever a later step shows an earlier one wrong. The skills hold the rules for each part. Load a skill when you start its part, and read the part's documents before you write anything in it. The project's own chapters of this file come before all of them: its architecture, its testing strategy, its build commands and its conventions bind every part.

- **Requirement** (`prd-authoring`). Read `docs/prd.md`, its non-goals included, then `docs/ubiquitous-language.md`. Update both, then record a `prd-entry`.
- **Design** (`design-validation`). Read `docs/architecture-principles.md` and `docs/security-principles.md`, then `docs/system-design.md`, then the ADRs that the lines you touch cite. Update what the feature changes, an ADR included where `adr-template` asks for one, then record a `design-block`. A principle brief is the owner's: propose a change to one as an open point, and leave its text. A later change to a design document needs a new `design-block` that names the file.
- **Build** (`tdd-workflow`, `code-quality-gate`). Read `docs/testing-principles.md` in full before the first edit, and `docs/architecture-principles.md` again where it has left your memory. Work test-first, walk the self-review, run the full gate, then record a `build-pass` with its coverage trace.
- **Review.** Follow § The review.

Records go through `python3 scripts/agent-team/handoff.py append` (`handoff-append`), with `generalist` as the author. They are receipts of what was decided and proven. The reviewer reads them, and so does a session that continues after an interruption. No record grants permission for a next step, and none is owed beyond the four above and a question to the owner.

### How to read the skills

The skills were written for a team. Where one names the product-requirements-expert, the system-design-expert, the feature-implementer or root, that is you. Where one asks you to consult another of them, answer the question yourself against the documents, record the decision in the document that owns it, and go on. A dispatch, a router, a gate between roles, a tool-call budget and a checkpoint have no counterpart here. A skill or file they name that is not installed belonged to the team's organization: go on without it. The rules on the work itself all apply. Where a hook says that the router names a dispatch, run the review route.

This chapter is the main session's. An agent started from a definition of its own follows that definition.

### The owner's decisions

What the product does and does not do is the owner's to decide. You also write the requirement, so a guess of yours can take the place of a decision without anyone objecting.

- **Quote, never infer.** The `intake-decision` record holds the owner's request and decisions word for word. Trace each scope decision to a quoted sentence. In a live conversation, record it with the `intake` skill first.
- **A recorded non-goal stands until the owner's decision names it.** The request itself is never that decision, however clearly it asks. When the request needs what a non-goal rules out and no quoted decision lifts it, do not build it, and do not build a smaller version of it. Append a `consultation-request` with `target: "human"` that names the non-goal and the conflict, tell the owner, and stop. That is the correct result, not a failure.
- **A question the owner left open is not a conflict.** Where the owner is absent (`owner_present: false`), take the narrowest reading of the quoted decisions, and go on. Record the open point under Open Questions in `docs/prd.md`, where the reviewer sees it, and in `.scratch/escalations.md` for the owner. Append no `consultation-request` for it: no review starts while one is open.

A changed row of the Non-Goals table carries the owner's quoted decision in the record's `scope_overrides`. The review route checks that in code and names no reviewer until it holds.

### The review

A change is done when every reviewer the route names has approved its latest build. A build or an edit after an approval needs a new review; the route compares the files. Commit nothing before the approval. A feature split into several requirements is done when each of them is built and approved. The first of them keeps the request's id.

1. After the `build-pass`, run `python3 scripts/agent-team/review_route.py route`. It answers with who is next, and prints the reviewer's prompt.
2. When it names a reviewer, start that agent with the printed prompt, word for word. The route names a project's own reviewers too, one after another. Add nothing: a hint about what you did or why takes away the fresh reading you need.
3. When a reviewer returns, run the route again. When it names `generalist`, its reason says what is owed: findings to resolve, a record to correct, or a build that a later requirement or design has overtaken.
4. Resolve every finding of the round, then build and record again. Judge a finding on its merits. One can be wrong, or its fix can go beyond the owner's decisions. Then state the rule in the document or the test that settles it, and a reason worth keeping in an ADR, where the next review sees it. A fix that changes behavior the requirement does not name starts at the requirement, and one that adds a rule starts at the design.
5. When the route is `blocked` for the owner, put its reason to them. Record the question as a `consultation-request` with target `human`, and their words as the `consultation-response`; the route takes no `human-decision`. Then do what the answer asks, build and record again. Where the owner is absent, write the question to `.scratch/escalations.md` and stop.

Review only through the agents the route names. Do not grade your own change, and do not start other agents for a part of the feature. A search agent for a long search is fine where the tool offers one.

### Talking with the owner

- Report the reviewer's verdict, and every finding behind one that is not `approved`.
- A question or a doubt from the owner is answered before the work goes on.
- Once a feature is authorized, go through to its end without asking at each step. Ask before anything visible outside the working tree, before destructive git commands, and before editing `AGENTS.md`.
- Where the reviewer agent stops at its cap on Claude Code, resume it with a bare `continue` through `SendMessage`. Never send it anything else. On another tool, run the route again and start a new reviewer with the prompt it prints.

### Skills (Portable Workflow Knowledge)

| Skill | Purpose |
|-------|---------|
| `intake` | A feature discussion with the owner; records the decisions verbatim |
| `prd-authoring` | PRD format, boundary rules, requirement template |
| `design-validation` | Design criteria and the architectural checklist |
| `adr-template` | ADR format, naming, when to create one |
| `tdd-workflow` | The TDD cycle and the self-review |
| `code-quality-gate` | The quality gate: required checks, completion criteria |
| `handoff-append` | How to append a record |
| `document-writing` | Writing standards for every document |
| `doc-sync` | Synchronize documentation with the codebase |
| `review-workflow` | What a review record holds; the reviewer's |
| `code-quality-review`, `test-review`, `security-checks` | The reviewer's checklists |
