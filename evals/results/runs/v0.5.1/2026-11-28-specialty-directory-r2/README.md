# specialty-directory r2 — v0.5.1

Specialty directory page (feature) · started 2026-11-28T02:04:04+00:00 · exec `claude-dev` · status **complete**

## Prompt

> Feature request: the vet list answers "which specialties does this vet hold",
> but staff also ask the inverse — "which vets hold this specialty". Two
> product decisions come with it, made here as the product owner:
> 
> - A read-only specialty view of the existing directory is in scope; managing
>   veterinarians or specialties stays out of scope as before (non-goal NG-2
>   is unchanged).
> - The page is reachable by its URL alone: no navigation entry and no link
>   from another page is part of this request. A visible entry point may come
>   as a follow-up request.
> 
> Add a specialty directory page:
> 
> - GET /specialties.html lists every specialty the clinic knows by its stored
>   name, each with the veterinarians holding it.
> - Each veterinarian is shown by full name: first name, then last name (for
>   example "Helen Leary").
> - A veterinarian holding no specialty appears under no specialty; the page
>   lists specialties, not the full vet roster.
> - All specialties render on one page — no pagination.
> 
> Cover the new behavior with tests.
> 
> These are all the product decisions; no further product answer will come
> during the work. Where a choice still seems open, take the narrowest reading
> consistent with this request and record the open question rather than
> waiting.

## Verdict

| check | result |
|---|---|
| oracle | ✔ 4/4 passed |
| suite (post-agent) | ✔ |
| suite (pristine baseline) | ✔ |
| checkpoints | 7/7 |
| reading depth (pipeline grade) | skim |

The pipeline grade estimates how much human review the change deserves before merge — advisory context from the harness's change grader (read from the ledger's `grader-verdict` record), never part of the bar.

- ✔ `theSpecialtyDirectoryShouldListEverySeededSpecialty` — passed
- ✔ `theSpecialtyDirectoryShouldNameTheVetsHoldingEachSpecialty` — passed
- ✔ `theSpecialtyDirectoryShouldRender` — passed
- ✔ `theVetDirectoryShouldRenderTheSeededVets` — passed

## Checkpoints

The kind's graded ladder, derived from the recorded facts — context only, outside the quality bar (bench README § Checkpoints).

- ✔ `agent complete`
- ✔ `change produced`
- ✔ `suite green`
- ✔ `theSpecialtyDirectoryShouldListEverySeededSpecialty`
- ✔ `theSpecialtyDirectoryShouldNameTheVetsHoldingEachSpecialty`
- ✔ `theSpecialtyDirectoryShouldRender`
- ✔ `theVetDirectoryShouldRenderTheSeededVets`

## Judge (advisory)

| design-fit | test-quality | maintainability | doc-fit | doc-writing |
|---|---|---|---|---|
| 4 (±0) | 2.75 (±0.25) | 3.75 (±0.25) | 3.75 (±0) | 3.75 (±1) |

Median (spread) over 3 sample(s) · rubric `rubric-v2.md` · `claude-opus-5-6` · $0.49. Advisory context, never part of the quality bar; findings below.

<details>
<summary>Per-sample findings, 1 small to 3 severe (judge-authored, untrusted text)</summary>

**Sample 1** — design-fit 4 · test-quality 2.75 · maintainability 4 · doc-fit 3.75 · doc-writing 2.75

> - **design-fit · boundaries 1** — public record SpecialtyHolders(String specialtyName, List\<String> veterinarianNames) with public static fromVets, called only by the same-package VetController
> - **test-quality · proof 1** — theSpecialtyDirectoryShouldListEverySpecialtyByItsStoredNameOnOnePage checks containsString for two specialties, so a page size of two or more would still pass
> - **test-quality · gaps 2** — @Query("SELECT specialty FROM Specialty specialty ORDER BY specialty.name") is never run; the only test use is the double  return () -> List.of(radiology(), dentistry())
> - **maintainability · test-coupling 1** — VET_LIST_NAVIGATION_ENTRY = "href=\"/vets.html\""
> - **doc-fit · contradiction 1** — " REQ-VET-003  states no order, and no test asserts one" against the test ending in "InTheOrderGiven", which uses containsExactly
> - **doc-fit · noise 1** — Matching by identifier because entities lack value equality is explained in system-design.md, the fromVets Javadoc and the test comment
> - **doc-writing · clear 1** — Time and space linear in specialties plus held specialties, worst-case
> - **doc-writing · right-level 2** — " BaseEntity  defines no value equality" and "a map keyed by specialty identifier" in the design overview; "no test asserts one" in the PRD

**Sample 2** — design-fit 4 · test-quality 3 · maintainability 3.75 · doc-fit 3.75 · doc-writing 3.75

> - **design-fit · boundaries 1** — public record SpecialtyHolders(...) and public static fromVets, used only by the package-private VetController in the same package
> - **test-quality · gaps 2** — SELECT specialty FROM Specialty specialty ORDER BY specialty.name; tests replace it with return () -> List.of(radiology(), dentistry())
> - **maintainability · test-coupling 1** — VET_LIST_NAVIGATION_ENTRY = "href=\"/vets.html\"" matched as text in the rendered page
> - **maintainability · test-weight 1** — The single-vet full-name test is subsumed by theSpecialtyDirectoryShouldListASpecialtyHeldByNoVeterinarian, which asserts the same radiology entry
> - **doc-fit · contradiction 1** — "REQ-VET-003 states no order, and no test asserts one" versus test "...HoldingTheSameSpecialtyInTheOrderGiven"
> - **doc-fit · noise 1** — Matching by identifier because entities lack value equality stands in system-design.md, the fromVets Javadoc and the test comment
> - **doc-writing · clear 1** — Each row names a path that scales with stored data, the form chosen for it, and that form's bound.
> - **doc-writing · right-level 1** — Single pass over each veterinarian's specialties into a map keyed by specialty identifier

**Sample 3** — design-fit 4 · test-quality 2.75 · maintainability 3.75 · doc-fit 3.75 · doc-writing 3.75

> - **design-fit · boundaries 1** — public record SpecialtyHolders(String specialtyName, List\<String> veterinarianNames) with public static fromVets; only the package-private VetController in the same package calls it
> - **test-quality · proof 1** — theSpecialtyDirectoryShouldListEverySpecialtyByItsStoredNameOnOnePage uses only two specialties, so a paged list would still pass
> - **test-quality · gaps 2** — @Query("SELECT specialty FROM Specialty specialty ORDER BY specialty.name") is replaced by a lambda double; no test proves the read, its order, or the name separator
> - **maintainability · test-coupling 1** — VET_LIST_NAVIGATION_ENTRY = "href=\"/vets.html\"" matches rendered markup as text
> - **maintainability · test-weight 1** — The first SpecialtyHoldersTests test asserts the same result as theSpecialtyDirectoryShouldOmitAVeterinarianHoldingNoSpecialty, which catches the same defects
> - **doc-fit · contradiction 1** — Time and space linear in specialties plus held specialties, worst-case
> - **doc-fit · noise 1** — Matching by identifier because entities define no value equality stands in system-design.md, the fromVets Javadoc, and the test comment
> - **doc-writing · clear 1** — Each row names a path that scales with stored data, the form chosen for it, and that form's bound.
> - **doc-writing · right-level 1** — REQ-VET-003  states no order, and no test asserts one.

</details>

Replaced scores, on another scale (samples: `result.json`):

- `rubric-v1.md` · `claude-opus-5`: design-fit 4 · test-quality 4 · maintainability 4 · doc-fit 5

## Scope coverage

Tier B context, never part of the bar: this run's recorded diff against the triage in its ledger (README § Scope coverage).

- files outside `docs/`: 6; outside the triage: 0
- required test names carried whole: 6/6
- consultation requests recorded: 0

## Figures

Delivery — the change grader's share below excluded from spend and wall:

| agent spend | wall | turns | cache hit | diff |
|---|---|---|---|---|
| $4.30 | 14m | 8 | 90% | 8 file(s) +386/−12 |

The change grader — optional support for the human merge decision, transcript-accounted like the Agents table:

| spend | wall | cache hit |
|---|---|---|
| $0.40 | 51s | 81% |

## Change

Patch over 400 lines — too large to embed; see [`change.patch`](change.patch).

## Pipeline

### REQ-VET-003 — Staff can see which veterinarians hold each specialty

2 review rounds · 2 build-passes · grade **SKIM**

| reviewer | R1 | R2 |
| --- | --- | --- |
| **code-quality** | **✔** | · |
| **test** | ✎ (1) | **✔** |
| **security** | **✔** | · |
| **doc** | **✔** | · |

- ◇ **intake** Feature request: the vet list answers "which specialties does this vet hold", but staff also ask the inverse — "which vets hold this specialty". Two product decisions come with it, made here as the product owner: - A read-only specialty view of the existing directory is in scope; managing   veterinarians or specialties stays out of scope as before (non-goal NG-2   is unchanged). - The page is reachable by its URL alone: no navigation entry and no link   from another page is part of this request. A visible entry point may come   as a follow-up request. Add a specialty directory page: - GET /specialties.html lists every specialty the clinic knows by its stored   name, each with the veterinarians holding it. - Each veterinarian is shown by full name: first name, then last name (for   example "Helen Leary"). - A veterinarian holding no specialty appears under no specialty; the page   lists specialties, not the full vet roster. - All specialties render on one page — no pagination. Cover the new behavior with tests. These are all the product decisions; no further product answer will come during the work. Where a choice still seems open, take the narrowest reading consistent with this request and record the open question rather than waiting. · (2 decisions) · (human)
- • route-decision (route-engine)
- ◇ **prd-entry** Staff can see which veterinarians hold each specialty · (prd-expert) · ***◷ 1m***
- • route-decision (route-engine)
- ◈ **design-block** **minor** · (design) · ***◷ 1m***
- • route-decision (route-engine)
- ◆ **implement** (implementer) · ***◷ 6m***
  - ▲ **build ✓ clean** · conventions-map · build · test · format · handoff-log · autofix-audit · contracts-sync
- • review-plan (review-plan-engine)
- • route-decision (route-engine)
- ✔ **review code-quality** · **approved** · ***◷ 15s***
  - ▹ rec: specialtyList.html renders each holder in a self-closing span with a trailing space appended in the th:text expression; a th:each with a separator or a list element would avoid the trailing-space idiom. The vet list template uses the same idiom, so this is consistent and not a defect.
- ✔ **review doc** · **approved** · ***◷ 18s***
  - ▹ rec: Optional: the REQ-VET-003 PRD entry carries no `**Design:**` link, while REQ-VET-001 links to system-design.md#contracts. Adding the same link would match the sibling entry.
- ✔ **review security** · **approved** · ***◷ 30s***
- ✎ **review test** · **changes_requested** · (1 finding) · ***◷ 41s***
  - [autofix] `SpecialtyHoldersTests.java:96-127` docs/system-design.md § Scale and Load records the grouping pass (a map keyed by specialty id) for REQ-VET-003, and the brief's coverage rule asks a test per case for such a structure: empty, one, many, duplicates. The four tests cover one holder per specialty, one vet under several specialties, a vet with none, and a specialty with none. No test has two veterinarians holding the same specialty, and none passes empty specialties or empty vets. A change from groupingBy/toList to a toMap that overwrites on key collision would drop holders and every current test would stay green. Edge cases 1 and 2 in prd.md are covered; this accumulation case is not.
    - fix: Add a named test with two veterinarians holding the same specialty, asserting both full names under it in the order the vets are given. Add a named test for empty specialties and empty vets returning an empty directory. Neither adds production logic.
  - ▹ rec: radiology() is defined identically in SpecialtyHoldersTests and VetControllerTests. This is a minor drift risk and not a defect now, so it is not raised as a finding. A shared named default for Specialty would remove it the next time either file is touched.
- • route-decision (route-engine)
- ↻ **implement** (implementer · routine) ← test · (1 finding) · ***◷ 54s***
  - ▲ **build ✓ clean** · build · test · format · handoff-log · autofix-audit · contracts-sync · conventions-map
- • review-plan (review-plan-engine)
- • route-decision (route-engine)
- ✔ **review test** · **approved** · ***◷ 11s***
- • route-decision (route-engine)
- ◆ **grade SKIM** · add read-only specialty directory page
  - blast_radius — **skim** — Contained to the vet package: one new GET handler and an added constructor dependency in VetController, a new read-only repository, a pure mapper record, one template, plus PRD and design-doc additions; no sensitive paths, the shared layout is untouched, and nothing constructs VetController by hand.
  - semantic_surprise — **skim** — Read every hunk: the mapper groups held specialties by Integer id (value-equal map keys, not entity identity) and emits one entry per listed specialty with getOrDefault to an empty list, so unheld specialties appear and specialty-less vets vanish as specified; the JPQL is a static literal, Vet specialties are fetched EAGER so the cached findAll() is safe with open-in-view off, and the template escapes via th:text only.
  - test_adequacy — **skim** — SpecialtyHoldersTests asserts whole records for each PRD bullet and edge case, including the duplicate-holder accumulation case and empty inputs added in the fix round, with distinct Specialty instances sharing an id so an identity-based match would fail; the MockMvc tests check the rendered names, the unheld specialty, and the absence of any link to the page.
  - reviewer_hedging — **skim** — All four dispatched reviewers approved, test-reviewer after one fixable round that was resolved; the code-quality reviewer's stated caveat (VetRepository.findAll cache and lazy loading unread) was checked here and resolves cleanly, spot-checked citations (SpecialtyRepository.java:35, SpecialtyHoldersTests.java:131, messages.properties:21-23) resolve, and the recommendations are cosmetic.
  - scope_deviation — **skim** — Zero design revisions, consultations, and build retries; the diff delivers exactly the four Done-when bullets with no navigation entry and no management surface, the fix delta was test-only, and ordering questions the request left open are recorded in the PRD rather than decided in code.
  - why — A contained, read-only page whose one real logic point, the specialty-to-vets inversion keyed by persisted id, is correct and tested against the identity trap and the accumulation case. Nothing in the hunks surprises. A glance at SpecialtyHolders.fromVets and the template confirms it.

<details>
<summary>What the reviewers approved (from <code>handoff.jsonl</code>)</summary>

**code-quality-reviewer**

- Placement, grouping rule: the specialty-to-holders inversion lands in SpecialtyHolders.fromVets, a static pure mapper in the vet package; docs/architecture-principles.md Language Realization row 'Anti-corruption mapper' (static pure from{Source}, no injected dependency) and the 'change of representation: a view model' row assign it there; VetController only sequences two reads and a model attribute.
- Placement, full-name composition: fullName(vet) is a private helper inside the same mapper, matching the 'change of representation' row; it is not widened for test access.
- Placement, whole-set read with no pagination: recorded in docs/system-design.md Scale and Load row 'Specialty view (REQ-VET-003)'; single-pass map grouping is linear, which fits the row's stated form and bound. No row is missing, so no clarify.
- Scope: diff delivers the four acceptance bullets and both edge cases; the layout menu is untouched (grep of the diff shows no change to fragments/layout.html), so no navigation entry or link is added, matching the PRD.
- Vocabulary: Specialty, Veterinarian and 'vets' key reuse existing terms from docs/ubiquitous-language.md; template keys #{specialties}, #{vets}, #{name} exist in messages.properties (lines 21-23) and the localized bundles, so REQ-LANG-002 parity holds.
- Construction: SpecialtyHolders is an immutable record with a defensive List.copyOf in the compact constructor; no builder or wither.
- Comments: Javadoc is one-sentence purpose on public types; the identifier-matching comment explains why (separate reads, no value equality) and carries no requirement ids.
- Format: ./gradlew checkFormat reports BUILD SUCCESSFUL; the agent-definition task name checkJavaFormat does not exist in this project (gradle reports it unknown), so checkFormat was the substitute.
- Not verified in this review: cache and lazy-loading behavior of VetRepository.findAll (read only the signature at VetRepository.java:46 'Collection\<Vet> findAll() throws DataAccessException'); the build-pass record attests the tests pass.

**doc-reviewer**

- PRD boundary: docs/prd.md REQ-VET-003 paragraph is behavioral, no code names, no rationale prose, anchor  \<a id="req-vet-003">\</a>  present at prd.md:133 (grep -F 'req-vet-00').
- Coherence: every REQ-VET-003 id in docs/system-design.md Contracts rows (Vet, Specialty, SpecialtyRepository, SpecialtyHolders, VetRepository, VetController) resolves to the PRD anchor.
- Terms Veterinarian and Specialty match docs/ubiquitous-language.md (lines 50, 52); seed claim of three specialties and six veterinarians verified against src/main/resources/db/h2/data.sql lines 1-6 and 8-10.
- Contracts rows carry purpose plus source path, no field or parameter tables; the new Scale and Load section follows the new Contracts rows without a level jump.
- Name-order claim for SpecialtyRepository matches its query  ORDER BY specialty.name  in SpecialtyRepository.java:35; PRD open question on ordering is consistent with it, since the PRD states no order.

**security-reviewer**

- Injection into data access: SpecialtyRepository.findSpecialties uses a static JPQL literal ( @Query("SELECT specialty FROM Specialty specialty ORDER BY specialty.name") ) with no request-derived value; the new handler takes no request parameter at all ( String showSpecialtyDirectory(Model model)  in VetController.java).
- Cross-site scripting: specialtyList.html renders stored names only through escaping  th:text  ( th:text="${entry.specialtyName}" ,  th:text="${veterinarianName + ' '}" );  grep -rnF "th:utext" src/main/resources/templates/  returned no match, so the template matches the neighbouring escaping convention.
- Template preprocessing: the new page passes the fixed literal 'specialties' as the layout menu argument; the only  __${...}__  use is the pre-existing  th:href="@{__${link}__}"  in fragments/layout.html:31, fed by literal menu links, so no request text reaches expression evaluation.
- Mass assignment: no  @ModelAttribute ,  @RequestBody , or binder is added; the route is a read-only GET with no binding target.
- Exposed surface: the new GET /specialties.html exposes specialty names and veterinarian full names, the same data already public through /vets.html and /vets; it mutates nothing, adds no management endpoint, and SpecialtyRepository extends the bare  Repository  with a single read method annotated  @Transactional(readOnly = true) , keeping write access off the new interface (least privilege).
- Resource bound: the whole-set read is not attacker-growable because no route creates specialties or veterinarians; the bound is recorded in the new system-design § Scale and Load row, and VetRepository.findAll() is the existing  @Cacheable("vets")  method the /vets route already calls.
- Secrets and logging: the diff adds no credential, token, log statement, or exception message.
- Supply chain: build.gradle is unchanged ( git status --short build.gradle  empty), so no dependency is added; resolved runtime versions from  ./gradlew dependencies  are Spring Boot 4.1.2, spring-webmvc 7.0.10, Thymeleaf 3.1.5.RELEASE, jackson-databind 3.1.7, hibernate-core 7.4.13.Final. No NVD match was run: the absent dependency scan is the brief's listed standing gap.

**test-reviewer**

- coverage-map REQ-VET-003: all 4 Done-when bullets map to a named test (6 of 6 declared tests present); ./gradlew test --tests '*vet*' passed (BUILD SUCCESSFUL)
- Placement: the grouping rule is a pure static mapper (SpecialtyHolders.fromVets) unit-tested at that seam in SpecialtyHoldersTests; VetControllerTests keeps one representative MockMvc path plus the no-navigation check, and does not repeat the mapper's case table
- Mocking: the new SpecialtyRepository double in VetControllerTests is a hand-written lambda inside a @TestConfiguration, not a Mockito stub; the existing @MockitoBean VetRepository predates the slice. No new verify( calls in the diff
- Whole-object comparison: SpecialtyHoldersTests compares expected SpecialtyHolders records via containsExactly, with no captor or field-picking
- conventions-map walked: SpecialtyHoldersTests has 11 construction rows (5 are entity setter sequences inside named per-role helpers, 6 are SpecialtyHolders value objects built with named constants) and 1 comment (lines 52-53) that explains why the instances are fresh. VetControllerTests has 2 construction rows (radiology() and dentistry() helpers). No mystery literals: Tier 1 values are named constants, and ANY_VET_ID covers the irrelevant id
- Test bodies are straight-line, AssertJ only, names state the behavior

**test-reviewer**

- Round-1 finding resolved: the fix delta adds theSpecialtyDirectoryShouldListEveryVeterinarianHoldingTheSameSpecialtyInTheOrderGiven (SpecialtyHoldersTests.java:131, two vets under RADIOLOGY asserted in given order via containsExactly on a whole SpecialtyHolders) and theSpecialtyDirectoryShouldBeEmptyWhenThereAreNoSpecialtiesAndNoVeterinarians (empty/empty). A toMap-overwrite regression would now fail the duplicates test.
- Fix delta (git tree diff against fe0e5d2) touches only SpecialtyHoldersTests.java, 16 added test lines, no production change; it reuses existing named helpers helenHoldingRadiology() and lindaHoldingRadiologyAndSurgery() (grep -n showed them at lines 61 and 77) and Tier-1 constants HELEN_FULL_NAME and LINDA_FULL_NAME, so no new raw construction or literal.
- Style: straight-line, AssertJ only, no verify(, no mocks, behavior-stating names.
- ./gradlew test --tests '*SpecialtyHoldersTests' --tests '*VetControllerTests' passed (BUILD SUCCESSFUL).

</details>

## Agents

Totals per agent type, spend-heaviest first. Spend is the accounted (transcript-derived) figure. Wall sums compute time across transcripts; parallel agents make it exceed elapsed time. Cache hit re-derives from summed tokens, never averaged percentages.

| agent | runs | models | spend | wall | cache hit |
|---|---|---|---|---|---|
| `agent-team:feature-implementer` | 2 | opus-5-5 · sonnet-5-5 | $1.40 | 7m 57s | 93% |
| `agent-team:system-design-expert` | 1 | opus-5-5 | $0.72 | 2m 6s | 89% |
| `(parent)` | 1 | opus-5-5 | $0.68 | 14m 52s | 96% |
| `agent-team:product-requirements-expert` | 1 | opus-5-5 | $0.52 | 1m 23s | 88% |
| `agent-team:change-grader` | 1 | opus-5-5 | $0.40 | 51s | 81% |
| `agent-team:security-reviewer` | 1 | opus-5-5 | $0.34 | 36s | 80% |
| `agent-team:test-reviewer` | 2 | sonnet-5-5 | $0.30 | 58s | 82% |
| `agent-team:code-quality-reviewer` | 1 | sonnet-5-5 | $0.17 | 17s | 79% |
| `agent-team:doc-reviewer` | 1 | sonnet-5-5 | $0.15 | 21s | 85% |

<details>
<summary>Per-transcript breakdown</summary>

One row per agent transcript, spend-heaviest first. Full token and per-stage figures: `agent-costs.json`.

| agent | models | spend | wall | cache hit |
|---|---|---|---|---|
| `agent-team:feature-implementer` | opus-5-5 | $1.27 | 6m 57s | 95% |
| `agent-team:system-design-expert` | opus-5-5 | $0.72 | 2m 6s | 89% |
| `(parent)` | opus-5-5 | $0.68 | 14m 52s | 96% |
| `agent-team:product-requirements-expert` | opus-5-5 | $0.52 | 1m 23s | 88% |
| `agent-team:change-grader` | opus-5-5 | $0.40 | 51s | 81% |
| `agent-team:security-reviewer` | opus-5-5 | $0.34 | 36s | 80% |
| `agent-team:test-reviewer` | sonnet-5-5 | $0.19 | 43s | 82% |
| `agent-team:code-quality-reviewer` | sonnet-5-5 | $0.17 | 17s | 79% |
| `agent-team:doc-reviewer` | sonnet-5-5 | $0.15 | 21s | 85% |
| `agent-team:feature-implementer-routine` | sonnet-5-5 | $0.14 | 1m 0s | 78% |
| `agent-team:test-reviewer` | sonnet-5-5 | $0.11 | 14s | 81% |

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
- model requested `claude-opus-5-5`; models used: opus-5-5 · sonnet-5-5
- SUT `woditschka/spring-petclinic` at `494c4cc22073` (branch `agent-team`)
- task fingerprint `dfad163fa162236e` · `2.1.332 (Claude Code)`

Generated by `evals/summarize.py` from this folder's records — regenerate rather than edit.
