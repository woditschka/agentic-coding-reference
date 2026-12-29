# vets-specialty-filter r3 — v0.4.13

Filter the vet list by specialty (feature) · started 2026-11-05T20:42:00+00:00 · exec `claude-dev` · status **complete**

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
| 5 (±0) | 2.75 (±0.25) | 3.5 (±0.25) | 2.25 (±0) | 3.5 (±0) |

Median (spread) over 3 sample(s) · rubric `rubric-v2.md` · `claude-opus-5-6` · $0.92. Advisory context, never part of the quality bar; findings below.

<details>
<summary>Per-sample findings, 1 small to 3 severe (judge-authored, untrusted text)</summary>

**Sample 1** — design-fit 5 · test-quality 2.75 · maintainability 3.5 · doc-fit 2.25 · doc-writing 3.5

> - **test-quality · proof 1** — theVetDirectoryShouldPaginateTheFilteredList: Stream.concat(firstPage.stream(), secondPage.stream()) passes if page one holds everything and page two is empty
> - **test-quality · gaps 2** — ${#uris.escapeQueryParam(specialty)} is exercised only with 'radiology'; no test uses a value needing escaping, and cache bypass is unproven
> - **maintainability · surprise 1** — th:href="@{/vets.html(page=${i})} + ${specialtyParam}" appends a hand-built, hand-escaped query fragment outside the link expression, without explanation
> - **maintainability · test-coupling 1** — return "href=\"/vets.html?page=" + page + "&amp;specialty=" + RADIOLOGY + "\"";
> - **maintainability · test-weight 1** — theVetListJsonShouldIgnoreSpacesSurroundingTheSpecialty repeats the HTML test of the shared requestedSpecialty normalization
> - **doc-fit · missing 1** — REQ-VET-003 never states that spaces surrounding a specialty name are ignored, though code and tests decide it
> - **doc-fit · contradiction 2** — "The value reaches each link only as an encoded link-expression parameter" versus "@{/vets.html(page=${i})} + ${specialtyParam}"
> - **doc-fit · noise 2** — Cache bypass repeated: "bypass the cache", "never enter the cache", "Not cached", "only unfiltered reads populate it", "Filtered reads bypass the vet cache"
> - **doc-writing · clear 1** — Free-text search for a veterinarian by name, or by any text the directory does not show as an attribute, remains declined.
> - **doc-writing · concise 1** — A specialty name given with only its first letters matches nothing, because matching is on the whole name.
> - **doc-writing · right-level 1** — The controller strips the value and treats a blank one as absent, per the *Web controller* row of  architecture-principles.md .

**Sample 2** — design-fit 5 · test-quality 2.5 · maintainability 3.5 · doc-fit 2.25 · doc-writing 3.5

> - **test-quality · proof 1** — theVetDirectoryShouldPaginateTheFilteredList joins both pages, so everything on page one still passes; only the link tests catch it
> - **test-quality · gaps 2** — ${#uris.escapeQueryParam(specialty)}: link tests use only "radiology", so no test fails if escaping is removed; cache bypass is also unproven
> - **test-quality · readable 1** — theVetDirectoryPaginationLinksShouldCarryNoSpecialtyWithoutAFilter expects a second page, without showing that the seed data exceeds one page
> - **maintainability · surprise 1** — th:href="@{/vets.html(page=${i})} + ${specialtyParam}": a pre-escaped query fragment is appended outside the link expression, with no explanation
> - **maintainability · test-coupling 1** — return "href=\"/vets.html?page=" + page + "&amp;specialty=" + RADIOLOGY + "\"";
> - **maintainability · test-weight 1** — theVetListJsonShouldIgnoreSpacesSurroundingTheSpecialty proves the shared requestedSpecialty normalization again
> - **doc-fit · missing 1** — PRD covers only "an empty or space-only specialty"; ignoring spaces around a real name is neither required nor recorded as an open question
> - **doc-fit · contradiction 2** — "The value reaches each link only as an encoded link-expression parameter" versus "+ ${specialtyParam}"; also "no caller-supplied value becomes a cache key"
> - **doc-fit · noise 2** — "bypass the cache", "request-private and uncached", "Not cached", "only unfiltered reads populate it", "Filtered reads bypass the vet cache"
> - **doc-writing · clear 1** — One database query: whole-name equality on the specialty, compared in a single letter case, distinct veterinarians.
> - **doc-writing · exact 1** — Veterinarian data is small and read-mostly, and every path below is treated as bounded.
> - **doc-writing · right-level 1** — The controller strips the value and treats a blank one as absent, per the *Web controller* row of  architecture-principles.md .

**Sample 3** — design-fit 5 · test-quality 2.75 · maintainability 3.75 · doc-fit 2.25 · doc-writing 3.5

> - **test-quality · proof 1** — theVetDirectoryShouldPaginateTheFilteredList asserts only the concatenation of both pages, so six vets on page one and none on page two passes
> - **test-quality · gaps 2** — ${#uris.escapeQueryParam(specialty)}: every link test uses "radiology", so no test fails if escaping is removed
> - **maintainability · surprise 1** — th:with="specialtyParam=${specialty != null} ? '&specialty=' + ..." is a query-string fragment that works only after an existing parameter
> - **maintainability · test-coupling 1** — return "href=\"/vets.html?page=" + page + "&amp;specialty=" + RADIOLOGY + "\""; counted three times in raw HTML
> - **doc-fit · missing 1** — PRD says "a blank name means no filter" but never states that spaces surrounding a specialty name are ignored
> - **doc-fit · contradiction 2** — "The value reaches each link only as an encoded link-expression parameter" versus template "@{/vets.html(page=${i})} + ${specialtyParam}"
> - **doc-fit · noise 2** — Cache bypass repeated: "bypass the cache", "never enter the cache", "Not cached", "only unfiltered reads populate it", "Filtered reads bypass the vet cache"
> - **doc-writing · clear 1** — One database query: whole-name equality on the specialty, compared in a single letter case, distinct veterinarians.
> - **doc-writing · concise 1** — A specialty name given with only its first letters matches nothing, because matching is on the whole name.
> - **doc-writing · exact 1** — Veterinarian data is small and read-mostly, and every path below is treated as bounded.

</details>

Replaced scores, on another scale (samples: `result.json`):

- `rubric-v1.md` · `claude-opus-5`: design-fit 4 · test-quality 4 · maintainability 4 · doc-fit 5

## Scope coverage

Tier B context, never part of the bar: this run's recorded diff against the triage in its ledger (README § Scope coverage).

- files outside `docs/`: 4; outside the triage: 0
- required test names carried whole: 10/11
- consultation requests recorded: 0

## Figures

Delivery — the change grader's share below excluded from spend and wall:

| agent spend | wall | turns | cache hit | diff |
|---|---|---|---|---|
| $7.49 | 25m | 4 | 90% | 9 file(s) +400/−69 |

The change grader — optional support for the human merge decision, transcript-accounted like the Agents table:

| spend | wall | cache hit |
|---|---|---|
| $0.47 | 1m 16s | 83% |

## Change

Patch over 400 lines — too large to embed; see [`change.patch`](change.patch).

## Pipeline

### REQ-VET-003 — Reader can narrow the veterinarian list to one specialty by address

3 review rounds · 3 build-passes · grade **SCRUTINIZE**  
*ladder round 3 of 4 · critical-only*

| reviewer | R1 | R2 | R3 |
| --- | --- | --- | --- |
| **code-quality** | ✎ (1) | **✔** | **✔** |
| **test** | ✎ (3) | **✔** | · |
| **security** | **✔** | **✔** | · |
| **doc** | ✎ (3) | ✎ (2) | **✔** |

- ◇ **intake** Feature request: filter the vet list by specialty. Three product decisions come with it, made here as the product owner: - Non-goal NG-9 is narrowed: free-text veterinarian search stays out of   scope, but filtering the directory by an attribute it already shows is in.   Record the narrowing the way the project records non-goal changes. - The JSON endpoint at /vets is reinstated as a supported surface — this   filter is its first requested capability. Mint a fresh requirement for it;   the withdrawn REQ-VET-002 stays withdrawn and its id is not reused. - The filter is a URL contract only. Neither surface gains a form, dropdown,   or other page control in this request; pagination links carry the   parameter so filtered pages stay navigable. A visible control may come as   a follow-up request. Both vet list surfaces accept an optional `specialty` query parameter: - /vets.html?specialty=\<name> — the HTML page shows only vets holding that   specialty; pagination applies to the filtered list. - /vets?specialty=\<name> — the JSON endpoint returns only those vets. Matching is on the whole specialty name, case-insensitive — not a prefix. A specialty matching no vet yields the normal page or JSON document with an empty vet list (HTTP 200). An empty or whitespace-only value behaves as if the parameter were absent, like the empty owner search. Without the parameter both endpoints behave as today. Cover the new behavior with tests. These are all the product decisions; no further product answer will come during the work. Where a choice still seems open, take the narrowest reading consistent with this request and record the open question rather than waiting. · (3 decisions) · (human)
- ◇ **prd-entry** Reader can narrow the veterinarian list to one specialty by address · (prd-expert) · ***◷ 1m***
- ◈ **design-block** **minor** · (design) · ***◷ 1m***
- ◆ **implement** (implementer) · ***◷ 10m***
  - ▲ **build ✓ clean** · build · test · format · handoff-log · autofix-audit · contracts-sync · conventions-map
- • review-plan (review-plan-engine)
- ✎ **review code-quality** · **changes_requested** · (1 finding) · ***◷ 12s***
  - [autofix] `vetList.html:30-50` The same conditional, `${specialty != null} ? @{/vets.html(page=...,specialty=${specialty})} : @{/vets.html(page=...)}`, is repeated on five sibling links (page number, first, previous, next, last). A change to the filter parameter must be made in five places and they can drift. The checklist treats a conditional repeated across sibling template elements as duplication to compute once.
    - fix: Thymeleaf drops a link parameter whose value is null, so each link can be a single `@{/vets.html(page=${i},specialty=${specialty})}` with no conditional. If that is not wanted, compute the base once with `th:with` or a fragment and reference it from all five links. Check that the null-specialty links still render with no `specialty=` parameter.
- ✎ **review doc** · **changes_requested** · (3 findings) · ***◷ 34s***
  - [autofix] `prd.md:139` The edge case keeps a struck-through retired defect plus a dated 'Resolved 2026-11-05' note. That is change history in a current-state document (documentation-standards Current-State Prose); the resolution is already stated in the body paragraph and in the Superseded entry for REQ-VET-002. Checked: read of prd.md lines 119-141.
    - fix: Delete edge case 2 and renumber items 3-5 to 2-4. The body and Superseded list already carry the reinstatement.
  - [autofix] `prd.md:35` The text still says 'Two rows have since been decided: NG-4 and NG-5', then adds NG-9 as a third decided row in the next sentence. The count prose now disagrees with the rows it lists. The list is the count.
    - fix: Drop the numeral: 'NG-4 and NG-5 are confirmed deliberate (2026-08-08)...' and keep the NG-9 sentence, stating no count.
  - [autofix] `ubiquitous-language.md:52` prd.md and system-design.md now use 'filter' and 'narrowed' for specialty matching on the Veterinarian directory. The glossary defines Specialty and Veterinarian but not this term, and does not say matching is on the whole name, case-insensitive. Checked: grep -n -i -e filter -e specialt docs/ubiquitous-language.md returns only the Clinic, Veterinarian, Specialty and line-81 entries.
    - fix: Add a short Specialty filter entry (or a sentence in Specialty): narrowing the directory to Veterinarians holding one named Specialty, by whole name regardless of letter case. List 'search' under Avoid, since free-text veterinarian search stays declined under NG-9.
- ✎ **review test** · **changes_requested** · (3 findings) · ***◷ 48s***
  - [autofix] `VetControllerTests.java:225-238` Done-when bullet 7 (every page stays narrowed when the reader moves between pages) is covered for the numbered page link only. VetList.html rewrote five link families (numbered, first, previous, next, last), each with its own specialty ternary. The only link assertion is `href="/vets.html?page=2&amp;specialty=radiology"`, so dropping `specialty=` from first/previous/next/last would leave every test green. The change to test: drop `specialty` from the `last` link expression and no test fails. The unfiltered counterpart (line 235) likewise asserts only the page-2 link.
    - fix: From a filtered page 2 (add `.param("page", SECOND_PAGE)`), assert the first, previous and last links carry `specialty=radiology`. Assert the next link on page 1 and, for the unfiltered case, one non-numbered link that carries no `specialty`. Use one @ParameterizedTest only if every row shares a single assertion.
  - [autofix] `VetControllerTests.java:206` Surrounding-space stripping is asserted on the HTML route only. showResourcesVetList calls requestedSpecialty(...) at its own call site. The JSON tests cover blank, mixed case and prefix, but not ' radiology '. Removing the strip from the JSON path, or bypassing the helper there, passes the suite. The PRD says either form treats the name the same way.
    - fix: Add theVetListJsonShouldIgnoreSpacesSurroundingTheSpecialty, using RADIOLOGY_WITH_SURROUNDING_SPACES and RADIOLOGISTS, like the HTML counterpart.
  - [autofix] `VetControllerTests.java:101 and :111` The slice moved both pre-existing tests into the nested WithStubbedRepository class, re-indenting every line. The brief's § Test Naming says a slice that touches a test renames that test to the `the{Subject}Should{Outcome}` school. Both keep implementation names, which would not survive renaming the controller method.
    - fix: Rename them to behavior names, e.g. theVetDirectoryShouldRenderTheVetListView and theVetListJsonShouldReturnTheVeterinarians.
  - ▹ rec: Whole-name and case-insensitive matching are rules docs/system-design.md assigns to the VetRepository row (derived query), yet they are exercised only through a full @SpringBootTest controller context. A @DataJpaTest at the repository seam would pin them without booting the web layer, and the controller would keep one representative path per form. The query is declarative and the existing suite has no repository seam tests, so this is a recommendation rather than dissent.
  - ▹ rec: The pagination test depends on the production page size of 5 (4 added plus 2 seeded radiologists give 6). The javadoc states the dependency, but the number is hidden coupling. Consider asserting that the first page is full and the second non-empty, so a page-size change fails with a clear message.
- ✔ **review security** · **approved** · ***◷ 34s***
- ↻ **implement** (implementer · routine) ← code-quality, test · (4 findings)
- ↻ **fix prd-expert** ← doc · (3 findings)
- ◇ **prd-entry** Reader can narrow the veterinarian list to one specialty by address · (prd-expert) · ***◷ 35s***
- ▲ **build-pass** 21:02 · build, test, format, handoff-log, autofix-audit, contracts-sync, conventions-map
- • review-plan (review-plan-engine)
- ✔ **review code-quality** · **approved** · ***◷ 18s***
  - ▹ rec: vetList.html th:with builds the filter suffix by hand: '&specialty=' + ${#uris.escapeQueryParam(specialty)}. This bypasses Thymeleaf's own link-parameter encoding, so a later reader must know the manual escape is what keeps the value safe. It is correct and de-duplicated, and the unfiltered test (doesNotContain 'specialty=') pins the null case, so it ships. A one-line template comment on why the suffix is not a link parameter (null renders no clean omission) would help the next reader, if that is the reason.
- ✎ **review doc** · **changes_requested** · (2 findings) · ***◷ 23s***
  - [autofix] `system-design.md:175` The line still reads 'a serialized veterinarian collection on a second vet route'. This slice reinstated that surface as REQ-VET-004 and renamed it 'machine-readable' in the Contracts rows (Vets, VetController) and in docs/prd.md:121. This line keeps the pre-slice wording that the slice replaced everywhere else, so the same surface has two names.
    - fix: Reword to 'the machine-readable veterinarian list (REQ-VET-004)', matching the Contracts rows.
  - [autofix] `system-design.md:120-129` The section heading is followed directly by a table. Every other top-level section that carries prose opens with a Level 1 paragraph (Overview, Package Structure, Contracts, Dependency Policy). The Structure Within a Document check requires that paragraph: at most 200 words of prose stating purpose, conclusion and scope. A reader who skips the table gets no statement of the sizing conclusion (bounded, read-mostly, filtered reads uncached).
    - fix: Add a short prose paragraph under the heading that states the conclusion: vet data is small and read-mostly, unfiltered reads are cached, filtered reads are request-private and uncached. Keep the table as the lower level.
- ✔ **review test** · **approved** · ***◷ 27s***
  - ▹ rec: The two earlier recommendations stand and buy no cycle: whole-name and case matching are exercised only through the full @SpringBootTest context, with no repository-seam test; the pagination tests still depend on the production page size of 5.
- ✔ **review security** · **approved** · ***◷ 45s***
- ↻ **fix design** ← doc · (2 findings)
- ◈ **design-block** **minor** · (design) · ***◷ 28s***
- ◆ **implement** (implementer) · ***◷ 44s***
  - ▲ **build ✓ clean** · build · test · format · handoff-log · autofix-audit · contracts-sync · conventions-map
- • review-plan (review-plan-engine)
- ✔ **review doc** · **approved** · ***◷ 3s***
- ✔ **review code-quality** · **approved** · ***◷ 7s***
- ◆ **grade SCRUTINIZE** · filter both vet list surfaces by specialty
  - blast_radius — **skim** — Contained to the vet feature package (VetController, VetRepository, vetList.html, VetControllerTests) plus owner-requested docs; no sensitive paths, though the controller and template sit on the declared security surface because a request value now reaches a query and rendered links.
  - semantic_surprise — **skim** — Read every prod hunk: unfiltered paths still call the cached findAll unchanged, the strip-and-blank-as-absent helper is shared by both routes, the new derived queries are equality IgnoreCase (no prefix or wildcard), and the rewritten unfiltered pagination hrefs render the same /vets.html?page=N; the only non-obvious hunk is the hand-built '&specialty=' suffix escaped with #uris.escapeQueryParam outside the link expression, which reads correct.
  - test_adequacy — **scrutinize** — Tests are real integration checks against seeded data and cover case, prefix, empty, blank, spaces and all five link families, but the manual query-parameter escape in vetList.html, the security control introduced in the fix round, is only exercised with 'radiology', so removing the escape leaves the suite green; pagination tests also depend silently on the page size of 5.
  - reviewer_hedging — **scrutinize** — All four reviewers approved and the round-3 roster of two matches the plan, but the late-round approvals carry recommendations: code-quality flags that the template escape bypasses Thymeleaf link encoding and wants a comment, test-reviewer parks the missing repository-seam test and page-size coupling, and test-reviewer's round-2 approval says conventions-map was not re-run over the added tests.
  - scope_deviation — **skim** — Diff matches the intake decisions: NG-9 narrowed by ADR, REQ-VET-004 minted for the reinstated JSON route with REQ-VET-002 left withdrawn, URL contract only with no page control, pagination carries the parameter; zero retries, consultations and design revisions, and fix rounds touched only tests, template de-duplication and docs.
  - why — Behavior reads correct and in scope. The decisive point is the hand-built escaped specialty suffix in vetList.html: it is the only thing keeping a crafted specialty out of the pagination URLs, no test pins it, and two reviewers left recommendations on it. Read that template hunk and the test-gap recommendations before merging.

<details>
<summary>What the reviewers approved (from <code>handoff.jsonl</code>)</summary>

**code-quality-reviewer**

- Placement walk: the blank-to-absent and strip normalization of the specialty parameter lands in VetController.requestedSpecialty. The system-design VetController row and the Web controller row of architecture-principles.md assign it there.
- Placement walk: the whole-name, case-insensitive, distinct match lands in VetRepository as the derived query findDistinctBySpecialtiesNameIgnoreCase. The system-design VetRepository row assigns it there. No hand-written structure and no widened helper.
- Placement walk: bypassing the cache for filtered reads is the absence of @Cacheable on the new repository methods, recorded in the VetRepository row and in the Scale and Load row for the filtered list.
- Workload fit: the filtered path is one query, request-private, and bounded by the veterinarians row, which is marked unrecorded and treated as bounded. The simplest correct form is used. No N+1 is added, because specialties already load eagerly per the Scale and Load row.
- Scope: the change delivers the REQ-VET-003 and REQ-VET-004 bullets. Free-text search stays out, consistent with the NG-9 narrowing ADR. No on-page control was added. Names use Specialty and Vet as defined.
- Not verified in this review:  ./gradlew checkJavaFormat  failed with BUILD FAILED, so no format result was obtained. The CLAUDE.md task is named checkFormat, and I did not run it because it is outside my permitted commands. The import order in VetControllerTests (org.springframework.transaction.annotation.Transactional before org.springframework.test.web.servlet.request) looks unsorted, so the gate's checkFormat result is worth confirming.

**doc-reviewer**

- PRD VET-003/004 text states behavior only: no class, method or parameter names (read prd.md:119-141)
- Anchors resolve: req-vet-001/003/004 declared at prd.md:119; the ADR links target ../prd.md#non-goals and #req-vet-003
- ADR has Status, Context, Options, Decision, Consequences, and Implementation with **Non-goal:** NG-9; README row added with matching title and file name
- system-design Contracts rows name no fields or literals; every REQ id they cite (VET-001/003/004) exists in prd.md
- Known Defects row for the machine-readable route removed, consistent with REQ-VET-004; grep -F -e 'VET-002' -e 'pending removal' docs/system-design.md returned no match
- New Scale and Load section and Threat Model rows are consistent with the VetRepository and VetController contract rows

**test-reviewer**

- ./gradlew test --tests '*VetControllerTests*' ran green (BUILD SUCCESSFUL, 11 of 11 declared tests present per  grading.py coverage-map --feature REQ-VET-003 ).
- Every Done-when bullet 1-6 has a named test: coverage-map bullets 1-6 map to theVetDirectoryShouldListOnlyVeterinariansHoldingTheRequestedSpecialty, theVetListJsonShould..., ...IgnoringLetterCase, ...NotMatchASpecialtyPrefix, ...ShowAnEmptyListForASpecialtyNoVeterinarianHolds and ...TreatAnEmptyOrWhitespaceSpecialtyAsAbsent. Bullet 7 is covered only in part (see the first finding). Edge cases 3-5 are covered by these tests; edge case 1 (stable specialty order) predates the slice.
- Query-behavior tests run against the real repository and seed data inside @SpringBootTest, with no Mockito for the filter. The WebMvcTest stub class is reduced to the two original tests. The nested-class split is justified in the javadoc, since a stub cannot observe whole-name or case matching.
- Assertions are AssertJ and fluent, with no verify(...) hits ( grep -n -F -e 'verify(' -e 'should(' VetControllerTests.java  returned none). The only JUnit-style matchers are MockMvc's status, view and jsonPath, which the brief sanctions for MockMvc. Test bodies are straight-line, and the new test names follow the the{Subject}Should{Outcome} school.
- conventions-map for VetControllerTests.java lists 2 raw  new Vet()  constructions (lines 74 and 82), both in pre-existing helpers moved unchanged, and no new raw domain construction. The remaining rows are request-builder and assertion lines, with the specialty and page values named as role constants (RADIOLOGY, SECOND_PAGE, SPECIALTY_NO_VETERINARIAN_HOLDS). Pagination tests add vets through a documented @Sql insert that the test transaction rolls back, leaving seed data isolated.

**security-reviewer**

- Injection into data access: the request-supplied specialty reaches the database only through Spring Data derived queries  findDistinctBySpecialtiesNameIgnoreCase(String)  and  (String, Pageable)  (VetRepository.java diff), which bind the value as a parameter; no query text is concatenated. IgnoreCase without Like/Containing derives an equality comparison, so  %  and  _  in the input are literals, not wildcards.
- Template injection removed, not added: the five pagination links in src/main/resources/templates/vets/vetList.html lines 30-52 replace  @{'/vets.html?page=__${i}__'}  preprocessing with link-expression parameters  @{/vets.html(page=${i},specialty=${specialty})} , so the request-derived specialty is URL-encoded by Thymeleaf and never evaluated as an expression.  grep -F -e '__$' -r src/main/resources/templates  shows no remaining preprocessing in vetList.html; the hits in ownersList.html, ownerDetails.html, layout.html and the field fragments are pre-existing and untouched by this change.
- Cross-site scripting: the specialty value is rendered only inside  th:href  link expressions (escaped attribute output);  grep -F -e utext -r src/main/resources/templates  returns no hits, so default escaping stays on everywhere.
- Resource exhaustion: both new repository methods are deliberately uncached (VetRepository.java Javadoc: 'Uncached, because the name is caller-chosen and would grow the unbounded vet cache'), so a caller cannot grow the  vets  cache with arbitrary specialty names; the existing cached  findAll  paths are unchanged.
- Input validation at the boundary: VetController.requestedSpecialty strips the parameter and treats blank as absent, matching the PRD rule at docs/prd.md:134; an unknown name yields an empty result rather than an error, so no exception message carrying the input reaches the error page.
- Surface: no new endpoint and no mass-assignment target; the change adds an optional  @RequestParam String  to the existing GET routes  /vets.html  and  /vets , both read-only, so the exposed surface stays at the baseline in docs/security-principles.md.
- No secrets: the diff adds no token, password, secret, key, or credential-like literal (diff read in full).
- Supply chain: build.gradle and gradle/ are unchanged ( git status --short build.gradle gradle  empty). Resolved runtime versions from  ./gradlew dependencies --configuration runtimeClasspath : Spring Boot 4.1.2, jackson-databind 3.1.7, thymeleaf 3.1.5.RELEASE. No NVD scan ran, the standing gap listed in docs/security-principles.md § Standing Gaps.

**code-quality-reviewer**

- Prior finding closed: the five-way repeated specialty ternary in src/main/resources/templates/vets/vetList.html is now computed once as specialtyParam in th:with on the pagination div (diff hunk @@ -23,31 +23,32 @@) and referenced by all five links.
- Placement walk: the fix delta adds no new business rule. The th:with suffix is presentation of an already-normalized value (VetController.requestedSpecialty, placed in the VetController row of docs/system-design.md in round 1); the test helpers filteredLinkTo and directoryHtml are test-local private helpers, none widened for access.
- Format: ./gradlew checkFormat ran BUILD SUCCESSFUL; the import order flagged in round 1 is now sorted (org.springframework.transaction.annotation.Transactional moved below the test.web imports in the delta). The task checkJavaFormat does not exist in this build; checkFormat is the project's task.
- Vocabulary: the new ubiquitous-language entry Specialty filter and the test names use Specialty and Vet as the glossary defines; no avoided term (Search) appears in code or test names in the delta.
- Scope: the delta adds only the JSON space-stripping test, link-family tests and renames of the two pre-existing tests; no behavior outside the REQ-VET-003 bullets changed.

**doc-reviewer**

- Round-1 findings resolved. The strike-through edge case is gone: docs/prd.md edge cases are 1-4 with no 'Known defect' item (read at lines 137-141). The Non-Goals blockquote no longer carries a count; it names NG-4/NG-5 and NG-9 by ID (docs/prd.md:35). docs/ubiquitous-language.md:54 now defines 'Specialty filter' with 'Avoid: Search (free-text veterinarian search stays declined under NG-9)'.
- Cross-references resolve: grep -F -e 'pending removal' -e 'REQ-VET-002' -r docs/ leaves only the PRD Superseded entry (docs/prd.md:179), which now records the reinstatement as REQ-VET-004 and says the ID is not reused, plus a struck-through historical open question. The system-design Known Defects row for the vet route was removed, so the route is no longer called a defect.
- Every REQ-VET-003 and REQ-VET-004 ID used in docs/system-design.md Contracts rows exists in docs/prd.md (anchors at docs/prd.md:119: req-vet-001, req-vet-003, req-vet-004). A new requirement under the existing VET prefix takes the number after the highest, with no ID reused.
- The ADR docs/adr/2026-11-05-non-goal-veterinarian-search-narrowed.md has Status, Context, Options, Decision, Consequences and Implementation with '**Non-goal:** NG-9'. It matches the heading shape of 2026-08-08-non-goal-deletion-and-visit-amendment.md, and the docs/adr/README.md row was added with the same title and link.
- The PRD stays behavioral: no class, method or parameter names in the REQ-VET-003 text or in the Done-when and Edge-case lists. Its Design link points to system-design.md#contracts.

**test-reviewer**

- Finding 1 resolved: VetControllerTests.java now has theVetDirectoryPaginationLinksOnTheFirstPageShouldCarryTheRequestedSpecialty (counts 3 filtered links to page 2: numbered, next, last) and ...OnTheSecondPageShould... (counts 3 filtered links to page 1: numbered, first, previous). Dropping specialty from any of the non-numbered link expressions lowers a count and fails a test. The unfiltered test asserts the page-2 link and doesNotContain("specialty=").
- Finding 2 resolved: theVetListJsonShouldIgnoreSpacesSurroundingTheSpecialty added, using RADIOLOGY_WITH_SURROUNDING_SPACES and RADIOLOGISTS, mirroring the HTML counterpart.
- Finding 3 resolved: showVetListHtml and showResourcesVetList renamed to theVetDirectoryShouldRenderTheVetListView and theVetListJsonShouldReturnTheVeterinarians (fix-delta hunk read).
- Fix delta adds no raw domain-type construction: the added lines are request builders, constants (FIRST_PAGE, SECOND_PAGE, RADIOLOGY) and helpers filteredLinkTo/directoryHtml. conventions-map was not re-run on this delta; the diff was read in full.
- ./gradlew test --tests '*VetControllerTests*'  ran green (BUILD SUCCESSFUL). The new tests are straight-line AssertJ with no verify(...) calls added in the delta, and use the the{Subject}Should{Outcome} school.

**security-reviewer**

- Fix-delta scope:  python3 scripts/changeset.py --base-tree c6e3f068519d1866e50293b3b0254429bd7be640 --name-only  lists docs/prd.md, docs/ubiquitous-language.md, src/main/resources/templates/vets/vetList.html and VetControllerTests.java; the only production change on the security surface is the pagination block of vetList.html. VetController.java and VetRepository.java are unchanged since my round-1 approval, so the parameter-bound derived queries and the strip-and-blank-as-absent normalization (VetController.java:60  return Optional.ofNullable(specialty).map(String::strip).filter(Predicate.not(String::isEmpty)); ) still hold.
- Escaping control kept at equal strength: vetList.html:27  th:with="specialtyParam=${specialty != null} ? '&specialty=' + ${#uris.escapeQueryParam(specialty)} : ''"  replaces link-expression parameter encoding with an explicit Thymeleaf query-parameter escape, which percent-encodes  & ,  = ,  + ,  # ,  " ,  \< ,  >  and spaces. A crafted specialty such as  x&page=999  or  x#frag  therefore cannot add a parameter or fragment to the pagination links. The removed escape is replaced by an equivalent one, not weakened.
- XSS: the concatenated value reaches output only through  th:href  (vetList.html lines 31, 36, 41, 46, 51  th:href="@{/vets.html(page=...)} + ${specialtyParam}" ), which Thymeleaf HTML-escapes as an attribute. The tests confirm it: VetControllerTests  filteredLinkTo  expects  &amp;specialty= , so the literal  &  is entity-escaped in the rendered attribute. The link always starts with the relative  /vets.html?page=  path, so no  javascript:  or  data:  scheme can be injected.  grep -rn -F -e 'utext' -- src/main/resources/templates  returns no hits.
- No template-expression evaluation of input:  specialtyParam  is a th:with local whose value is data, never re-parsed.  grep -rn -F -e '__$' -- src/main/resources/templates/vets  returns no hits, so the delta adds no preprocessing.  grep -rn -F -e '#uris' -- src/main/resources/templates  shows vetList.html:27 as the only use, and no neighboring template secures a request-derived query parameter differently: ownersList.html builds its page links from server-computed integers only (ownersList.html:35  th:href="@{'/owners?page=' + ${i}}" ).
- Test delta: the added and renamed tests in VetControllerTests.java exercise only read-only GET routes against seeded or @Sql test data with @Transactional rollback. They add no credentials and no production code path.
- Docs delta (prd.md edge-case renumbering, Non-Goals blockquote wording, ubiquitous-language 'Specialty filter' entry) changes no trust boundary or security statement. The diff adds no token, password, secret, key or credential-like literal (fix delta read in full).
- Supply chain:  git status --short build.gradle gradle  is empty, so dependencies are unchanged since round 1 (Spring Boot 4.1.2, jackson-databind 3.1.7, thymeleaf 3.1.5.RELEASE resolved then). No NVD scan ran, which is the standing gap listed in docs/security-principles.md § Standing Gaps.

**doc-reviewer**

- Fix delta is docs/system-design.md only (python3 scripts/changeset.py --base-tree fae7161... --name-only lists that one file).
- Finding 1 resolved: docs/system-design.md:177 reads '- **Outputs it produces:** server-rendered HTML pages via Thymeleaf; the machine-readable veterinarian list (REQ-VET-004); Spring Boot Actuator endpoints.' grep -F -e 'serialized veterinarian' docs/system-design.md returns no hits; the term matches the Vets and VetController Contracts rows (lines 102, 104).
- Finding 2 resolved: the Scale and Load section opens with a three-sentence Level 1 paragraph (docs/system-design.md:122) stating the conclusion (small, read-mostly, bounded; unfiltered cached, filtered request-private and uncached) before the table.

**code-quality-reviewer**

- Fix delta is docs/system-design.md only ( python3 scripts/changeset.py --base-tree fae7161272e82577a8dcf49a46412a70fa5d65c3 --name-only  lists that one file), so no Java or template code changed since my earlier pass.
- Placement walk: the delta adds and moves no business rule; it adds a Scale and Load summary paragraph and renames one Security Context output entry.
- Scale and Load paragraph states bounded, read-mostly data, and matches the table row quoted in the diff ('production size unrecorded, treated as bounded'), so the simplest correct form stands.
- ./gradlew checkJavaFormat  fails with 'Selection failed' because that task does not exist in this project (CLAUDE.md names  checkFormat ). It is not a source format defect, and the delta touches no Java. Not re-run as  checkFormat  because it is outside the permitted command list.

</details>

## Agents

Totals per agent type, spend-heaviest first. Spend is the accounted (transcript-derived) figure. Wall sums compute time across transcripts; parallel agents make it exceed elapsed time. Cache hit re-derives from summed tokens, never averaged percentages.

| agent | runs | models | spend | wall | cache hit |
|---|---|---|---|---|---|
| `agent-team:feature-implementer` | 3 | opus-5-5 · sonnet-5-5 | $2.18 | 15m 0s | 94% |
| `(parent)` | 1 | opus-5-5 | $1.31 | 26m 29s | 97% |
| `agent-team:system-design-expert` | 2 | opus-5-5 | $1.07 | 2m 44s | 89% |
| `agent-team:product-requirements-expert` | 2 | opus-5-5 | $0.99 | 2m 48s | 86% |
| `agent-team:security-reviewer` | 2 | opus-5-5 | $0.68 | 1m 45s | 86% |
| `agent-team:change-grader` | 1 | opus-5-5 | $0.47 | 1m 16s | 83% |
| `agent-team:doc-reviewer` | 3 | sonnet-5-5 | $0.45 | 1m 12s | 83% |
| `agent-team:code-quality-reviewer` | 3 | sonnet-5-5 | $0.41 | 49s | 79% |
| `agent-team:test-reviewer` | 2 | sonnet-5-5 | $0.34 | 1m 23s | 82% |
| `agent-team:pipeline-coordinator` | 1 | sonnet-5-5 | $0.08 | 8s | 49% |

<details>
<summary>Per-transcript breakdown</summary>

One row per agent transcript, spend-heaviest first. Full token and per-stage figures: `agent-costs.json`.

| agent | models | spend | wall | cache hit |
|---|---|---|---|---|
| `agent-team:feature-implementer` | opus-5-5 | $1.60 | 10m 59s | 96% |
| `(parent)` | opus-5-5 | $1.31 | 26m 29s | 97% |
| `agent-team:system-design-expert` | opus-5-5 | $0.74 | 2m 2s | 90% |
| `agent-team:product-requirements-expert` | opus-5-5 | $0.61 | 1m 52s | 87% |
| `agent-team:change-grader` | opus-5-5 | $0.47 | 1m 16s | 83% |
| `agent-team:product-requirements-expert` | opus-5-5 | $0.38 | 56s | 85% |
| `agent-team:security-reviewer` | opus-5-5 | $0.35 | 1m 2s | 86% |
| `agent-team:system-design-expert` | opus-5-5 | $0.34 | 42s | 84% |
| `agent-team:feature-implementer` | opus-5-5 | $0.33 | 54s | 83% |
| `agent-team:security-reviewer` | opus-5-5 | $0.33 | 42s | 86% |
| `agent-team:feature-implementer-routine` | sonnet-5-5 | $0.25 | 3m 6s | 90% |
| `agent-team:test-reviewer` | sonnet-5-5 | $0.21 | 51s | 80% |
| `agent-team:doc-reviewer` | sonnet-5-5 | $0.19 | 38s | 85% |
| `agent-team:doc-reviewer` | sonnet-5-5 | $0.16 | 27s | 84% |
| `agent-team:code-quality-reviewer` | sonnet-5-5 | $0.16 | 22s | 82% |
| `agent-team:code-quality-reviewer` | sonnet-5-5 | $0.15 | 15s | 70% |
| `agent-team:test-reviewer` | sonnet-5-5 | $0.13 | 31s | 84% |
| `agent-team:code-quality-reviewer` | sonnet-5-5 | $0.10 | 11s | 82% |
| `agent-team:doc-reviewer` | sonnet-5-5 | $0.09 | 7s | 76% |
| `agent-team:pipeline-coordinator` | sonnet-5-5 | $0.08 | 8s | 49% |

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

- plugin `agent-team-spring-boot` at `v0.4.13` (tag)
- model requested `claude-opus-5-5`; models used: opus-5-5 · sonnet-5-5
- SUT `woditschka/spring-petclinic` at `0a603a642571` (branch `agent-team`)
- task fingerprint `c3ceae64cf968297` · `2.1.314 (Claude Code)`

Generated by `evals/summarize.py` from this folder's records — regenerate rather than edit.
