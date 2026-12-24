# vets-specialty-filter r2 — v0.6.0

Filter the vet list by specialty (feature) · started 2026-12-01T00:57:01+00:00 · exec `claude-dev` · status **complete**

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
| 4 (±0) | 2.75 (±0) | 3.5 (±0.25) | 2.75 (±1.25) | 3.25 (±0) |

Median (spread) over 3 sample(s) · rubric `rubric-v2.md` · `claude-opus-5-6` · $0.76. Advisory context, never part of the quality bar; findings below.

<details>
<summary>Per-sample findings, 1 small to 3 severe (judge-authored, untrusted text)</summary>

**Sample 1** — design-fit 4 · test-quality 2.75 · maintainability 3.5 · doc-fit 2.75 · doc-writing 3.25

> - **design-fit · model 1** — return StringUtils.hasText(specialty) ? specialty.strip() : null; — null means 'no filter' and is passed on to findPaginated and findAll
> - **test-quality · proof 1** — theFilteredDirectoryPagesShouldSplitTheFilteredList: assertThat(firstPage.getContent()).hasSize(ONE_VET_PER_PAGE) checks counts, never which vets or a second page
> - **test-quality · gaps 2** — eq(RADIOLOGY), any(Pageable.class) — requested page reaching the filtered read is unproven; so are the uncached rule and 'each listed once'
> - **maintainability · one-place 1** — if (specialtyName == null) { return vetRepository.findAll... — the filter-or-all choice is repeated in findPaginated and findAll
> - **maintainability · surprise 1** — th:with="specialtyParameter=${specialtyFilter == null ? {} : {specialtyFilter}}" — empty-list trick needs the comment above it
> - **maintainability · test-coupling 1** — return "href=\"/vets.html?page=" + page + "&amp;" + SPECIALTY_PARAMETER — links matched as raw markup, dependent on parameter order and escaping
> - **doc-fit · contradiction 1** — "Every filtered request costs one database query" against "associations that a view needs are fetched eagerly at the mapping level"
> - **doc-fit · noise 2** — "The filtered reads are uncached; only the unfiltered reads use the veterinarian cache" — repeated in ADR, invariants, VetRepository row, Scale rows and Javadoc
> - **doc-writing · clear 1** — "Uncached, as the whole form."
> - **doc-writing · concise 1** — "The one machine-readable surface is the second form of the veterinarian directory, a supported surface."
> - **doc-writing · exact 1** — "Unrecorded, treated as bounded" under Realistic size; "At the directory's bounded size this is acceptable"
> - **doc-writing · right-level 1** — "paging links carry the filter as link-expression parameters, which encode it; no preprocessed template expression contains the filter"

**Sample 2** — design-fit 4 · test-quality 2.75 · maintainability 3.5 · doc-fit 2.5 · doc-writing 3.25

> - **design-fit · model 1** — return StringUtils.hasText(specialty) ? specialty.strip() : null; — null String means 'no filter' and is passed through findPaginated and findAll
> - **test-quality · proof 1** — theFilteredDirectoryPagesShouldSplitTheFilteredList: assertThat(firstPage.getContent()).hasSize(ONE_VET_PER_PAGE) checks counts, never which vets are on the page
> - **test-quality · gaps 2** — No test proves case-insensitive or whole-name matching on the paged query, the Distinct rule, or that filtered reads stay uncached
> - **maintainability · one-place 1** — if (specialtyName == null) is repeated in findPaginated and findAll; specialty=${specialtyParameter} is repeated in five links
> - **maintainability · surprise 1** — th:with="specialtyParameter=${specialtyFilter == null ? {} : {specialtyFilter}}" — empty-list trick, understood only through the comment above it
> - **maintainability · test-coupling 1** — return "href=\"/vets.html?page=" + page + "&amp;" + SPECIALTY_PARAMETER + "=" + encodedFilter — links matched as raw markup, fixing parameter order
> - **doc-fit · missing 1** — "A filter with spaces before or after the specialty name matches as if the spaces were absent" — author's own choice, not recorded as an open question
> - **doc-fit · contradiction 1** — "Every filtered request costs one database query" versus "associations that a view needs are fetched eagerly at the mapping level"
> - **doc-fit · noise 2** — "The filtered reads are uncached" stands in the ADR, the invariants paragraph, the VetRepository row and both Javadocs, and is implied in Scale and Load
> - **doc-writing · clear 1** — "Uncached, as the whole form."; "no preprocessed template expression contains the filter"
> - **doc-writing · concise 1** — "The one machine-readable surface is the second form of the veterinarian directory, a supported surface."
> - **doc-writing · exact 1** — "holds alike on every supported vendor" — nothing in the patch backs it; the tests run only on the embedded database
> - **doc-writing · right-level 1** — "paging links carry the filter as link-expression parameters, which encode it; no preprocessed template expression contains the filter" — template mechanics in the design overview

**Sample 3** — design-fit 4 · test-quality 2.75 · maintainability 3.25 · doc-fit 3.75 · doc-writing 3.25

> - **design-fit · model 1** — return StringUtils.hasText(specialty) ? specialty.strip() : null; the null sentinel then passes into findPaginated and findAll
> - **test-quality · proof 1** — theFilteredDirectoryPagesShouldSplitTheFilteredList: assertThat(firstPage.getContent()).hasSize(ONE_VET_PER_PAGE) checks a count, never which veterinarian is on the page
> - **test-quality · gaps 2** — findDistinctBySpecialtiesNameIgnoreCase(eq(RADIOLOGY), any(Pageable.class)): requested page unproven; paged query's case and whole-name matching and uncached reads also untested
> - **maintainability · one-place 1** — if (specialtyName == null) is repeated in findPaginated and findAll to choose filtered or unfiltered reads
> - **maintainability · surprise 1** — th:with="specialtyParameter=${specialtyFilter == null ? {} : {specialtyFilter}}" needs the comment about empty lists to be understood
> - **maintainability · test-coupling 1** — return "href=\"/vets.html?page=" + page + "&amp;" + SPECIALTY_PARAMETER matches raw markup, parameter order and escaping as text
> - **maintainability · test-weight 1** — theMachineReadableListShouldListNoVeterinarianForASpecialtyNoneHolds only passes through a stubbed empty list, on the path the filtered JSON test already covers
> - **doc-fit · contradiction 1** — "A filter on a pet or a visit ... still meets NG-9" against "NG-9 declines free-text search for a pet, a visit, or a veterinarian"
> - **doc-fit · noise 1** — "The filtered reads are uncached" stands in the ADR, the invariants paragraph, the VetRepository row and the repository Javadoc
> - **doc-writing · clear 1** — "Uncached, as the whole form." and "no preprocessed template expression contains the filter"
> - **doc-writing · concise 1** — "The one machine-readable surface is the second form of the veterinarian directory, a supported surface."
> - **doc-writing · exact 1** — "holds alike on every supported vendor" has nothing behind it; the tests run only on the embedded database
> - **doc-writing · right-level 1** — "The directory page's paging links carry the filter as link-expression parameters, which encode it" is template detail in the design overview

</details>

Replaced scores, on another scale (samples: `result.json`):

- `rubric-v1.md` · `claude-opus-5`: design-fit 4 · test-quality 4 · maintainability 4 · doc-fit 5

## Scope coverage

Tier B context, never part of the bar: this run's recorded diff against the triage in its ledger (README § Scope coverage).

- files outside `docs/`: 5; outside the triage: 0
- required test names carried whole: 0/0
- consultation requests recorded: 0

## Figures

Delivery — the change grader's share below excluded from spend and wall:

| agent spend | wall | turns | cache hit | diff |
|---|---|---|---|---|
| $6.72 | 20m | 16 | 92% | 11 file(s) +447/−64 |

The change grader — optional support for the human merge decision, transcript-accounted like the Agents table:

| spend | wall | cache hit |
|---|---|---|
| $0.50 | 1m 2s | 84% |

## Change

Patch over 400 lines — too large to embed; see [`change.patch`](change.patch).

## Pipeline

### REQ-VET-003 — Reader can filter the veterinarian directory by specialty

2 review rounds · 2 build-passes · grade **SKIM**

| reviewer | R1 | R2 |
| --- | --- | --- |
| **code-quality** | **✔** | · |
| **test** | **✔** | · |
| **security** | **✔** | · |
| **doc** | ✎ (2) | **✔** |

- ◇ **intake** Feature request: filter the vet list by specialty. Three product decisions come with it, made here as the product owner: - Non-goal NG-9 is narrowed: free-text veterinarian search stays out of   scope, but filtering the directory by an attribute it already shows is in.   Record the narrowing the way the project records non-goal changes. - The JSON endpoint at /vets is reinstated as a supported surface — this   filter is its first requested capability. Mint a fresh requirement for it;   the withdrawn REQ-VET-002 stays withdrawn and its id is not reused. - The filter is a URL contract only. Neither surface gains a form, dropdown,   or other page control in this request; pagination links carry the   parameter so filtered pages stay navigable. A visible control may come as   a follow-up request. Both vet list surfaces accept an optional `specialty` query parameter: - /vets.html?specialty=\<name> — the HTML page shows only vets holding that   specialty; pagination applies to the filtered list. - /vets?specialty=\<name> — the JSON endpoint returns only those vets. Matching is on the whole specialty name, case-insensitive — not a prefix. A specialty matching no vet yields the normal page or JSON document with an empty vet list (HTTP 200). An empty or whitespace-only value behaves as if the parameter were absent, like the empty owner search. Without the parameter both endpoints behave as today. Cover the new behavior with tests. These are all the product decisions; no further product answer will come during the work. Where a choice still seems open, take the narrowest reading consistent with this request and record the open question rather than waiting. · (3 decisions) · (human)
- • route-decision (route-engine)
- ◇ **prd-entry** Reader can filter the veterinarian directory by specialty · (prd-expert) · ***◷ 2m***
- • route-decision (route-engine)
- ◈ **design-block** **minor** · (design) · ***◷ 2m***
- • route-decision (route-engine)
- ◆ **implement** (implementer) · ***◷ 10m***
  - ▲ **build ✓ clean** · conventions-map · build · test · check · format · handoff-log · autofix-audit · contracts-sync
- • review-plan (review-plan-engine)
- • route-decision (route-engine)
- ✔ **review code-quality** · **approved** · ***◷ 23s***
  - ▹ rec: VetController.normalizedSpecialtyName carries a Javadoc block on a private method; the checklist default is Javadoc on public API only, but the text explains why null stands for 'no filter', so it ships.
- ✎ **review doc** · **changes_requested** · (2 findings) · ***◷ 23s***
  - [autofix] `system-design.md:82` The closing sentence "`PetTypeFormatter` and `PetValidator` are Spring MVC binding and validation extension points, not domain services — `PetValidator` is instantiated directly per data binder rather than injected." now trails the specialty-filter paragraph. The diff removed it from the "Invariants the rows cannot carry" paragraph (line 80), where it belonged with the owner-feature invariants. In its new place it reads as part of the filter invariants and is unrelated to them. Checked against `git diff docs/system-design.md` and a read of lines 80-82.
    - fix: Restore the sentence to the end of the "Invariants the rows cannot carry" paragraph (line 80) and end the filter paragraph at "...no preprocessed template expression contains the filter."
  - [autofix] `system-design.md:70` Both lines use "vet list" / "vet listing" for the veterinarian directory. This slice added Veterinarian Directory to docs/ubiquitous-language.md with "Vet list" on its Avoid list, so the Avoid word now names that entry's concept. Found with `grep -iF -e "vet list" docs/*.md`: the only hits outside the glossary entry are these two lines.
    - fix: Line 80: replace "give the vet list a single root element" with "give the veterinarian directory a single root element". Line 70: replace "vet listing" with "veterinarian directory listing".
- ✔ **review security** · **approved** · ***◷ 32s***
- ✔ **review test** · **approved** · ***◷ 47s***
  - ▹ rec: Optional: the machine-readable form has no test for a filter with surrounding spaces (edge case 3 is proven on the page form only). Both forms share normalizedSpecialtyName, so a regression would break the page test too; not worth a round.
- • route-decision (route-engine)
- • route-decision (root)
- ↻ **fix design** ← doc · (2 findings)
- ◈ **design-block** **minor** · (design) · ***◷ 19s***
- • route-decision (route-engine)
- ◆ **implement** (implementer · routine) · ***◷ 33s***
  - ▲ **build ✓ clean** · conventions-map · build · test · check · handoff-log · autofix-audit · contracts-sync
- • review-plan (review-plan-engine)
- • route-decision (route-engine)
- ✔ **review doc** · **approved** · ***◷ 8s***
- • route-decision (route-engine)
- ◆ **grade SKIM** · filter the veterinarian directory by specialty
  - blast_radius — **skim** — Three production files in the vet package (controller, repository interface, one template) plus slice-owned docs; no sensitive paths, no build or config change, and the two touched GET routes only gain one optional read-only parameter while their unfiltered paths still call the same cached findAll methods.
  - semantic_surprise — **skim** — Read every prod hunk: blank-to-null normalization routes absent or blank filters to the untouched cached reads, the filtered reads are equality-only IgnoreCase derived queries with no Like keyword, and the template swaps __${i}__ preprocessing for link-expression parameters whose empty-list idiom drops the filter when unfiltered; the unfiltered page links render the same href as before, as a test asserts.
  - test_adequacy — **skim** — Matching semantics are proven against the seeded database in VetRepositoryTests (case, prefix, inner fragment, literal % and _ wildcards, paged total, every specialty kept), and controller tests render the real template to assert filter carry, absence when unfiltered, and encoding of & and =; the only gap is no surrounding-spaces test on the JSON form, which shares the same normalizer.
  - reviewer_hedging — **skim** — All four first-round reviewers approved with cited evidence, and the doc-reviewer's two autofix findings were fixed and re-approved on the delta; the two recommendations are cosmetic or redundant, and the spot-checked citations (Vet.java EAGER fetch, architecture-principles Web controller row, no verify calls in the vet tests) resolve.
  - scope_deviation — **skim** — The diff stays on the intake's surface: the NG-9 narrowing and the reinstated machine-readable list are owner decisions recorded in a non-goal ADR and REQ-VET-004, the space-stripping rule is placed as PRD edge case 3 and a system-design invariant, and the slice ran with zero build retries, consultations, or design revisions.
  - why — Every facet reads clean on the hunks themselves: equality-only matching proven against the real database, filtered reads kept out of the unbounded cache, and pagination links moved off expression preprocessing with rendered-template tests. A glance at VetController and the vetList.html link block confirms it.
- • route-decision (route-engine)

<details>
<summary>What the reviewers approved (from <code>handoff.jsonl</code>)</summary>

**code-quality-reviewer**

- Placement, rule 1: filter normalization (strip, blank means no filter) lands in VetController.normalizedSpecialtyName; docs/architecture-principles.md:86 Web controller row states 'Normalizing a request parameter to its permitted range or shape is binding, not a business rule', and docs/system-design.md Invariants of the specialty filter repeats it.
- Placement, rule 2: the specialty-matching rule (whole-name, case-insensitive, distinct) lands in VetRepository derived queries findDistinctBySpecialtiesNameIgnoreCase; the system-design.md Contracts row for VetRepository names it 'Home of the specialty-matching rule', and no rule is written in the controller or template.
- Placement, rule 3: choosing the filtered (uncached) read over the cached unfiltered one is a branch in VetController.findPaginated and findAll; this is read selection recorded by the uncached-reads ADR, not a domain rule. The template conditional is computed once via th:with specialtyParameter and reused by every link, per the repeated-conditional checklist item.
- Scope: the diff adds only the specialty parameter on /vets.html and /vets, the repository queries and the link carry-through; no behavior beyond PRD criteria 1-9. Vocabulary: 'specialty filter' and 'Veterinarian Directory' match the new ubiquitous-language entries; 'search' is avoided, per the Specialty Filter Avoid note.
- Workload Fit: both new paths have rows in system-design.md Scale and Load ('Unrecorded, treated as bounded'); database-side filter and paging is the simplest correct form. Vet.specialties is FetchType.EAGER (Vet.java:47), so the filtered page walks no lazy association per row and raises no N+1 finding.
- Format: ./gradlew checkJavaFormat does not exist in this build (task not found); the project's ./gradlew checkFormat ran BUILD SUCCESSFUL. Not verified: IDE inspections (IntelliJ MCP failed to connect), review ran on native tools.

**doc-reviewer**

- PRD boundary rule: docs/prd.md changes carry no code, class names, or framework constructs; the rationale sits in the two new ADRs and is reached by link. Checked by reading the  git diff docs/prd.md  hunks.
- Cross-references resolve: ADR links to ../prd.md#req-vet-003 match the stacked anchors on the Veterinarian directory entry, and the system-design ADR link targets exist under docs/adr/.
- REQ-VET-002 is kept withdrawn and not reused; the Superseded entry, the Open Questions entry, and the new REQ-VET-004 agree.  grep -F -e "VET-002" docs  shows no stale claim that the machine-readable route is a defect or pending removal.
- The defect row for the machine-readable route was removed from system-design.md, and the Contracts rows for Vets and CacheConfiguration now cite REQ-VET-003 and REQ-VET-004. These match the PRD change.
- The ADRs carry Status, Context, Options, Decision, Consequences, and an Implementation section with Requirements: or Non-goal:. The README index rows were added.

**security-reviewer**

- Injection into data access: the request-supplied specialty reaches the database only through the Spring Data derived queries findDistinctBySpecialtiesNameIgnoreCase(String) and (String, Pageable) at VetRepository.java, which bind it as a parameter; a grep of the diff for '@Query', 'createQuery', 'nativeQuery' (grep -n -E on the changeset output) returns no added line.
- Cross-site scripting: the filter text is never rendered as page text; vetList.html uses it only inside Thymeleaf link-expression parameters ('@{/vets.html(page=${i},specialty=${specialtyParameter})}'), which URL-encode the value and attribute-escape the href. No th:utext was added (grep of the diff for 'th:utext' returns nothing).
- Template-expression evaluation: the change removes the '__${i}__' preprocessing from every pagination link in vetList.html and adds none; the remaining '__${' uses in fragments/ and ownerDetails.html (grep -rn -F '__${' src/main/resources/templates) are pre-existing and take no request text.
- Resource exhaustion via cache: the filtered reads carry no @Cacheable, so caller-chosen text never becomes a key in the unbounded 'vets' cache, as recorded in docs/adr/2026-12-01-specialty-filtered-veterinarian-reads-are-uncached.md; only the pre-existing unfiltered reads stay cached.
- Input handling at the boundary: normalizedSpecialtyName strips the value and maps blank to null (unfiltered); the parameter is a String, so no new type-conversion error can carry an exception message to the error page. Exact, case-insensitive whole-name match adds no regex or LIKE wildcard surface.
- Exposed surface: no new endpoint; both existing GET routes gain one optional read-only query parameter, and the security context in docs/system-design.md records it. No mass-assignment target, file, process, deserialization, or logging sink is added (diff sweep for 'Runtime', 'ProcessBuilder', 'log.' returns nothing).
- Secrets: a sweep of the added lines for password/token/secret/apikey/credential matches only prose in docs/system-design.md describing existing environment-supplied credentials; no credential is added.
- Supply chain: build.gradle, pom.xml and gradle/ are unchanged (git diff --stat empty). No dependency vulnerability scan runs, a standing gap listed in docs/security-principles.md; resolved runtime versions from ./gradlew dependencies are Spring Boot 4.1.2, jackson-databind 3.1.7, hibernate-core 7.4.13.Final.

**test-reviewer**

- Ran  ./gradlew test --tests '*vet*' : BUILD SUCCESSFUL, no failures. The coverage trace has no disabled or commented-out test: each of the 20 named tests was read in VetControllerTests.java or VetRepositoryTests.java.
- Placement: system-design.md line 82 assigns normalization (strip, blank means unfiltered) to VetController and matching to a VetRepository derived query. Normalization is tested through MockMvc in VetControllerTests (theSpecialtyFilterShouldIgnoreSpacesAroundTheName, theDirectoryPageShouldIgnoreABlankFilter). Matching is tested against the seeded database in VetRepositoryTests (case, partial name, wildcard rows  radi%  and  radiolog_ , every-specialty kept). The controller suite does not repeat the repository's case table.
- Blank-filter tests would fail if the controller passed the blank text to the filtered query: the filtered methods are stubbed only for RADIOLOGY and the unheld specialty, so the expected unfiltered list can come only from findAll. The stubs assert arguments through observable outcomes, with no verify(...) calls.  grep -n -F -e 'verify(' \<changed test files>  was not run; the diff read shows none.
- Link tests render the real Thymeleaf template: the filter is carried on first and last page links, absent when unfiltered, and encoded for  &  and  =  (criterion 9). Each is a distinct behavior with its own test.
- Edge case 1 reason holds: Vet.getSpecialties sorts by name (Vet.java Comparator.comparing(NamedEntity::getName)), and ClinicServiceTests.java:213-214 asserts the order. Edge cases 2 and 3 are proven by named tests.
- Naming follows the the{Subject}Should{Outcome} school. The parameterized tests hold one assertion over one outcome kind and their names state the rows. AssertJ is used throughout. Constants are named by role, and the vet fixtures sit behind aVet() with SOME_ names.
- conventions-map rows walked for VetControllerTests (construction rows at lines 88 and 101: AtomicInteger and Vet inside aVet(); Specialty is built in setup via setName). VetRepositoryTests has no construction rows. Vet and Specialty are mutable JPA entities with no single construction entry point, so the setter-based construction follows the host file and raises no finding.
- Line coverage figure for the vet package was not read from the jacoco report in this review (not verified); the tripwire is not enforced by the build.

**doc-reviewer**

- Fix-delta only: docs/system-design.md. The PetTypeFormatter/PetValidator sentence is back in the 'Invariants the rows cannot carry' paragraph, and the 'Invariants of the specialty filter' paragraph now ends at 'no preprocessed template expression contains the filter.' Both read coherently.
- Avoid-list wording is gone. grep -F -e 'vet list' -e 'vet listing' over docs/system-design.md, docs/prd.md, the two new ADRs and docs/ubiquitous-language.md matched only docs/ubiquitous-language.md:55, which is the Veterinarian Directory entry's own Avoid line. The Vets invariant and the page-size line now say 'veterinarian directory'.
- Both prior open autofix findings (system-design.md:82 and system-design.md:80/:70) are resolved. The delta adds no new term, count, literal or cross-reference. The ADR link text in the filter paragraph is unchanged.

</details>

## Agents

Totals per agent type, spend-heaviest first. Spend is the accounted (transcript-derived) figure. Wall sums compute time across transcripts; parallel agents make it exceed elapsed time. Cache hit re-derives from summed tokens, never averaged percentages.

| agent | runs | models | spend | wall | cache hit |
|---|---|---|---|---|---|
| `agent-team:feature-implementer` | 2 | opus-5-5 · sonnet-5-5 | $2.24 | 11m 16s | 95% |
| `agent-team:system-design-expert` | 2 | opus-5-5 | $1.54 | 3m 37s | 92% |
| `(parent)` | 1 | opus-5-5 | $1.10 | 20m 38s | 97% |
| `agent-team:product-requirements-expert` | 1 | opus-5-5 | $0.74 | 2m 11s | 90% |
| `agent-team:change-grader` | 1 | opus-5-5 | $0.50 | 1m 2s | 84% |
| `agent-team:security-reviewer` | 1 | opus-5-5 | $0.41 | 39s | 89% |
| `agent-team:doc-reviewer` | 2 | sonnet-5-5 | $0.29 | 39s | 82% |
| `agent-team:test-reviewer` | 1 | sonnet-5-5 | $0.22 | 50s | 82% |
| `agent-team:code-quality-reviewer` | 1 | sonnet-5-5 | $0.18 | 26s | 82% |

<details>
<summary>Per-transcript breakdown</summary>

One row per agent transcript, spend-heaviest first. Full token and per-stage figures: `agent-costs.json`.

| agent | models | spend | wall | cache hit |
|---|---|---|---|---|
| `agent-team:feature-implementer` | opus-5-5 | $2.10 | 10m 36s | 96% |
| `agent-team:system-design-expert` | opus-5-5 | $1.20 | 3m 9s | 94% |
| `(parent)` | opus-5-5 | $1.10 | 20m 38s | 97% |
| `agent-team:product-requirements-expert` | opus-5-5 | $0.74 | 2m 11s | 90% |
| `agent-team:change-grader` | opus-5-5 | $0.50 | 1m 2s | 84% |
| `agent-team:security-reviewer` | opus-5-5 | $0.41 | 39s | 89% |
| `agent-team:system-design-expert` | opus-5-5 | $0.34 | 28s | 81% |
| `agent-team:test-reviewer` | sonnet-5-5 | $0.22 | 50s | 82% |
| `agent-team:doc-reviewer` | sonnet-5-5 | $0.18 | 27s | 82% |
| `agent-team:code-quality-reviewer` | sonnet-5-5 | $0.18 | 26s | 82% |
| `agent-team:feature-implementer-routine` | sonnet-5-5 | $0.14 | 40s | 78% |
| `agent-team:doc-reviewer` | sonnet-5-5 | $0.11 | 11s | 81% |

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
