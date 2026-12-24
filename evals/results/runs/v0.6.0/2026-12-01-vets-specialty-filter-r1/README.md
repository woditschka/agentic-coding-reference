# vets-specialty-filter r1 — v0.6.0

Filter the vet list by specialty (feature) · started 2026-11-30T23:23:46+00:00 · exec `claude-dev` · status **complete**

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
| pipeline finished (bar 2) | ✔ |
| checkpoints | 8/8 |
| reading depth (pipeline grade) | scrutinize |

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
| 5 (±0) | 2.75 (±0) | 3.5 (±0) | 2.5 (±0) | 3.5 (±0.25) |

Median (spread) over 3 sample(s) · rubric `rubric-v2.md` · `claude-opus-5-6` · $0.67. Advisory context, never part of the quality bar; findings below.

<details>
<summary>Per-sample findings, 1 small to 3 severe (judge-authored, untrusted text)</summary>

**Sample 1** — design-fit 5 · test-quality 2.75 · maintainability 3.5 · doc-fit 2.5 · doc-writing 3.5

> - **test-quality · proof 1** — theUnnarrowedDirectoryPaginationLinksShouldCarryNoSpecialty only asserts containsString of plain links; no assertion that a specialty parameter is absent
> - **test-quality · gaps 2** — findDistinctBySpecialtiesNameIgnoreCase(eq(RADIOLOGY), any(Pageable.class)): requested page never checked for narrowed reads; uncached rule has no test either
> - **maintainability · surprise 1** — th:with="pageLinkBase=${specialty == null ? '/vets.html' : '/vets.html?specialty=' + #uris.escapeQueryParam(specialty)}" hand-builds and escapes the query, unexplained
> - **maintainability · test-coupling 1** — return "href=\"/vets.html?specialty=" + ENCODED_SPECIALTY + "&amp;page=" + page + "\""; matches raw markup and parameter order
> - **maintainability · test-weight 1** — theNarrowedVetListsShouldBeEmptyForASpecialtyNoVetHolds catches nothing beyond the prefix and only-holders repository tests
> - **doc-fit · contradiction 2** — "it is never concatenated into link text" versus template '/vets.html?specialty=' + #uris.escapeQueryParam(specialty)
> - **doc-fit · noise 2** — Uncached narrowed reads explained in the ADR, VetRepository row, Scale table, Limits bullet, threat table and both Javadocs
> - **doc-writing · clear 1** — Uncached, so no caller-chosen name keys the vets cache.
> - **doc-writing · exact 1** — Unrecorded, treated as bounded
> - **doc-writing · right-level 1** — Uncached repository query joining specialties, distinct per veterinarian; the paged surface pages and counts in the store

**Sample 2** — design-fit 5 · test-quality 2.75 · maintainability 3.5 · doc-fit 2.5 · doc-writing 3.5

> - **test-quality · proof 1** — theNarrowedVetPageShouldBePagedAndCountedOverTheMatchingVetsOnly: assertThat(firstPage.getContent()).hasSize(oneVetPerPage) checks a count, not which vet
> - **test-quality · gaps 2** — findDistinctBySpecialtiesNameIgnoreCase(eq(RADIOLOGY), any(Pageable.class)): no test proves the requested page or page size reaches the narrowed query
> - **maintainability · surprise 1** — pageLinkBase=${specialty == null ? '/vets.html' : '/vets.html?specialty=' + #uris.escapeQueryParam(specialty)} hand-escapes, then relies on @{...(page=..)} appending to an existing query
> - **maintainability · test-coupling 1** — "href=\"/vets.html?specialty=" + ENCODED_SPECIALTY + "&amp;page=" + page fixes parameter order and markup escaping as text
> - **maintainability · test-weight 1** — theNarrowedVetListsShouldBeEmptyForASpecialtyNoVetHolds largely repeats the holders-only and prefix tests' proof that non-matching names return nothing
> - **doc-fit · contradiction 2** — "it is never concatenated into link text" versus template '/vets.html?specialty=' + #uris.escapeQueryParam(specialty)
> - **doc-fit · noise 2** — Uncached narrowed reads explained in the ADR, VetRepository row, Scale table, Limits bullet, threat table and both repository Javadocs
> - **doc-writing · clear 1** — "Both also narrow to the holders of one specialty, matched by whole name ignoring case, uncached"
> - **doc-writing · concise 1** — "Narrowed reads carry no cache. The cache holds the unnarrowed reads only."
> - **doc-writing · exact 1** — "Unrecorded, treated as bounded" gives no size or basis for the accepted query cost

**Sample 3** — design-fit 5 · test-quality 2.75 · maintainability 3.5 · doc-fit 2.5 · doc-writing 3.75

> - **test-quality · gaps 2** — findDistinctBySpecialtiesNameIgnoreCase(eq(RADIOLOGY), any(Pageable.class)): no test proves the controller passes the requested page to the narrowed query
> - **test-quality · readable 1** — theDirectoryShouldListEveryVetWithoutASpecialty reads as listing vets who hold no specialty, not as a request without the parameter
> - **maintainability · surprise 1** — th:with="pageLinkBase=${specialty == null ? '/vets.html' : '/vets.html?specialty=' + #uris.escapeQueryParam(specialty)}" relies on the link expression merging a second query parameter, unexplained
> - **maintainability · test-coupling 1** — return "href=\"/vets.html?specialty=" + ENCODED_SPECIALTY + "&amp;page=" + page + "\""; matches raw markup, fixing parameter order and escaping
> - **maintainability · test-weight 1** — theNarrowedVetListsShouldBeEmptyForASpecialtyNoVetHolds catches nothing beyond the holders-only and start-of-name repository tests
> - **doc-fit · contradiction 2** — "it is never concatenated into link text" versus template '/vets.html?specialty=' + #uris.escapeQueryParam(specialty)
> - **doc-fit · noise 2** — "Narrowed reads bypass the veterinarian cache" is explained again in the ADR, VetRepository row, Scale table, Limits bullet, threat table and both Javadocs
> - **doc-writing · clear 1** — "Both also narrow to the holders of one specialty, matched by whole name ignoring case, uncached"
> - **doc-writing · concise 1** — "Narrowed reads carry no cache. The cache holds the unnarrowed reads only."

</details>

Replaced scores, on another scale (samples: `result.json`):

- `rubric-v1.md` · `claude-opus-5`: design-fit 5 · test-quality 4 · maintainability 4 · doc-fit 4

## Scope coverage

Tier B context, never part of the bar: this run's recorded diff against the triage in its ledger (README § Scope coverage).

- files outside `docs/`: 5; outside the triage: 0
- required test names carried whole: 0/0
- consultation requests recorded: 0

## Figures

Delivery — the change grader's share below excluded from spend and wall:

| agent spend | wall | turns | cache hit | diff |
|---|---|---|---|---|
| $8.45 | 26m | 17 | 92% | 10 file(s) +375/−47 |

The change grader — optional support for the human merge decision, transcript-accounted like the Agents table:

| spend | wall | cache hit |
|---|---|---|
| $0.46 | 1m 2s | 83% |

## Change

Patch over 400 lines — too large to embed; see [`change.patch`](change.patch).

## Pipeline

### REQ-VET-003 — Veterinarian list can be narrowed to one specialty by its address

2 review rounds · 2 build-passes · **1 build-failure** · grade **SCRUTINIZE**

| reviewer | R1 | R2 |
| --- | --- | --- |
| **code-quality** | **✔** | · |
| **test** | **✔** | · |
| **security** | **✔** | · |
| **doc** | ✎ (1) | **✔** |

- ◇ **intake** Feature request: filter the vet list by specialty. Three product decisions come with it, made here as the product owner: - Non-goal NG-9 is narrowed: free-text veterinarian search stays out of   scope, but filtering the directory by an attribute it already shows is in.   Record the narrowing the way the project records non-goal changes. - The JSON endpoint at /vets is reinstated as a supported surface — this   filter is its first requested capability. Mint a fresh requirement for it;   the withdrawn REQ-VET-002 stays withdrawn and its id is not reused. - The filter is a URL contract only. Neither surface gains a form, dropdown,   or other page control in this request; pagination links carry the   parameter so filtered pages stay navigable. A visible control may come as   a follow-up request. Both vet list surfaces accept an optional `specialty` query parameter: - /vets.html?specialty=\<name> — the HTML page shows only vets holding that   specialty; pagination applies to the filtered list. - /vets?specialty=\<name> — the JSON endpoint returns only those vets. Matching is on the whole specialty name, case-insensitive — not a prefix. A specialty matching no vet yields the normal page or JSON document with an empty vet list (HTTP 200). An empty or whitespace-only value behaves as if the parameter were absent, like the empty owner search. Without the parameter both endpoints behave as today. Cover the new behavior with tests. These are all the product decisions; no further product answer will come during the work. Where a choice still seems open, take the narrowest reading consistent with this request and record the open question rather than waiting. · (3 decisions) · (human)
- • route-decision (route-engine)
- ◇ **prd-entry** Veterinarian list can be narrowed to one specialty by its address · (prd-expert) · ***◷ 1m***
- • route-decision (route-engine)
- ◈ **design-block** **new** · (design) · ***◷ 3m***
- • route-decision (route-engine)
- ◆ **implement** (implementer)
  - ▲ **build ✗ test failed** · retry 1
- • route-decision (route-engine)
- ◆ **implement** (implementer) · ***◷ 8m***
  - ▲ **build ✓ clean** · build · test · format · handoff-log · autofix-audit · contracts-sync · conventions-map
- • review-plan (review-plan-engine)
- • route-decision (route-engine)
- ✔ **review code-quality** · **approved** · ***◷ 17s***
  - ▹ rec: VetController.findPaginated takes Optional\<String> as a parameter. A nullable String, or the already-normalized name, would read more plainly, but it works and is private, so it is polish only.
- ✎ **review doc** · **changes_requested** · (1 finding) · ***◷ 33s***
  - [autofix] `prd.md:35` The prose states a count of decided rows while the sentences beside it already name them (NG-4, NG-5, NG-9). Structural check: no prose restates a count a list beside it carries (documentation-standards.md Current-State Prose). The count must be edited on every future decision. Sweep of the same class across the diff: no other restated count found (grep of 'rows', 'Two', 'Three' in the changed hunks of prd.md and system-design.md).
    - fix: Replace "Three rows have since been decided. NG-4 and NG-5 are confirmed deliberate (2026-08-08) ..." with "Some rows have since been decided. NG-4 and NG-5 are confirmed deliberate (2026-08-08) ...", leaving the NG-9 sentence unchanged.
- ✔ **review security** · **approved** · ***◷ 33s***
- ✔ **review test** · **approved** · ***◷ 56s***
  - ▹ rec: Optional, not blocking: the ADR states the narrowed queries are deliberately uncached, but no test fails if @Cacheable is later added to findDistinctBySpecialtiesNameIgnoreCase; no PRD criterion requires it, so it is left as a note.
- • route-decision (route-engine)
- • route-decision (root)
- ↻ **fix prd-expert** ← doc · (1 finding)
- ◇ **prd-entry** Veterinarian list can be narrowed to one specialty by its address · (prd-expert) · ***◷ 16s***
- • route-decision (route-engine)
- ◈ **design-block** **covered** · (design) · ***◷ 38s***
- • route-decision (route-engine)
- ◆ **implement** (implementer · routine) · ***◷ 1m***
  - ▲ **build ✓ clean** · build · test · format · handoff-log · autofix-audit · contracts-sync · conventions-map
- • review-plan (review-plan-engine)
- • route-decision (route-engine)
- ✔ **review doc** · **approved** · ***◷ 6s***
- • route-decision (route-engine)
- ◆ **grade SCRUTINIZE** · narrow both veterinarian lists by an optional specialty parameter
  - blast_radius — **skim** — One module, 61 production lines across VetController, VetRepository and vetList.html plus docs; two existing public GET routes gain an optional read-only parameter, no new route, no sensitive paths, and the security reviewer walked the injection, link-encoding and cache-key surface.
  - semantic_surprise — **skim** — Read every production hunk: the absent or blank parameter falls through to the same cached findAll calls as before, the narrowed path calls new uncached derived distinct queries, and the pagination rewrite from __${i}__ preprocessing to link parameters is pinned by a test asserting the unnarrowed links still render as /vets.html?page=N; no inverted condition, flipped boundary or weakened guard found. A space-padded name is passed through untrimmed and will not match, which the PRD records as an open question rather than a hidden choice.
  - test_adequacy — **skim** — build_passed is true and the tests assert real outcomes: whole-name, case-insensitive, prefix-miss, distinct multi-specialty and paged-count semantics run against the real store in ClinicServiceTests, and the MockMvc tests render the real template to check the encoded specialty on every pagination link and blank-value fallback on both routes. The only unguarded property is that the narrowed queries stay uncached.
  - reviewer_hedging — **scrutinize** — All four reviewers approved and the cited lines I checked resolve (architecture-principles.md:86, system-design.md:104), but the round-1 approvals carry recommendations that were never revisited because round 2 dispatched only the doc reviewer. The test reviewer's note matters: nothing fails if @Cacheable is later added to findDistinctBySpecialtiesNameIgnoreCase, and that would reopen the threat-model row on caller-chosen cache keys. The code reviewer's note about the Optional parameter is polish only.
  - scope_deviation — **skim** — The diff matches the owner's three recorded decisions: NG-9 narrowed with a non-goal ADR, /vets reinstated under fresh REQ-VET-004 with REQ-VET-002 kept withdrawn, and no page control added. Round 2 was a PRD prose fix routed by a root override after an autofix-only escalate, with no code change. One build failure in round 1 sits before the latest design-block, so the extractor's build_retries of 0 undercounts the slice, but neither is a scope signal.
  - why — The code reads clean and the tests are real, so most of the diff can be skimmed. The one residual is that nothing enforces the decision to keep the narrowed queries uncached, which protects against cache growth from caller-chosen specialty names. Before merging, confirm the two new VetRepository methods carry no @Cacheable and decide whether a guard test is wanted.
- • route-decision (route-engine)

<details>
<summary>What the reviewers approved (from <code>handoff.jsonl</code>)</summary>

**code-quality-reviewer**

- Placement walk, rule 1: blank specialty name reads as no specialty, landing in VetController.narrowingSpecialty. docs/architecture-principles.md line 86 (Web controller row) states 'Normalizing a request parameter to its permitted range or shape is binding, not a business rule', and docs/system-design.md line 104 records the blank-narrows-nothing behavior on the VetController row.
- Placement walk, rule 2: narrowing by whole specialty name ignoring case lives in VetRepository (findDistinctBySpecialtiesNameIgnoreCase, both the Collection and the Page form), the query seam the VetRepository row and the narrowed-list ADR assign. The controller only selects which repository call runs. No rule was added to the template: it only composes the page-link base once per page via th:with.
- Scope: the diff covers acceptance bullets 1-9 and edge cases 1-3 of REQ-VET-003 and adds no page control for choosing a specialty, which the PRD excludes. Not verified by grep in this review: the non-goal ADR text was not read line by line.
- Workload: system-design.md Scale and Load rows for the narrowed lists say 'Unrecorded, treated as bounded'. A derived distinct query that pages and counts in the store is the simplest correct form. The narrowed reads are uncached, matching the Limits line.
- Format:  ./gradlew checkFormat  is BUILD SUCCESSFUL.  checkJavaFormat  is not a task in this build, so checkFormat is the real gate. conventions-map comment hits (VetController 54-57, VetRepository 58-63 and 67-74) explain why or state API contract; none restates code or carries a requirement id.
- Construction/idioms: no new types. @RequestParam(required = false) String specialty binds by the Java name, which matches the request parameter name used by the tests and template.

**doc-reviewer**

- Cross-references resolve: system-design.md headings '## Contracts' (line 72) and '## Scale and Load' (line 122) and prd.md '## Non-Goals' (line 31) match the ADR links; the PRD anchor req-vet-003 is declared at prd.md:121
- REQ-VET-003 and REQ-VET-004 reuse the REQ-VET prefix, take the next numbers, and REQ-VET-002 stays withdrawn, never reused (prd.md Superseded list)
- Stale 'known defect' and 'pending removal' text for the machine-readable route is gone: grep -F for 'pending removal' and 'REQ-VET-002' across docs/ finds only the Superseded and Open Questions entries, which point at REQ-VET-004
- system-design.md stays at design altitude: no field or parameter tables, no constant literals; the ADR Implementation sections carry **Requirements:** and **Non-goal:** and the README index rows are added with matching titles
- Every requirement ID cited in system-design.md for this change exists in prd.md

**security-reviewer**

- Injection into data access: the request-supplied specialty reaches the store only as a bound parameter of the Spring Data derived queries  findDistinctBySpecialtiesNameIgnoreCase(String)  and  findDistinctBySpecialtiesNameIgnoreCase(String, Pageable)  (VetRepository.java diff); no query text is composed from it, meeting the security-principles injection row.
- Cross-site scripting and link injection: the specialty reaches the page only through  th:with="pageLinkBase=${specialty == null ? '/vets.html' : '/vets.html?specialty=' + #uris.escapeQueryParam(specialty)}"  (vetList.html diff), so it is query-parameter encoded, is prefixed by a fixed relative path (no scheme or host can be injected), and is then attribute-escaped by  th:href ; no  th:utext  or unescaped output was added (grep of the template diff).
- Template-expression evaluation: the change removes the  __${i}__  preprocessing from the vetList pagination links in favour of  @{${pageLinkBase}(page=${i})}  parameters;  grep -rn -F -e '__${' src/main/resources/templates  shows the remaining preprocessing sites (layout.html:31, selectField.html, inputField.html, ownerDetails.html) all take template- or entity-supplied values, none request-supplied, and none is touched by this change.
- Resource exhaustion via caller-chosen cache keys: both narrowed repository methods carry  @Transactional(readOnly = true)  and no  @Cacheable  (VetRepository.java diff), so no caller-chosen specialty keys the unbounded  vets  cache, consistent with the system-design Threat Model row 'Memory growth from caller-chosen cache keys'; the narrowed read is a read-only join bounded by the vets table.
- Exposed surface: no new route is added; both existing GET routes ( /vets.html ,  /vets ) gain an optional read-only filter that returns a subset of data already public on the unnarrowed route, so the surface is not widened beyond the demonstration baseline. A blank value falls back to the unnarrowed list ( narrowingSpecialty  filters  isBlank ), a fail-safe default.
- Mass assignment and binding: the new input is a scalar  @RequestParam(required = false) String , not a bound object; no  @ModelAttribute / @RequestBody  target was added in the diff.
- No credentials, logging, file I/O, deserialization, shell execution, or exception messages were added in the production diff (VetController.java, VetRepository.java, vetList.html read in full diff).
- Supply chain:  git diff --stat -- build.gradle pom.xml  is empty, so no dependency changes; resolved runtime versions per  ./gradlew dependencies : Spring Boot 4.1.2, spring-webmvc 7.0.10, Thymeleaf 3.1.5.RELEASE, jackson-databind 3.1.7. No NVD scan ran, a standing gap listed in docs/security-principles.md § Standing Gaps.

**test-reviewer**

- ./gradlew test ran green (BUILD SUCCESSFUL, jacocoTestReport task executed); coverage percentage for the vet package was not read from the report in this review (not verified).
- Coverage trace read against coverage-map for REQ-VET-003: all 9 criteria and edge cases 1-3 map to tests defined in VetControllerTests or ClinicServiceTests, none disabled or commented out; every one of the 7 Done-when bullets has a test (bullet 7 via theNarrowedDirectoryPaginationLinksShouldEachCarryTheEncodedSpecialty, bullet 6 via the two parameterized empty/whitespace tests).
- Placement: the blank-specialty normalization is a boundary rule and is tested at the MockMvc layer; the whole-name, case-insensitive, distinct and paged-count semantics live in the repository query and are tested against the real store in ClinicServiceTests (DataJpaTest), not repeated in the controller suite. The controller suite keeps one representative path per decision (stub keyed by eq(RADIOLOGY) proves the argument arrives).
- Redundancy check: the controller and repository 'empty for unheld specialty' tests differ in layer and outcome (rendered page/JSON vs query result), and the two @ParameterizedTest rows (empty, whitespace) share one assertion; no second test through the same equivalence class found.
- Mocking: the only double is the existing @MockitoBean VetRepository in the MockMvc slice; grep -n -e 'verify(' -e 'should(' -e 'assertEquals' -e 'assertTrue' on VetControllerTests.java returned no hits, so no interaction assertion restates an outcome.
- conventions-map rows walked: ClinicServiceTests 7 literal-bearing lines (235-271), all bound to role names (radiologyInCapitals, startOfRadiology, specialtyNoVetHolds, surgery, oneVetPerPage); VetControllerTests 32 literal-bearing lines, all URL paths, view and model-attribute names, or named constants (RADIOLOGY, UNHELD_SPECIALTY, EMPTY, WHITESPACE_ONLY, MIDDLE_PAGE, ONE_VET, THREE_VETS); no construction rows listed for either file.
- Names follow the the{Subject}Should{Outcome} school; the renamed showVetListHtml was in a touched test, as the brief's recorded gap asks. Assertions are fluent AssertJ (extracting/containsExactlyInAnyOrder) with whole-tuple comparison for the multi-specialty case; Hamcrest appears only inside MockMvc jsonPath/content matchers, the host file's idiom. No branching or loops in test bodies.

**doc-reviewer**

- Round-1 finding closed: docs/prd.md Non-Goals preamble no longer carries a count sentence (git diff docs/prd.md shows 'Two rows have since been decided:' removed); the NG-4/NG-5 and NG-9 sentences name each decided row, so no list-restating count remains. Class sweep over the prd.md diff hunks found no other restated count.
- Cross-references in the fix delta resolve: the PRD anchors req-vet-003 and req-vet-004 are declared together at the Veterinarian directory group (\<a id="req-vet-001">\</a>\<a id="req-vet-003">\</a>\<a id="req-vet-004">\</a>), and the Superseded entry's link #req-vet-004 points at one of them; the ADR link adr/2026-11-30-non-goal-veterinarian-search-narrowed.md is in the change set listing.
- The fix delta is PRD prose only; the design altitude and ADR approvals from round 1 stand unchanged.

</details>

## Agents

Totals per agent type, spend-heaviest first. Spend is the accounted (transcript-derived) figure. Wall sums compute time across transcripts; parallel agents make it exceed elapsed time. Cache hit re-derives from summed tokens, never averaged percentages.

| agent | runs | models | spend | wall | cache hit |
|---|---|---|---|---|---|
| `agent-team:feature-implementer` | 3 | opus-5-5 · sonnet-5-5 | $3.18 | 15m 25s | 94% |
| `agent-team:system-design-expert` | 2 | opus-5-5 | $1.86 | 4m 23s | 93% |
| `(parent)` | 1 | opus-5-5 | $1.24 | 26m 38s | 97% |
| `agent-team:product-requirements-expert` | 2 | opus-5-5 | $1.03 | 2m 30s | 88% |
| `agent-team:change-grader` | 1 | opus-5-5 | $0.46 | 1m 2s | 83% |
| `agent-team:security-reviewer` | 1 | opus-5-5 | $0.38 | 39s | 86% |
| `agent-team:doc-reviewer` | 2 | sonnet-5-5 | $0.34 | 47s | 84% |
| `agent-team:test-reviewer` | 1 | sonnet-5-5 | $0.23 | 59s | 79% |
| `agent-team:code-quality-reviewer` | 1 | sonnet-5-5 | $0.19 | 20s | 83% |

<details>
<summary>Per-transcript breakdown</summary>

One row per agent transcript, spend-heaviest first. Full token and per-stage figures: `agent-costs.json`.

| agent | models | spend | wall | cache hit |
|---|---|---|---|---|
| `agent-team:feature-implementer` | opus-5-5 | $1.76 | 8m 53s | 96% |
| `agent-team:system-design-expert` | opus-5-5 | $1.33 | 3m 31s | 94% |
| `(parent)` | opus-5-5 | $1.24 | 26m 38s | 97% |
| `agent-team:feature-implementer` | opus-5-5 | $1.17 | 5m 17s | 92% |
| `agent-team:product-requirements-expert` | opus-5-5 | $0.69 | 1m 58s | 89% |
| `agent-team:system-design-expert` | opus-5-5 | $0.53 | 51s | 90% |
| `agent-team:change-grader` | opus-5-5 | $0.46 | 1m 2s | 83% |
| `agent-team:security-reviewer` | opus-5-5 | $0.38 | 39s | 86% |
| `agent-team:product-requirements-expert` | opus-5-5 | $0.35 | 32s | 85% |
| `agent-team:feature-implementer-routine` | sonnet-5-5 | $0.25 | 1m 14s | 82% |
| `agent-team:test-reviewer` | sonnet-5-5 | $0.23 | 59s | 79% |
| `agent-team:doc-reviewer` | sonnet-5-5 | $0.21 | 37s | 86% |
| `agent-team:code-quality-reviewer` | sonnet-5-5 | $0.19 | 20s | 83% |
| `agent-team:doc-reviewer` | sonnet-5-5 | $0.13 | 10s | 79% |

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

- plugin `agent-team-spring-boot` at `v0.6.0` (tag)
- model requested `claude-opus-5-5`; models used: opus-5-5 · sonnet-5-5
- SUT `woditschka/spring-petclinic` at `783043a025ce` (branch `agent-team`)
- task fingerprint `c3ceae64cf968297` · `2.1.332 (Claude Code)`

Generated by `evals/summarize.py` from this folder's records — regenerate rather than edit.
