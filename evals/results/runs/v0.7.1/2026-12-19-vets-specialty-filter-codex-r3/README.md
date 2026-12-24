# vets-specialty-filter r3 on Codex CLI — v0.7.1

Filter the vet list by specialty (feature) · started 2026-12-19T04:06:43+00:00 · exec `codex-dev` · status **complete** · outcome **finished** · router `feature-complete` · last decision `feature-complete`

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
| suite (pristine baseline) | ? |
| pipeline finished (bar 2) | ✔ |
| checkpoints | 8/8 |
| reading depth (pipeline grade) | skim |

The pipeline grade estimates how much human review the change deserves before merge — advisory context from the harness's change grader (read from the ledger's `grader-verdict` record), never part of the bar.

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
| 3 (±1) | 3.5 (±0.5) | 3.5 (±0.25) | 3.75 (±0) | 4 (±0) |

Median (spread) over 3 sample(s) · rubric `rubric-v2.md` · `claude-opus-5-6` · $0.60. Advisory context, never part of the quality bar; findings below.

<details>
<summary>Per-sample findings, 1 small to 3 severe (judge-authored, untrusted text)</summary>

**Sample 1** — design-fit 3.75 · test-quality 3.5 · maintainability 3.5 · doc-fit 3.75 · doc-writing 4

> - **design-fit · placement 1** — matches.stream().skip(pageable.getOffset()).limit(pageSize).toList() in VetController.findPaginated
> - **design-fit · model 1** — return specialty.isBlank() ? null : specialty; the null is then checked in findPaginated, showResourcesVetList and the template
> - **test-quality · proof 1** — theFilteredAndUnfilteredHtmlDirectoryShouldLeaveFilteringToTheUrl only asserts doesNotContain("name=\"specialty\""); filter links or a differently named control would pass
> - **test-quality · gaps 1** — th:unless="${hasPrevious}" and th:unless="${hasNext}": no test checks suppressed links on the first or last page
> - **test-quality · readable 1** — var unfilteredCount = MATCHES + 2L; the 2 is unexplained, and lastPage = "3" relies on an unstated page size
> - **maintainability · surprise 1** — pageUrl=${specialty == null} ? @{/vets.html} + '?page=' : @{/vets.html(specialty=${specialty})} + '&amp;page='
> - **maintainability · test-coupling 1** — Pattern.compile("href=\"(/vets\[.\]html\[?\]\[^\"\]+)\"") matches rendered markup as text
> - **maintainability · test-weight 1** — Case-insensitivity is proven by "SURGERY,true", then again by uppercaseSpecialty over JSON and mixedCaseSpecialty over HTML
> - **doc-fit · missing 1** — Test row "' surgery ',false" fixes that surrounding whitespace is not trimmed; no document states this choice or records it as an open question
> - **doc-fit · noise 1** — "permits filtering by displayed attributes" stands in the PRD blockquote, the NG-9 row and the ADR decision
> - **doc-writing · clear 1** — "Readers can share a filtered URL across visits to the directory."

**Sample 2** — design-fit 2.75 · test-quality 3 · maintainability 3.5 · doc-fit 3.75 · doc-writing 4

> - **design-fit · placement 1** — var content = matches.stream().skip(pageable.getOffset()).limit(pageSize).toList(); in VetController
> - **design-fit · model 2** — return specialty.isBlank() ? null : specialty; null then checked in findPaginated, showResourcesVetList and vetList.html
> - **test-quality · gaps 2** — hasPrevious=${currentPage > 1}, hasNext=${currentPage \< totalPages}: links are asserted only on middle page 2, never at first or last page
> - **maintainability · one-place 1** — if (specialty == null) return findAll(pageable); and specialtyFilter == null ? this.vetRepository.findAll() : findVetsBySpecialty(specialtyFilter)
> - **maintainability · surprise 1** — th:with pageUrl=${specialty == null} ? @{/vets.html} + '?page=' : @{/vets.html(specialty=${specialty})} + '&amp;page='
> - **maintainability · test-weight 1** — uppercaseSpecialty = "RADIOLOGY" and mixedCaseSpecialty = "Radiology" prove again the case rule VetSpecialtyTests covers
> - **doc-fit · missing 1** — "' surgery ',false": no document states that padded values do not match, and no open question records it
> - **doc-fit · noise 1** — "permits filtering by displayed attributes" stands in the PRD blockquote, the NG-9 row and the ADR decision
> - **doc-writing · clear 1** — Keep free-text veterinarian search outside scope because matching a known specialty needs only its name.

**Sample 3** — design-fit 3 · test-quality 3.5 · maintainability 3.25 · doc-fit 3.75 · doc-writing 4

> - **design-fit · model 2** — return specialty.isBlank() ? null : specialty; then null checks in findPaginated, showResourcesVetList and the template
> - **test-quality · proof 1** — LeaveFilteringToTheUrl asserts only doesNotContain("name=\"specialty\""); a control of another form or name passes
> - **test-quality · gaps 1** — hasPrevious=${currentPage > 1}, hasNext=${currentPage \< totalPages}: no test asserts disabled links on first or last page
> - **test-quality · readable 1** — var lastPage = "3"; depends on a page size of 5 that the test never states
> - **maintainability · one-place 1** — if (specialty == null) return findAll(pageable) and specialtyFilter == null ? findAll() : findVetsBySpecialty(...) repeat the no-filter decision
> - **maintainability · surprise 1** — th:with="pageUrl=${specialty == null} ? @{/vets.html} + '?page=' : @{/vets.html(specialty=${specialty})} + '&amp;page='"
> - **maintainability · test-coupling 1** — Pattern.compile("href=\"(/vets\[.\]html\[?\]\[^\"\]+)\"") matches rendered markup as text
> - **maintainability · test-weight 1** — Case-insensitivity proven in VetSpecialtyTests, again with uppercaseSpecialty and mixedCaseSpecialty at web level
> - **doc-fit · missing 1** — Test decides "' surgery ',false", but no document states that padded values do not match, nor records it as an open question
> - **doc-fit · noise 1** — "permits filtering by displayed attributes" stands in the PRD note, the NG-9 row and the ADR decision
> - **doc-writing · clear 1** — "Readers can share a filtered URL across visits to the directory."

</details>

Replaced scores, on another scale (samples: `result.json`):

- `rubric-v1.md` · `claude-opus-5-5`: design-fit 4 · test-quality 4 · maintainability 4 · doc-fit 5

## Scope coverage

Tier B context, never part of the bar: this run's recorded diff against the triage in its ledger (README § Scope coverage).

- files outside `docs/`: 4; outside the triage: 0
- required test names carried whole: 0/0
- consultation requests recorded: 0

## Figures

| agent spend | wall | turns | cache hit | diff |
|---|---|---|---|---|
| $6.26 | 14m | ? | ? | 8 file(s) +332/−84 |

Spend basis: the run's tokens at the provider's API list prices, summed over the root session and its agents; no bill

## Change

Patch over 400 lines — too large to embed; see [`change.patch`](change.patch).

## Pipeline

### REQ-VET-003 — Readers can filter the veterinarian directory by specialty

2 review rounds · 2 build-passes · grade **SKIM**

| reviewer | R1 | R2 |
| --- | --- | --- |
| **code-quality** | ✎ (1) | **✔** |
| **test** | ✎ (4) | **✔** |
| **security** | **✔** | **✔** |
| **doc** | **✔** | **✔** |

- ◇ **intake** Feature request: filter the vet list by specialty. Three product decisions come with it, made here as the product owner: - Non-goal NG-9 is narrowed: free-text veterinarian search stays out of   scope, but filtering the directory by an attribute it already shows is in.   Record the narrowing the way the project records non-goal changes. - The JSON endpoint at /vets is reinstated as a supported surface — this   filter is its first requested capability. Mint a fresh requirement for it;   the withdrawn REQ-VET-002 stays withdrawn and its id is not reused. - The filter is a URL contract only. Neither surface gains a form, dropdown,   or other page control in this request; pagination links carry the   parameter so filtered pages stay navigable. A visible control may come as   a follow-up request. Both vet list surfaces accept an optional `specialty` query parameter: - /vets.html?specialty=\<name> — the HTML page shows only vets holding that   specialty; pagination applies to the filtered list. - /vets?specialty=\<name> — the JSON endpoint returns only those vets. Matching is on the whole specialty name, case-insensitive — not a prefix. A specialty matching no vet yields the normal page or JSON document with an empty vet list (HTTP 200). An empty or whitespace-only value behaves as if the parameter were absent, like the empty owner search. Without the parameter both endpoints behave as today. Cover the new behavior with tests. These are all the product decisions; no further product answer will come during the work. Where a choice still seems open, take the narrowest reading consistent with this request and record the open question rather than waiting. · (3 decisions) · (human)
- • route-decision (route-engine)
- ◇ **prd-entry** Readers can filter the veterinarian directory by specialty · (prd-expert) · ***◷ 43s***
- • route-decision (route-engine)
- ◈ **design-block** **minor** · (design) · ***◷ 35s***
- • route-decision (route-engine)
- ◆ **implement** (implementer) · ***◷ 6m***
  - ▲ **build ✓ clean** · conventions-map · check-dependencies · check-format · lint · test · build · handoff-log · autofix-audit · contracts-sync
- • review-plan (review-plan-engine)
- • route-decision (route-engine)
- ✔ **review security** · **approved** · ***◷ 23s***
- ✎ **review code-quality** · **changes_requested** · (1 finding) · ***◷ 34s***
  - [autofix] `VetController.java:65` The request rule for whether a specialty filter is active is implemented independently at VetController.java:65 ('if (specialty.isBlank())'), VetController.java:75 ('return specialty.isBlank() ? vets :'), and vetList.html:26 ('pageUrl=${specialty.isBlank()} ?'). HTML evaluates the same rule again on its filtered path, and a later change to request normalization could make navigation disagree with the displayed list.
    - fix: Normalize a blank specialty to an absent value through one shared controller helper at request binding. Dispatch to the existing repository overloads for absence and use a shared matching-only helper for a present name. Pass the normalized value to the template so pagination only checks for presence and does not apply its own blank policy.
- ✔ **review doc** · **approved** · ***◷ 38s***
- ✎ **review test** · **changes_requested** · (4 findings) · ***◷ 44s***
  - [autofix] `VetControllerTests.java:80` The repository fixture has one vet with no specialties and gives every other vet both radiology and surgery. The coverage-map tests for criterion 1 would pass if the controller accepted every specialist whenever the requested specialty exists anywhere in the directory.
    - fix: Add a vet with a different specialty and no radiology or surgery to the fixture. The existing JSON list and filtered HTML count should still include only the matches. Update the unfiltered expectations to include both the generalist and the different specialist.
  - [autofix] `VetControllerTests.java:219` The expected link fixes the query parameter order. A valid link with page before specialty would fail even though it preserves the decoded specialty and navigates to the correct page.
    - fix: Decode the rendered link attributes, then compare the parsed specialty and page parameters without imposing their serialization order. Keep the special-character fixture and the assertion covering every pagination link.
  - [autofix] `VetControllerTests.java:209` Criterion 6 applies to every HTML directory URL, but the only test checks a filtered request without asserting successful rendering. A filter form that appears only on first arrival would pass.
    - fix: Assert successful rendering on the filtered request and check the same absence of a specialty control on the unfiltered HTML response. Keep the assertions scoped to specialty controls so an unrelated form or select would not break the test.
  - [autofix] `VetControllerTests.java:158` The unfiltered JSON test replaced the preexisting vet ID assertion with a last-name assertion. Removing IDs from the JSON response now passes this suite, despite criterion 5 preserving the unfiltered response.
    - fix: Give a fixture vet a meaningful ID and retain an assertion on that ID in the existing unfiltered JSON test.
- • route-decision (route-engine)
- ↻ **implement** (implementer) ← code-quality, test · (5 findings) · ***◷ 2m***
  - ▲ **build ✓ clean** · conventions-map · check-dependencies · check-format · lint · test · build · handoff-log · autofix-audit · contracts-sync
- • review-plan (review-plan-engine)
- • route-decision (route-engine)
- ✔ **review doc** · **approved** · ***◷ 21s***
- ✔ **review code-quality** · **approved** · ***◷ 28s***
- ✔ **review test** · **approved** · ***◷ 25s***
- ✔ **review security** · **approved** · ***◷ 19s***
- • route-decision (route-engine)
- ◆ **grade SKIM** · filter the vet directory by specialty
  - blast_radius — **skim** — Runtime changes stay within Vet, its controller and the directory template. The repository and cache are unchanged.
  - semantic_surprise — **skim** — Both routes treat blank values as absent and preserve spaces in nonblank names. HTML pages the matches while JSON returns them all.
  - test_adequacy — **skim** — Tests distinguish a nonmatching specialist from a generalist, reject prefixes, check JSON IDs and decode every pagination link for a specialty containing an ampersand.
  - reviewer_hedging — **skim** — All four reviewers approved without outstanding findings after checking the revised tests and the shared blank handling at VetController.java line 78.
  - scope_deviation — **skim** — The ADR narrows NG-9 as requested, REQ-VET-002 stays withdrawn and neither route gains a control.
  - why — A quick read of the shared filter and pagination links should suffice. Each filtered request scans the cached directory, consistent with the documented assumption that the directory stays small. Unfiltered requests retain their existing repository calls.
- • route-decision (route-engine)

<details>
<summary>What the reviewers approved (from <code>handoff.jsonl</code>)</summary>

**security-reviewer**

- VetController.java:74 calls  var vets = this.vetRepository.findAll();  before Vet.java:67 compares  name.equalsIgnoreCase(specialty.getName()) . The filter runs on directory entries in memory, keeping user input separate from the query and its cache key.
- vetList.html:26 uses  @{/vets.html(specialty=${specialty})}  to encode the query value on a fixed local path. VetController.java:69 uses  skip(pageable.getOffset()).limit(pageSize)  to bound the selected page.
- ./gradlew dependencies resolved org.springframework.boot:spring-boot:4.2.1 and tools.jackson.core:jackson-databind:3.1.9. The scan-vulnerabilities verb is unbound, so no NVD match ran.

**code-quality-reviewer**

- Vet owns the specialty predicate at Vet.java:66 ('boolean hasSpecialty(String name)'). That places an individual candidate decision on its owning domain object, as specified by docs/architecture-principles.md:143 ('A decision about domain state: a merge rule, how an action applies, a predicate over candidates').
- The controller owns request-level blank handling. That is transport normalization under docs/architecture-principles.md:86 ('Normalizing a request parameter to its permitted range or shape is binding, not a business rule'). The finding concerns duplication within that boundary.
- VetController.findPaginated sequences the directory selection before adapting it into the HTML page, while showResourcesVetList retains the Vets response wrapper. This matches docs/system-design.md:104 ('Applies the same specialty filter before HTML pagination or full JSON serialization').
- The scan and page slice fit docs/system-design.md:126 ('Unrecorded, treated as bounded' and 'Each filtered request scans the cached directory and collects matches in directory order').
- The names Vet and specialty follow docs/ubiquitous-language.md:51 ('Vet is the accepted short form' as established by the Veterinarian entry) and docs/ubiquitous-language.md:53 ('A named field of veterinary practice that a Veterinarian holds').
- The formatter check passed, and the conventions map listed no added comment blocks.

**doc-reviewer**

- docs/prd.md:47,125,186 record the authorized NG-9 change and the two URL surfaces under a fresh anchored requirement while retaining the withdrawal of REQ-VET-002.
- docs/prd.md:131–146 gives observable criteria and resolves the design and ADR references. The criteria cover whole-name matching, blank values, empty responses, pagination and URL-only filtering.
- docs/adr/2026-12-19-non-goal-veterinarian-search.md:5–30 records the options, decision, consequences and non-goal mapping. docs/adr/README.md:75 indexes the accepted decision.
- docs/system-design.md:100–105 maps the participating contracts to REQ-VET-003. The bounded-directory row at line 126 and the security description at line 184 match the repository access and pagination template. The current defect list no longer treats the supported route as unrequested.

**test-reviewer**

- scripts/agent-team/build-tool.sh test exited zero with tasks up to date. The result XML reports 14 vet controller and 3 specialty unit invocations without failures or skips. The vet JaCoCo package total reports 0 missed out of 40 lines.
- The conventions-map walk covered six construction rows and 31 literal-bearing rows in VetControllerTests.java. The entity construction rows use named helpers and the repository row is the hand-written boundary double. MockMvc drives real request binding and view rendering.
- The coverage map's prefix and case examples run without Spring in the VetSpecialtyTests decision table. Web tests check the composition, including the JSON wrapper, both empty results, blank binding and the HTML page after filtering.

**doc-reviewer**

- docs/prd.md:125 anchors REQ-VET-003 and lines 132–137 specify observable behavior for both URLs. The revised blank-value normalization and pagination preserve those criteria.
- docs/prd.md:47,186 preserves the free-text exclusion and the withdrawn REQ-VET-002 entry. The accepted NG-9 decision is linked in the PRD and the ADR index.
- docs/system-design.md:100–105 maps the participating contracts to REQ-VET-003. The design statements at lines 126 and 184 still match the revised controller's cache access and the template's encoded links.
- docs/adr/2026-12-19-non-goal-veterinarian-search.md:23–30 maps the decision to NG-9 and links to the PRD Non-Goals heading and REQ-VET-003 anchor.

**code-quality-reviewer**

- The fix moves no business rule. The controller centralizes request normalization at VetController.java:78 with 'return specialty.isBlank() ? null : specialty', consistent with the Web controller row at docs/architecture-principles.md:86 ('Normalizing a request parameter to its permitted range or shape is binding'). VetController.java:47 and :83 both call 'normalizeSpecialty(specialty)' and vetList.html:26 selects the link from 'specialty == null'.
- VetController.java:74 applies 'filter(vet -> vet.hasSpecialty(specialty))' and leaves the candidate decision with Vet, whose Vet.java:66 declares 'boolean hasSpecialty(String name)'. This follows the domain object rule for a predicate over candidates at docs/architecture-principles.md:143.
- VetController.java:68 selects 'findVetsBySpecialty(specialty)' before building the page and VetController.java:86 selects the same method for a filtered JSON request. The bounded scan fits docs/system-design.md:126 ('Each filtered request scans the cached directory and collects matches in directory order').
- The format check passed. The conventions map listed only test constructions and literals, with three changed code files producing no rows.

**test-reviewer**

- The test verb passed with Gradle tasks up to date. The result XML reports 15 controller and three specialty unit invocations without failures or skips.
- VetControllerTests.java:87 and :121 give the directory a dermatologist with neither matching specialty. The JSON names assertion at :148 and HTML count and content assertions at :187-190 distinguish per-vet matching from accepting every specialist.
- VetControllerTests.java:246-253 parses the rendered links, verifies each decoded specialty and checks the expected destination multiset independently of parameter order. The ampersand in the fixture exercises escaping through both HTML and URL parsing.
- VetControllerTests.java:228-232 checks both filtered and unfiltered HTML responses for successful rendering and absence of a named specialty control. The unfiltered JSON cases restore the ID contract at :174.
- The convention map lists five construction rows and 32 literal-bearing lines. The entity rows use named helpers, while the repository is a hand-written boundary double. MockMvc drives real request binding and view rendering. The coverage trace at build-pass line 23 maps all six criteria and three edge cases to the changed suite.

**security-reviewer**

- VetController.java:78 uses 'return specialty.isBlank() ? null : specialty;' for both routes. VetController.java:74 uses 'return this.vetRepository.findAll().stream().filter(vet -> vet.hasSpecialty(specialty)).toList();' to keep the request value outside the repository query and its cache key.
- vetList.html:26 keeps the local destination fixed and encodes the specialty in '@{/vets.html(specialty=${specialty})}' before the page suffix is added.
- ./gradlew dependencies resolved Spring Boot 4.2.1 and Jackson databind 3.1.9. The scan-vulnerabilities verb is unbound, so no NVD match ran.

</details>

## Where the time went

Seconds per agent role, in the order the roles first started. **Model** is the time from the latest input before each response to that response. Roles run beside one another and a parent waits for its agents, so the columns add up to more than the run's elapsed time.

| agent | sessions | requests | model | build and test | handoff | other tools | waiting | output tokens | timed | reasoning | median | 90% | histogram<br>0.35 to 256 s<br>`··1······10····100·`<br>`··│······│······│··` | failed requests | failed tool calls |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---|---:|---:|
| `(parent)` | 1 | 59 | 2m 24s | 0.0s | 0.5s | 3.7s | 11m 49s | 3,831 | 100% | 0% | 2.1s | 3.1s | `···▃▆█▂▁··▂········` | — | — |
| `pipeline-coordinator` | 1 | 4 | 9.6s | 0.0s | 0.2s | 0.1s | 0.0s | 266 | 100% | 0% | — | — | `····▅█▅············` | — | — |
| `product-requirements-expert` | 1 | 8 | 52s | 0.0s | 0.5s | 0.3s | 0.0s | 2,134 | 100% | 1% | — | — | `·····▃█▃·▃·▃·······` | — | — |
| `system-design-expert` | 1 | 7 | 46s | 0.0s | 0.5s | 0.3s | 0.0s | 1,645 | 100% | 1% | — | — | `·····▃▃█··▆········` | — | — |
| `feature-implementer` | 1 | 31 | 2m 59s | 3m 20s | 1.1s | 32s | 0.0s | 6,862 | 100% | 11% | 3.0s | 18s | `····▇█▄▅▅▂·▄▂······` | — | — |
| `code-quality-reviewer` | 2 | 16 | 1m 14s | 0.9s | 1.0s | 1.1s | 0.0s | 2,748 | 100% | 15% | 3.7s | 9.2s | `····▄▄██·▂·▂·······` | — | — |
| `test-reviewer` | 2 | 18 | 1m 20s | 2.1s | 0.8s | 1.9s | 0.0s | 2,973 | 100% | 10% | 3.5s | 7.3s | `····▄▂█▃▄··▂·······` | — | — |
| `security-reviewer` | 2 | 13 | 1m 1s | 1.9s | 0.9s | 0.7s | 0.0s | 2,134 | 100% | 1% | 4.8s | 7.3s | `····▄·▅▅█··········` | — | — |
| `doc-reviewer` | 2 | 17 | 1m 13s | 0.0s | 1.3s | 1.5s | 0.0s | 2,559 | 100% | 11% | 4.1s | 6.9s | `····▄▄▇█▇··········` | — | — |
| `feature-implementer-routine` | 1 | 25 | 1m 51s | 41s | 1.1s | 1.6s | 0.0s | 4,089 | 100% | 8% | 2.9s | 9.5s | `····█▆█▃▂▂▂·▂······` | — | — |
| `change-grader` | 1 | 5 | 22s | 0.0s | 0.2s | 0.7s | 0.0s | 821 | 100% | 0% | — | — | `·····█▅·█··········` | — | — |

**Timed** is the share of the role's output tokens its timed requests carry, and **reasoning** the share of those the model spent reasoning. **Median** and **90%** are estimates, within 41% of the measured value. **Histogram** counts the timed requests by duration, one mark per range; two marks double the duration. Each vertical line in its header points at the mark that holds the number of seconds above it. `—` marks a figure that is not stated. How each figure is calculated, and what it cannot carry: [the timing record](../../../../timing.md).

## Artifacts

- [`change.patch`](change.patch) — the agent's diff against the baseline commit
- [`handoff.jsonl`](handoff.jsonl) — the pipeline's handoff ledger, one record per line
- [`agent-costs.json`](agent-costs.json) — per-agent and per-stage token and dollar figures
- [`timing.json`](timing.json) — per-agent seconds by kind, and the request durations
- [`run.log`](run.log) — prep, gradle, and diagnostic tails
- [`egress.log`](egress.log) — the confinement proxy's per-request access records
- [`manifest.json`](manifest.json) — pre-run coordinates: prompt, fingerprint, prep steps
- [`result.json`](result.json) — the raw measurement record this page derives from

## Provenance

- harness `v0.7.1` (tag) on the copy channel, for Codex CLI; time limit 120 min
- model requested `gpt-6.3-astra`; models used: gpt-6.2-sol · gpt-6.3-astra
- SUT `woditschka/spring-petclinic` at `c133cc0ed491` (branch `agent-team`)
- task fingerprint `c3ceae64cf968297` · `codex-cli 0.179.0`

Generated by `evals/summarize.py` from this folder's records — regenerate rather than edit.
