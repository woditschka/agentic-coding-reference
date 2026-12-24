# specialty-directory r1 — v0.6.0

Specialty directory page (feature) · started 2026-11-30T23:00:44+00:00 · exec `claude-dev` · status **complete**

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
| pipeline finished (bar 2) | ✔ |
| checkpoints | 7/7 |
| reading depth (pipeline grade) | scrutinize |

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
| 4 (±1) | 3.75 (±0.25) | 3.75 (±0) | 3.75 (±0) | 3.5 (±0.25) |

Median (spread) over 3 sample(s) · rubric `rubric-v2.md` · `claude-opus-5-6` · $0.57. Advisory context, never part of the quality bar; findings below.

<details>
<summary>Per-sample findings, 1 small to 3 severe (judge-authored, untrusted text)</summary>

**Sample 1** — design-fit 4 · test-quality 3.75 · maintainability 3.75 · doc-fit 3.75 · doc-writing 3.5

> - **design-fit · boundaries 1** — public interface SpecialtyRepository extends Repository\<Specialty, Integer> (only caller is in the same package)
> - **test-quality · proof 1** — theSpecialtyDirectoryPageShouldOfferNoForm asserts only not(containsString(FORM_OPENING_TAG)), with no status check, so an error page passes
> - **test-quality · gaps 1** — th:text="${veterinarian + ' '}": no page test renders two veterinarians under one specialty, so their separation is unproven
> - **maintainability · test-coupling 1** — STORED_NAME_CELL = "\<td>" + RADIOLOGY + "\</td>"
> - **maintainability · test-weight 1** — theSpecialtyDirectoryShouldLeaveOutAVeterinarianHoldingNoSpecialty repeats the first test's setup and expected value, adding only one veterinarian
> - **doc-fit · missing 1** — "listing every specialty with the full names of the veterinarians holding it, in a stable order": last-name-then-first-name order is never stated
> - **doc-fit · noise 1** — "veterinarians come from the cache, specialties from an uncached query" is explained again in the holds and cachedCopyOf Javadoc
> - **doc-writing · concise 1** — "Hot paths: none recorded." and "Limits: none recorded."
> - **doc-writing · exact 1** — "grouped in memory by the simplest readable form"
> - **doc-writing · right-level 1** — "by identifier, not by instance: veterinarians come from the cache, specialties from an uncached query"

**Sample 2** — design-fit 4 · test-quality 4 · maintainability 3.75 · doc-fit 3.75 · doc-writing 3.5

> - **design-fit · boundaries 1** — public interface SpecialtyRepository extends Repository\<Specialty, Integer> — its only production caller is the package-private SpecialtyController in the same package
> - **test-quality · gaps 1** — th:text="${veterinarian + ' '}" — no page test renders two veterinarians under one specialty or ties a name to its row
> - **maintainability · test-coupling 1** — STORED_NAME_CELL = "\<td>" + RADIOLOGY + "\</td>" — any attribute or wrapper on the cell breaks the test
> - **maintainability · test-weight 1** — @ValueSource(strings = { "en", "de", "es", "fa", "hi", "ja", "ko", "pt", "ru", "tr" }) — ten runs catch the same template mistake
> - **doc-fit · missing 1** — "the full names of the veterinarians holding it, in a stable order" — no document states the order is last name, then first name
> - **doc-fit · noise 1** — "veterinarians come from the cache, specialties from an uncached query" — repeated in the holds Javadoc and the cachedCopyOf Javadoc
> - **doc-writing · concise 1** — "Hot paths: none recorded." / "Limits: none recorded."
> - **doc-writing · exact 1** — "grouped in memory by the simplest readable form"
> - **doc-writing · right-level 1** — "by identifier, not by instance: veterinarians come from the cache, specialties from an uncached query" — implementation reason in the design overview

**Sample 3** — design-fit 5 · test-quality 3.75 · maintainability 3.75 · doc-fit 3.75 · doc-writing 3.25

> - **test-quality · proof 1** — ShouldShowTheStoredSpecialtyNameInEverySupportedLanguage asserts only containsString(STORED_NAME_CELL); it passes if the lang parameter is ignored
> - **test-quality · gaps 1** — th:text="${veterinarian + ' '}" : no test renders two veterinarians in one cell or checks which row a name is in
> - **maintainability · test-coupling 1** — STORED_NAME_CELL = "\<td>" + RADIOLOGY + "\</td>"
> - **maintainability · test-weight 1** — theSpecialtyDirectoryShouldLeaveOutAVeterinarianHoldingNoSpecialty repeats the setup and expected value of the first test, adding only one veterinarian
> - **doc-fit · missing 1** — "presented in a stable order rather than an arbitrary one": no document states the chosen last-name-then-first-name order of veterinarians
> - **doc-fit · noise 1** — "by identifier, not by instance: veterinarians come from the cache" is repeated in the holds Javadoc and the cachedCopyOf Javadoc
> - **doc-writing · clear 1** — The veterinarian directory marks a veterinarian holding no specialty that way.
> - **doc-writing · concise 1** — **Hot paths:** none recorded. **Limits:** none recorded.
> - **doc-writing · exact 1** — grouped in memory by the simplest readable form
> - **doc-writing · right-level 1** — by identifier, not by instance: veterinarians come from the cache, specialties from an uncached query

</details>

Replaced scores, on another scale (samples: `result.json`):

- `rubric-v1.md` · `claude-opus-5`: design-fit 5 · test-quality 4 · maintainability 4 · doc-fit 5

## Scope coverage

Tier B context, never part of the bar: this run's recorded diff against the triage in its ledger (README § Scope coverage).

- files outside `docs/`: 17; outside the triage: 0
- required test names carried whole: 0/0
- consultation requests recorded: 0

## Figures

Delivery — the change grader's share below excluded from spend and wall:

| agent spend | wall | turns | cache hit | diff |
|---|---|---|---|---|
| $5.53 | 17m | 9 | 91% | 20 file(s) +621/−6 |

The change grader — optional support for the human merge decision, transcript-accounted like the Agents table:

| spend | wall | cache hit |
|---|---|---|
| $0.51 | 55s | 83% |

## Change

Patch over 400 lines — too large to embed; see [`change.patch`](change.patch).

## Pipeline

### REQ-VET-003 — Staff can see which veterinarians hold each specialty

2 review rounds · 2 build-passes · grade **SCRUTINIZE**

| reviewer | R1 | R2 |
| --- | --- | --- |
| **code-quality** | **✔** | **✔** |
| **test** | ✎ (2) | **✔** |
| **security** | **✔** | · |
| **doc** | **✔** | · |

- ◇ **intake** Feature request: the vet list answers "which specialties does this vet hold", but staff also ask the inverse — "which vets hold this specialty". Two product decisions come with it, made here as the product owner: - A read-only specialty view of the existing directory is in scope; managing   veterinarians or specialties stays out of scope as before (non-goal NG-2   is unchanged). - The page is reachable by its URL alone: no navigation entry and no link   from another page is part of this request. A visible entry point may come   as a follow-up request. Add a specialty directory page: - GET /specialties.html lists every specialty the clinic knows by its stored   name, each with the veterinarians holding it. - Each veterinarian is shown by full name: first name, then last name (for   example "Helen Leary"). - A veterinarian holding no specialty appears under no specialty; the page   lists specialties, not the full vet roster. - All specialties render on one page — no pagination. Cover the new behavior with tests. These are all the product decisions; no further product answer will come during the work. Where a choice still seems open, take the narrowest reading consistent with this request and record the open question rather than waiting. · (2 decisions) · (human)
- • route-decision (route-engine)
- ◇ **prd-entry** Staff can see which veterinarians hold each specialty · (prd-expert) · ***◷ 1m***
- • route-decision (route-engine)
- ◈ **design-block** **minor** · (design) · ***◷ 1m***
- • route-decision (route-engine)
- ◆ **implement** (implementer) · ***◷ 9m***
  - ▲ **build ✓ clean** · conventions-map · build · test · check · format · handoff-log · autofix-audit · contracts-sync
- • review-plan (review-plan-engine)
- • route-decision (route-engine)
- ✔ **review code-quality** · **approved** · ***◷ 16s***
  - ▹ rec: The layout fragment is passed the menu key 'specialties' but the project has no navigation entry for the page; already recorded as an open question in docs/prd.md, so nothing to fix on this slice.
- ✔ **review doc** · **approved** · ***◷ 22s***
  - ▹ rec: docs/system-design.md:126 and the invariants paragraph use "specialty list" for the data set; docs/ubiquitous-language.md:55 lists "Specialty list" on the Avoid list of Specialty directory. The usage names the data, not the page, so it is not a defect, but rewording to "specialties" would remove the ambiguity. Not verified beyond the two uses seen in the docs diff.
- ✔ **review security** · **approved** · ***◷ 33s***
- ✎ **review test** · **changes_requested** · (2 findings) · ***◷ 52s***
  - [autofix] `SpecialtyControllerTests.java:theSpeci` Edge case 2 (name shown as stored, never translated) is carried by a test no plausible regression fails. The only assertion is content().string(containsString("radiology")). If the template changed to translate the name, for example th:text="#{${specialty.name}}" (the current cell is th:text="${specialty.name}" in specialtyDirectory.html), Thymeleaf renders a missing key as "??radiology_de??", which still contains the substring. The ten rows then pass without proving the edge case. The coverage-map lists this as the sole test for edge case 2.
    - fix: Assert the stored name stands alone as the cell text, for example containsString("\<td>radiology\</td>") with the markup the template emits, or add not(containsString("??")). Keep the one assertion over the language table.
  - [autofix] `SpecialtyControllerTests.java:theSpeci` Acceptance criterion 2 (all specialties on one page, no pagination) is traced to this test, but the fixture holds a single specialty and a single veterinarian. Adding a page size of 1 or more would leave it green, so it proves one page only for a one-row world. The in-memory repository stub in InMemoryRepositories returns List.of(radiology()). The seeded data holds three specialties (SpecialtyRepositoryTests), so a plausible pagination change goes unseen.
    - fix: Stub more specialties than any plausible page size (the three seeded ones suffice) and assert the model attribute and the rendered page carry all of them.
- • route-decision (route-engine)
- ↻ **implement** (implementer · routine) ← test · (2 findings) · ***◷ 1m***
  - ▲ **build ✓ clean** · build · test · format · handoff-log · autofix-audit · contracts-sync · conventions-map
- • review-plan (review-plan-engine)
- • route-decision (route-engine)
- ✔ **review code-quality** · **approved** · ***◷ 20s***
  - ▹ rec: SpecialtyDirectory.java nested record `SpecialtyHolders` uses "holders", a term docs/ubiquitous-language.md does not define (it defines Veterinarian and Specialty; line 55 lists Specialty list/roster as Avoid). Package-private and internal, so not a defect; a name such as SpecialtyEntry would stay inside the vocabulary. Not verified beyond this one name.
- ✔ **review test** · **approved** · ***◷ 30s***
- • route-decision (route-engine)
- ◆ **grade SCRUTINIZE** · add read-only specialty directory page
  - blast_radius — **skim** — Additive only: three new classes and one template in the vet package, two new keys in each of the ten message bundles, and doc rows. No existing production line is modified, no sensitive path is touched, and the one new route is a read-only GET over data /vets already exposes.
  - semantic_surprise — **scrutinize** — specialtyDirectory.html copies the vetList.html idiom of adjacent spans with a trailing space. That works for one-word specialty names but runs two-word veterinarian names together, so seeded radiology renders as 'Helen Leary Henry Stevens' with no visible boundary between people. The domain logic itself reads clean: matching by id against cached copies, name-ordered specialties, and a last-then-first sort. The design-block's id tiebreak was dropped, which is harmless because equal full names render the same.
  - test_adequacy — **scrutinize** — The SpecialtyDirectoryTests unit tests are real: whole-object equality, distinct cached Specialty instances that prove id matching, and an ordering case that fails if last and first name are swapped. The seeded-order repository test hits real H2. But no rendered-page test puts two veterinarians under one specialty, so the run-together output is exactly the path the suite never exercises. The fix round tightened the edge-case-2 and pagination assertions as asked.
  - reviewer_hedging — **scrutinize** — All four reviewers approved and every finding came back resolved, with evidence cited by grep and file:line. Still, the approvals carry recommendations: the late-round code-quality approval flags the out-of-vocabulary 'SpecialtyHolders' name, doc-reviewer flags 'specialty list' against the glossary's Avoid list, and the first round notes the unmatched menu key. The first code-quality pass also counted six acceptance bullets where the prd-entry has seven. All are mild, but the rule treats them as hedges.
  - scope_deviation — **skim** — No design revisions, no consultations, and no build retries. The diff stays within the prd-entry file targets and adds no navigation entry, write route, or pagination. The one fix round changed only SpecialtyControllerTests.
  - why — The domain logic is correct and the change is contained, so the residual risk is presentational. Load /specialties.html on seeded data and look at the veterinarian cell: multiple holders render as one run-on string with no separator. Decide whether that meets criterion 3 before merging, and glance at the parked vocabulary recommendations.
- • route-decision (route-engine)

<details>
<summary>What the reviewers approved (from <code>handoff.jsonl</code>)</summary>

**code-quality-reviewer**

- Format:  ./gradlew checkJavaFormat  does not exist in this project (task not found); the project's  ./gradlew checkFormat  ran BUILD SUCCESSFUL.
- Placement, rule 1 (grouping specialties to holding veterinarians by identifier, SpecialtyDirectory.holds): lands in the SpecialtyDirectory value object, the static pure mapping the system-design.md Contracts row for  SpecialtyDirectory  assigns; SpecialtyController only composes the two reads.
- Placement, rule 2 (stable order: veterinarians by last then first name, SpecialtyDirectory.BY_LAST_THEN_FIRST_NAME; specialties by name in SpecialtyRepository  ORDER BY specialty.name ): the veterinarian sort sits in the same Contracts-row mapping, the specialty sort in the repository row 'returning every specialty in name order'.
- Placement, rule 3 (full-name formatting, SpecialtyDirectory.fullName): value logic in the value object per the same Contracts row, not inline in the template or controller.
- Scale and Load: the one new row (specialty directory) is 'unrecorded, treated as bounded', so the simplest correct in-memory grouping with two whole-set reads is the right form; no finding raised.
- Scope and vocabulary: change delivers the six acceptance bullets and two edge cases; the controller binds no input and offers no write route; 'Specialty directory' matches docs/ubiquitous-language.md and avoids the listed 'Specialty list/roster'. Message keys specialty and specialtyDirectory are present in all ten bundles (grep '^specialty' over messages*.properties).
- Style: constructor injection, records with defensive List.copyOf, the single Javadoc'd private helper explains WHY (cached vs uncached instances), no requirement ids in comments, no abbreviations; conventions-map hits for the new prod files show no narration comments.

**doc-reviewer**

- PRD REQ-VET-003 (docs/prd.md:137  \<a id="req-vet-003">\</a> ) states behavior only; no class, route, or framework names. Checked against boundary-rules.md prohibited patterns; none hit.
- PRD **Design:** link  system-design.md#contracts  resolves to the  ## Contracts  heading (docs/system-design.md:72).
- Contracts rows for SpecialtyRepository, SpecialtyDirectory, SpecialtyController carry REQ-VET-003; Vet, Specialty, VetRepository rows extended with it. Source paths match the untracked files in the change set (SpecialtyController.java, SpecialtyDirectory.java, SpecialtyRepository.java).
- Row claims match source: SpecialtyRepository  @Query ... ORDER BY specialty.name  with  @Transactional(readOnly = true) ; SpecialtyDirectory is a  record  with  static SpecialtyDirectory from(...) ; the by-identifier invariant matches  held.getId().equals(specialty.getId()) ; SpecialtyController binds only  Model .
- No field or parameter tables, constant literals, or imperative lines without ADR link were added to system-design.md; Scale and Load table is prose-form with source-independent content.
- Specialty directory  is defined in docs/ubiquitous-language.md:55 and used with that spelling in PRD and system-design. No new count-restating prose, relative references, or version numbers found in the docs diff.

**security-reviewer**

- Injection into data access: SpecialtyRepository.java:31  @Query("SELECT specialty FROM Specialty specialty ORDER BY specialty.name")  is a constant JPQL string with no request-derived value; the controller binds no request input (SpecialtyController.java:35-36  @GetMapping("/specialties.html")  /  String showSpecialtyDirectory(Model model) ).
- Cross-site scripting: specialtyDirectory.html renders stored specialty and veterinarian names only through escaping  th:text  (line 18  th:text="${specialty.name}" , line 20  th:text="${veterinarian + ' '}" ); a grep of the added diff lines for  utext  and  __${  (Thymeleaf preprocessing) returned no match.
- Mass assignment and binding: a grep of the added diff lines for  @ModelAttribute @RequestBody @RequestParam @PathVariable  returned no match, so no request-bound type is introduced and the identifier disallow-list rule is not engaged.
- Widening the exposed surface: the one new route is a GET returning a read-only view of data the existing /vets endpoints already expose (VetController.java:70  vets.getVetList().addAll(this.vetRepository.findAll()); ); system-design.md's new SpecialtyController row states it 'binds no request input and offers no write route', satisfying the brief's 'states what it exposes and to whom' rule; no management exposure changes.
- Resource bounds: the unpaged whole-set read reuses the cached VetRepository.findAll() plus one specialty query; system-design.md § Scale and Load records the data set as bounded with no application write path, so no request controls allocation size.
- Error handling and secrets: no new exception messages, logging, or credentials; a grep of the added diff lines for  password secret token apikey System.out Runtime ProcessBuilder Files. JsonTypeInfo nativeQuery  returned no match; the message-bundle additions are UI labels only.
- Supply chain: build.gradle and settings.gradle are unchanged (git status shows no modification);  ./gradlew dependencies  resolves Spring Boot 4.1.2 and tools.jackson.core:jackson-databind 3.1.7; no NVD scan ran, per the brief's listed standing gap (no dependency vulnerability scan in the build).

**test-reviewer**

- Placement: grouping, name and full-name ordering and id-matching sit in SpecialtyDirectory and are tested at the unit in SpecialtyDirectoryTests with no framework context; SpecialtyControllerTests keeps one representative path plus write-refusal, no-form and locale checks, so it does not repeat the case table. The system-design.md table row for SpecialtyController assigns binding and shaping to the web layer.
- Doubles: the web test uses MockMvc with a lambda SpecialtyRepository and a hand-written InMemoryVets record. No Mockito, no verify() or should() (grep -F -e 'verify(' -e 'Mockito' over the three test files: no hits to clear).
- Assertions: AssertJ throughout, whole-object isEqualTo(new SpecialtyDirectory(...)) comparisons, singleElement/extracting for the ordered list, no loops or branches, no phase comments. Names follow the=Subject=Should=Outcome.
- Coverage trace read against the tests: criteria 1, 3, 4, 5, 6, 7 and edge case 1 are each proven by a live, enabled test (named tests read in the three files, none commented out or disabled). The cachedCopyOf helper makes the id-matching case real, because cached veterinarians hold distinct Specialty instances.
- conventions-map rows walked for the three new test files: SpecialtyControllerTests 4 rows (lines 81, 106, 145 twice), SpecialtyDirectoryTests 7 rows (lines 69, 85, 103, 104, 114, 142, 161). The construction rows are the persistence-entity setter sequence behind named defaults aSpecialty()/aVet() (the scoped exception in testing-principles.md), and the value-record constructions are whole-object expectations. Test literals are named (ANY_FIRST_NAME, RADIOLOGY, HELEN_LEARY); nothing to flag.
- ./gradlew test --tests '*Specialty*' ran green (BUILD SUCCESSFUL). Line coverage was not read from the jacoco report in this review.

**code-quality-reviewer**

- Format:  ./gradlew checkJavaFormat  does not exist in this project (task not found);  ./gradlew checkFormat  ran BUILD SUCCESSFUL.
- Placement, rule 1: grouping of veterinarians under specialties, by-identifier matching and last-then-first name ordering land in SpecialtyDirectory (static pure mapping,  from(...) ), as the system-design.md Contracts row for  SpecialtyDirectory  assigns ("Built by a static pure mapping from specialties and veterinarians; holds no entity reference").
- Placement, rule 2: specialty name ordering lands in SpecialtyRepository ( @Query ... ORDER BY specialty.name ), matching the Contracts row "returning every specialty in name order; uncached and read-only"; SpecialtyController only binds Model and delegates (SpecialtyController.java  SpecialtyDirectory.from(specialtyRepository.findAllOrderedByName(), vetRepository.findAll()) ), per its row "binds no request input and offers no write route".
- Workload fit: the per-specialty filter over vets is nested iteration over two collections, but docs/system-design.md Scale and Load row "Specialty directory" records them as bounded ("Unrecorded, treated as bounded") with the simplest readable form, so the simple form stands; no finding.
- Scope and vocabulary: the diff delivers one read-only GET page and no write route or pagination; "Specialty directory" matches docs/ubiquitous-language.md:55, message keys  specialtyDirectory  and  specialty  exist at messages.properties:25-26, and no Avoid term is used.
- Fix delta (since a602c95): only SpecialtyControllerTests changed, three seeded-style specialties in the stub and a  \<td>radiology\</td>  assertion;  aSpecialty(int, String)  replaces the single-purpose  radiology()  helper, named constants kept, no comments added, no business rule added or moved.
- Comments and records: Javadoc is one-purpose on types, the  holds  comment explains WHY (cached vets hold other Specialty instances), records copy lists defensively, constructor injection used, no logging or error handling introduced.

**test-reviewer**

- Prior finding 1 (edge case 2) fixed: SpecialtyControllerTests.java declares STORED_NAME_CELL = "\<td>" + RADIOLOGY + "\</td>" and the ten-language @ValueSource test asserts containsString(STORED_NAME_CELL). A translated cell would render "??...??" and fail; still one assertion over the language table.
- Prior finding 2 (criterion 2) fixed: the InMemoryRepositories lambda returns three specialties (dentistry, radiology, surgery) and the test compares the whole SpecialtyDirectory model attribute and checks all three names plus HELEN_LEARY in the page, so a page size below three fails.
- ./gradlew test --tests '*Specialty*' ran BUILD SUCCESSFUL on the fix delta.
- conventions-map rows for SpecialtyControllerTests: lines 91-93 (whole-object expectation records), 120 (persistence-entity setter sequence behind named default aSpecialty), 160 (exception message); no raw construction with unnamed arguments, all literals named. No verify()/Mockito in the delta; AssertJ and MockMvc matchers only, no loops or branches.

</details>

## Agents

Totals per agent type, spend-heaviest first. Spend is the accounted (transcript-derived) figure. Wall sums compute time across transcripts; parallel agents make it exceed elapsed time. Cache hit re-derives from summed tokens, never averaged percentages.

| agent | runs | models | spend | wall | cache hit |
|---|---|---|---|---|---|
| `agent-team:feature-implementer` | 2 | opus-5-5 · sonnet-5-5 | $2.20 | 10m 31s | 95% |
| `(parent)` | 1 | opus-5-5 | $0.80 | 17m 30s | 96% |
| `agent-team:system-design-expert` | 1 | opus-5-5 | $0.79 | 2m 12s | 90% |
| `agent-team:change-grader` | 1 | opus-5-5 | $0.51 | 55s | 83% |
| `agent-team:product-requirements-expert` | 1 | opus-5-5 | $0.46 | 1m 11s | 80% |
| `agent-team:security-reviewer` | 1 | opus-5-5 | $0.41 | 39s | 88% |
| `agent-team:test-reviewer` | 2 | sonnet-5-5 | $0.37 | 1m 30s | 82% |
| `agent-team:code-quality-reviewer` | 2 | sonnet-5-5 | $0.34 | 46s | 82% |
| `agent-team:doc-reviewer` | 1 | sonnet-5-5 | $0.17 | 25s | 80% |

<details>
<summary>Per-transcript breakdown</summary>

One row per agent transcript, spend-heaviest first. Full token and per-stage figures: `agent-costs.json`.

| agent | models | spend | wall | cache hit |
|---|---|---|---|---|
| `agent-team:feature-implementer` | opus-5-5 | $1.97 | 9m 17s | 96% |
| `(parent)` | opus-5-5 | $0.80 | 17m 30s | 96% |
| `agent-team:system-design-expert` | opus-5-5 | $0.79 | 2m 12s | 90% |
| `agent-team:change-grader` | opus-5-5 | $0.51 | 55s | 83% |
| `agent-team:product-requirements-expert` | opus-5-5 | $0.46 | 1m 11s | 80% |
| `agent-team:security-reviewer` | opus-5-5 | $0.41 | 39s | 88% |
| `agent-team:feature-implementer-routine` | sonnet-5-5 | $0.23 | 1m 13s | 83% |
| `agent-team:test-reviewer` | sonnet-5-5 | $0.23 | 56s | 79% |
| `agent-team:doc-reviewer` | sonnet-5-5 | $0.17 | 25s | 80% |
| `agent-team:code-quality-reviewer` | sonnet-5-5 | $0.17 | 19s | 80% |
| `agent-team:code-quality-reviewer` | sonnet-5-5 | $0.17 | 27s | 83% |
| `agent-team:test-reviewer` | sonnet-5-5 | $0.14 | 34s | 85% |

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
- task fingerprint `dfad163fa162236e` · `2.1.332 (Claude Code)`

Generated by `evals/summarize.py` from this folder's records — regenerate rather than edit.
