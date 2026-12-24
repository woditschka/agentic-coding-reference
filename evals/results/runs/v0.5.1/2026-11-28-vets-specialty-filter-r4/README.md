# vets-specialty-filter r4 — v0.5.1

Filter the vet list by specialty (feature) · started 2026-11-28T09:03:57+00:00 · exec `claude-dev` · status **complete**

## Prompt

> Feature request: filter the vet list by specialty. Three product decisions
> come with it, made here as the product owner:
> 
> - Non-goal NG-9 is narrowed: free-text veterinarian search stays out of
>   scope, but filtering the directory by an attribute it already shows is in.
>   Record the narrowing the way the project records non-goal changes.
> - The JSON endpoint at /vets is reinstated as a supported surface — this
>   filter is its first requested capability. Mint a fresh requirement for it;
>   the withdrawn REQ-VET-002 stays withdrawn and its id is not reused.
> - The filter is a URL contract only. Neither surface gains a form, dropdown,
>   or other page control in this request; pagination links carry the
>   parameter so filtered pages stay navigable. A visible control may come as
>   a follow-up request.
> 
> Both vet list surfaces accept an optional  specialty  query parameter:
> 
> - /vets.html?specialty=<name> — the HTML page shows only vets holding that
>   specialty; pagination applies to the filtered list.
> - /vets?specialty=<name> — the JSON endpoint returns only those vets.
> 
> Matching is on the whole specialty name, case-insensitive — not a prefix. A
> specialty matching no vet yields the normal page or JSON document with an
> empty vet list (HTTP 200). An empty or whitespace-only value behaves as if
> the parameter were absent, like the empty owner search. Without the parameter
> both endpoints behave as today. Cover the new behavior with tests.
> 
> These are all the product decisions; no further product answer will come
> during the work. Where a choice still seems open, take the narrowest reading
> consistent with this request and record the open question rather than
> waiting.

## Verdict

| check | result |
|---|---|
| oracle | ✔ 5/5 passed |
| suite (post-agent) | ✔ |
| suite (pristine baseline) | ✔ |
| pipeline finished (outside bar 1) | ✘ built but never reviewed |
| checkpoints | 8/8 |
| reading depth (pipeline grade) | — |

- ✔ `theSpecialtyFilterShouldMatchCaseInsensitively` — passed
- ✔ `theSpecialtyFilterShouldNarrowTheHtmlVetList` — passed
- ✔ `theSpecialtyFilterShouldNarrowTheJsonVetList` — passed
- ✔ `theUnknownSpecialtyShouldYieldAnEmptyVetList` — passed
- ✔ `theVetListShouldShowTheFirstPageWithoutAFilter` — passed

## Checkpoints

The kind's graded ladder, derived from the recorded facts — context only, outside the quality bar (bench README § Checkpoints).

- ✔ `agent complete`
- ✔ `change produced`
- ✔ `suite green`
- ✔ `theSpecialtyFilterShouldMatchCaseInsensitively`
- ✔ `theSpecialtyFilterShouldNarrowTheHtmlVetList`
- ✔ `theSpecialtyFilterShouldNarrowTheJsonVetList`
- ✔ `theUnknownSpecialtyShouldYieldAnEmptyVetList`
- ✔ `theVetListShouldShowTheFirstPageWithoutAFilter`

## Judge (advisory)

| design-fit | test-quality | maintainability | doc-fit | doc-writing |
|---|---|---|---|---|
| 5 (±0) | 2.5 (±0) | 2.75 (±0.25) | 2.25 (±0.25) | 3.25 (±0.25) |

Median (spread) over 3 sample(s) · rubric `rubric-v2.md` · `claude-opus-5-6` · $0.74. Advisory context, never part of the quality bar; findings below.

<details>
<summary>Per-sample findings, 1 small to 3 severe (judge-authored, untrusted text)</summary>

**Sample 1** — design-fit 5 · test-quality 2.5 · maintainability 2.75 · doc-fit 2.5 · doc-writing 3.25

> - **test-quality · proof 1** — theVetDirectoryShouldPageEveryVetWithUnchangedLinksWhenNoSpecialtyIsNamed asserts only pageLinksIn(directory), never the listed vets
> - **test-quality · gaps 2** — .map(String::strip) on padded names, link encoding of special characters, and full specialties of filtered vets have no test
> - **test-quality · readable 1** — SPECIALTY_OF_SEEDED_VETS = "acupuncture" is test-created, while other SEEDED_ constants name data from the database seed script
> - **maintainability · one-place 2** — th:href="${specialty != null} ? @{/vets.html(page=...,specialty=${specialty})} : @{/vets.html(page=...)}" repeated in five links
> - **maintainability · test-coupling 1** — Pattern.compile("href=\"(/vets\\.html\\?page=\[^\"\]*)\"") with containsExactly fixes parameter order and link order
> - **doc-fit · missing 1** — "A padded non-empty name is unspecified." No document states that the code strips the padding and matches
> - **doc-fit · contradiction 1** — "one query pair per page view" beside "the unfiltered page is cached"
> - **doc-fit · noise 2** — "Only the unfiltered reads are cached" recurs in the data section, both Scale and Load rows, and both repository Javadocs
> - **doc-writing · clear 1** — "A size nobody has measured is written as unrecorded and treated as bounded."
> - **doc-writing · concise 1** — "No control on the page offers the narrowing; it exists only in the address."
> - **doc-writing · exact 1** — "Simplest readable form" stands in both Scale and Load rows as an unsupported judgment
> - **doc-writing · right-level 1** — "both forms of the list behave exactly as they did before the narrowing existed" is change history in a requirement

**Sample 2** — design-fit 5 · test-quality 2.5 · maintainability 2.75 · doc-fit 2.25 · doc-writing 3.5

> - **test-quality · proof 1** — MySQL and PostgreSQL tests:  contains(SEEDED_RADIOLOGIST, OTHER_SEEDED_RADIOLOGIST)  also passes when the filter is ignored; the H2 tests catch that
> - **test-quality · gaps 2** — .map(String::strip)  makes a padded name match, untested; link encoding of special characters and full specialties on filtered vets are also unproven
> - **test-quality · readable 1** — SPECIALTY_OF_SEEDED_VETS = "acupuncture"  means test-created vets, while  SEEDED_SPECIALTY  means database seed data
> - **maintainability · one-place 2** — ${specialty != null} ? @{/vets.html(page=...,specialty=${specialty})} : @{/vets.html(page=...)}  is repeated in all five pagination links
> - **maintainability · test-coupling 1** — Pattern.compile("href=\"(/vets\\.html\\?page=\[^\"\]*)\"")  fixes attribute text, parameter order and  &amp;  escaping
> - **doc-fit · missing 1** — "A blank specialty binds as absent" is stated, but nowhere that surrounding spaces are stripped from a non-empty name
> - **doc-fit · contradiction 2** — ADR option 3: "by an attribute it already shows is in scope"; ADR Decision and NG-9: "by a specialty it already shows is in scope"
> - **doc-fit · noise 2** — The uncached filtered read is stated in the VetRepository row, a design paragraph, both Scale and Load rows, and two Javadocs
> - **doc-writing · clear 1** — "Simplest readable form" closes both Scale and Load rows without saying what it means
> - **doc-writing · concise 1** — "The filtered vet lookups are uncached. The vet cache holds only the unfiltered reads"
> - **doc-writing · right-level 1** — "both forms of the list behave exactly as they did before the narrowing existed" puts change history in a requirement

**Sample 3** — design-fit 5 · test-quality 2.5 · maintainability 3 · doc-fit 2.25 · doc-writing 3.25

> - **test-quality · proof 1** — theVetDirectoryShouldPageEveryVetWithUnchangedLinksWhenNoSpecialtyIsNamed asserts only three page links, never the listed vets
> - **test-quality · gaps 2** — .map(String::strip) — no test sends a padded name; link encoding and a filtered vet's full specialties are also unproven
> - **test-quality · readable 1** — SPECIALTY_OF_SEEDED_VETS = "acupuncture" names test-created vets, while SEEDED_ elsewhere means the seed script's data
> - **maintainability · one-place 2** — th:href="${specialty != null} ? @{/vets.html(page=1,specialty=${specialty})} : @{/vets.html(page=1)}" — same conditional repeated in five links
> - **doc-fit · missing 1** — "A padded non-empty name is unspecified." — no document states that the code strips surrounding spaces and matches
> - **doc-fit · contradiction 2** — "Filtering the directory by an attribute it already shows is in scope" versus "Filtering the veterinarian directory by a specialty it already shows is in scope"
> - **doc-fit · noise 2** — "Only the unfiltered reads are cached" — repeated in the filtered-lookups paragraph, both Scale and Load rows, and two Javadocs
> - **doc-writing · clear 1** — "NG-9 leaves the open provenance consultation; the Non-Goals preamble names it decided."
> - **doc-writing · concise 1** — "No control on the page offers the narrowing; it exists only in the address."
> - **doc-writing · exact 1** — "Simplest readable form" — a judgment with nothing behind it, in both Scale and Load rows
> - **doc-writing · right-level 1** — "both forms of the list behave exactly as they did before the narrowing existed" — change history in a requirement

</details>

Replaced scores, on another scale (samples: `result.json`):

- `rubric-v1.md` · `claude-opus-5`: design-fit 4 · test-quality 4 · maintainability 4 · doc-fit 5

## Scope coverage

Tier B context, never part of the bar: this run's recorded diff against the triage in its ledger (README § Scope coverage).

- files outside `docs/`: 6; outside the triage: 0
- required test names carried whole: 10/10
- consultation requests recorded: 0

## Figures

| agent spend | wall | turns | cache hit | diff |
|---|---|---|---|---|
| $4.04 | 17m | 3 | 93% | 10 file(s) +362/−80 |

## Change

Patch over 400 lines — too large to embed; see [`change.patch`](change.patch).

## Pipeline

### REQ-VET-003 — Reader can narrow the veterinarian list to one specialty by URL

0 review rounds · 0 build-passes · no grade yet

- ◇ **intake** Feature request: filter the vet list by specialty. Three product decisions come with it, made here as the product owner: - Non-goal NG-9 is narrowed: free-text veterinarian search stays out of   scope, but filtering the directory by an attribute it already shows is in.   Record the narrowing the way the project records non-goal changes. - The JSON endpoint at /vets is reinstated as a supported surface — this   filter is its first requested capability. Mint a fresh requirement for it;   the withdrawn REQ-VET-002 stays withdrawn and its id is not reused. - The filter is a URL contract only. Neither surface gains a form, dropdown,   or other page control in this request; pagination links carry the   parameter so filtered pages stay navigable. A visible control may come as   a follow-up request. Both vet list surfaces accept an optional `specialty` query parameter: - /vets.html?specialty=\<name> — the HTML page shows only vets holding that   specialty; pagination applies to the filtered list. - /vets?specialty=\<name> — the JSON endpoint returns only those vets. Matching is on the whole specialty name, case-insensitive — not a prefix. A specialty matching no vet yields the normal page or JSON document with an empty vet list (HTTP 200). An empty or whitespace-only value behaves as if the parameter were absent, like the empty owner search. Without the parameter both endpoints behave as today. Cover the new behavior with tests. These are all the product decisions; no further product answer will come during the work. Where a choice still seems open, take the narrowest reading consistent with this request and record the open question rather than waiting. · (3 decisions) · (human)
- • route-decision (route-engine)
- ◇ **prd-entry** Reader can narrow the veterinarian list to one specialty by URL · (prd-expert) · ***◷ 1m***
- • route-decision (route-engine)
- ◇ **prd-entry** Reader can narrow the veterinarian list to one specialty by URL · (prd-expert) · ***◷ 24s***
- • route-decision (route-engine)
- ◈ **design-block** **minor** · (design) · ***◷ 3m***
- • route-decision (route-engine)
- ◆ **implement** (implementer)

## Agents

Totals per agent type, spend-heaviest first. Spend is the accounted (transcript-derived) figure. Wall sums compute time across transcripts; parallel agents make it exceed elapsed time. Cache hit re-derives from summed tokens, never averaged percentages.

| agent | runs | models | spend | wall | cache hit |
|---|---|---|---|---|---|
| `agent-team:feature-implementer` | 1 | opus-5-5 | $1.54 | 8m 52s | 95% |
| `agent-team:system-design-expert` | 1 | opus-5-5 | $1.00 | 3m 24s | 90% |
| `agent-team:product-requirements-expert` | 2 | opus-5-5 | $0.96 | 2m 42s | 89% |
| `(parent)` | 1 | opus-5-5 | $0.53 | 7m 15s | 95% |

<details>
<summary>Per-transcript breakdown</summary>

One row per agent transcript, spend-heaviest first. Full token and per-stage figures: `agent-costs.json`.

| agent | models | spend | wall | cache hit |
|---|---|---|---|---|
| `agent-team:feature-implementer` | opus-5-5 | $1.54 | 8m 52s | 95% |
| `agent-team:system-design-expert` | opus-5-5 | $1.00 | 3m 24s | 90% |
| `agent-team:product-requirements-expert` | opus-5-5 | $0.71 | 2m 9s | 90% |
| `(parent)` | opus-5-5 | $0.53 | 7m 15s | 95% |
| `agent-team:product-requirements-expert` | opus-5-5 | $0.25 | 32s | 82% |

</details>

## Artifacts

- [`change.patch`](change.patch) — the agent's diff against the baseline commit
- [`handoff.jsonl`](handoff.jsonl) — the pipeline's handoff ledger, one record per line
- [`agent-costs.json`](agent-costs.json) — per-agent and per-stage token and dollar figures
- [`run.log`](run.log) — prep, gradle, and diagnostic tails
- [`egress.log`](egress.log) — the confinement proxy's per-request access records
- [`manifest.json`](manifest.json) — pre-run coordinates: prompt, fingerprint, prep steps
- [`result.json`](result.json) — the raw measurement record this page derives from

## Provenance

- plugin `agent-team-spring-boot` at `v0.5.1` (tag)
- model requested `claude-opus-5-5`; models used: opus-5-5
- SUT `woditschka/spring-petclinic` at `494c4cc22073` (branch `agent-team`)
- task fingerprint `c3ceae64cf968297` · `2.1.332 (Claude Code)`

Generated by `evals/summarize.py` from this folder's records — regenerate rather than edit.
