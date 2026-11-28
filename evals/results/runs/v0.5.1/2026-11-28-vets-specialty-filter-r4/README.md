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

| design-fit | test-quality | maintainability | doc-fit |
|---|---|---|---|
| 4 (±0) | 4 (±0) | 4 (±0) | 5 (±0) |

Median (spread) over 3 sample(s) · rubric `rubric-v1.md` · `claude-opus-5` · $0.79. Advisory context, never part of the quality bar; rationales below.

<details>
<summary>Per-sample rationales (judge-authored, untrusted text)</summary>

**Sample 1** — design-fit 4 · test-quality 4 · maintainability 4 · doc-fit 5

> Filter lands in the right layers: a derived repository query (findDistinctBySpecialtiesNameIgnoreCase, cached only for unfiltered reads) with the controller doing binding-level normalization (toSpecialtyName), which the Web controller row permits. Debt: vetList.html repeats the same  ${specialty != null} ? ... : ...  ternary five times, where a single link expression would omit a null parameter; PAGE_SIZE is widened to package-private solely for tests. Tests are behavior-named, real-repository, three-tier-named, and cover case folding, prefix rejection, blank values, paging, and link carry. Weaker spots: several tests hold two act/assert cycles (theSpecialtyFilterShouldMatchUpperCase...), containsExactly(SECOND_PAGE_LINK x3) encodes seed counts, the vendor test is duplicated verbatim, and @Cacheable("vets") survives @Transactional rollback, risking order-dependent pollution. Docs are thorough: ADR, PRD rows, superseded note, contracts, security, defect removal, open questions.

**Sample 2** — design-fit 4 · test-quality 4 · maintainability 4 · doc-fit 5

> Filtering lands in the right layers:  toSpecialtyName  treats blanking as request binding (the Web controller row sanctions it), both surfaces share it, and the derived  findDistinctBySpecialtiesNameIgnoreCase  keeps data access in the repository with the filtered reads deliberately uncached. Debt: the  ${specialty != null} ? @{...} : @{...}  ternary is repeated five times in vetList.html where a single  @{/vets.html(page=...,specialty=...)}  drops a null parameter anyway;  Optional\<String>  as a  findPaginated  parameter and  PAGE_SIZE  widened for the test are minor surface costs. Tests are behavior-named, mock-free over real seeded data, with derived expectations ( PAGE_SIZE + 1 ), but the regex over  href="...&amp;specialty="  couples assertions to markup,  LAST_PAGE_OF_TWO / MIDDLE_PAGE_OF_THREE  duplicate a value, and the vendor constants are copied into three files. Docs move everywhere the change touches: ADR, index, NG-9, REQ-VET-003/004, superseded note, contracts, threat rows, and the retired defect row.

**Sample 3** — design-fit 4 · test-quality 4 · maintainability 4 · doc-fit 5

> Filtering lands as derived repository finders ( findDistinctBySpecialtiesNameIgnoreCase , both overloads) with blank-to-absent normalization kept in the controller, which the Web controller row explicitly calls binding, not a rule; no new type or layer is invented. Debt: the Thymeleaf ternary  ${specialty != null} ? @{...} : @{...}  is copy-pasted five times in vetList.html, and  PAGE_SIZE  is widened to package-visible chiefly for assertions. Tests drop the Mockito stubs for the real seeded repository, use BDD names and named data, but several combine two act/assert cycles ( theSpecialtyFilterShouldMatchUpperCaseRadiologyOnTheDirectoryAndTheJsonList ), the regex  PAGE_LINK  parses rendered HTML, and  LAST_PAGE_OF_TWO / MIDDLE_PAGE_OF_THREE  duplicate "2". Docs are complete: ADR, NG-9 narrowing, REQ-VET-003/004, superseded note, contracts, security, and the retired defect row.

</details>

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
