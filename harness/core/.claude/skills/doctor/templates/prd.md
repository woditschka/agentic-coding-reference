<!-- harness: {{HARNESS_DATE}} -->
# Product Requirements Document: {{PROJECT_NAME}}

<!-- AGENT: This PRD is narrative prose. State WHAT the system does and WHY it matters. Never HOW — mechanism (flags, exit codes, file layouts, algorithms) lives in system-design.md. Never the decision trail — alternatives and trade-offs live in adr/. -->
<!-- AGENT: Annotate each requirement inline with its [REQ-XX-NNN] tag where the prose expresses it, and give it one "Done when" acceptance bullet carrying the same tag. The prose is the intent; the tagged bullet is the bounded, testable contract. Drop an <a id="req-xx-nnn"></a> anchor at first mention so other docs deep-link to it. -->
<!-- AGENT: A requirement is active by being in the narrative — there is no per-requirement Status field. Retire one by moving it to the Superseded list; never renumber an ID. -->

## Context

<!-- A short narrative: the problem, who has it, and the outcome this product delivers. Prose, not bullets. This is the first thing every new reader — human or agent — reads, so it must stand alone. -->

## Goals

| ID | Goal | Success Metric |
|----|------|----------------|
| G-1 | | |

## Non-Goals

<!-- Declined scope with the reason it was declined; never silently dropped. A non-goal ADR records the path to each decision. The first REQ id on a row is the declined one; a later id names a successor, which stays open. -->

| ID | Non-Goal | Rationale |
|----|----------|-----------|
| NG-1 | | |

## Requirements

<!-- Narrative prose, grouped by capability area. Weave each requirement into the prose and tag it inline with [REQ-XX-NNN]. After each group, a "Done when:" list gives every requirement in that group its bounded acceptance bullet, tagged with the same ID. A capability with edge cases adds a numbered "Edge cases:" list — stable numbering that the coverage trace and reviews cite. Mechanism stays out — link to system-design.md for the how. -->

<!-- Example shape (delete once real content lands):

<a id="req-xx-nnn"></a>
The system does <capability, in plain prose> `[REQ-XX-NNN]`, and <a related capability> `[REQ-XX-MMM]`.

**Done when:**
- `[REQ-XX-NNN]` given <precondition>, when <action>, then <observable outcome>;
- `[REQ-XX-MMM]` given <precondition>, when <action>, then <observable outcome>.

**ADR:** [ADR: Title](adr/YYYY-MM-DD-title.md)  ·  **Design:** [system-design.md#section](system-design.md#section)
-->

## Superseded

<!-- Retired requirements: each ID maps to its successor (or to the reason it was withdrawn) so existing links still resolve. Keep this a list, so every retired ID stays in a list item. -->

- (none yet)

## Open Questions

<!-- Unresolved product questions. Each resolves into a requirement, a non-goal, or an ADR. -->

- (none yet)
