# specialty-directory r2 — v0.8.2

Specialty directory page (feature) · started 2026-12-31T19:21:06+00:00 · exec `claude-dev` · status **complete** · router `feature-complete`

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
| oracle | ✔ 6/6 passed |
| suite (post-agent) | ✔ |
| suite (pristine baseline) | ✔ |
| pipeline finished (bar 2) | ✔ |
| checkpoints | 9/9 |
| reading depth (pipeline grade) | scrutinize |

The pipeline grade estimates how much human review the change deserves before merge — advisory context from the harness's change grader (read from the ledger's `grader-verdict` record), never part of the bar.

- ✔ `theSpecialtyDirectoryShouldLeaveOutAVetHoldingNoSpecialty` — passed
- ✔ `theSpecialtyDirectoryShouldListEverySeededSpecialty` — passed
- ✔ `theSpecialtyDirectoryShouldNameEachVetUnderItsOwnSpecialty` — passed
- ✔ `theSpecialtyDirectoryShouldNameTheVetsHoldingEachSpecialty` — passed
- ✔ `theSpecialtyDirectoryShouldRender` — passed
- ✔ `theVetDirectoryShouldRenderTheSeededVets` — passed

## Checkpoints

The kind's graded ladder, derived from the recorded facts — context only, outside the quality bar (bench README § Checkpoints).

- ✔ `agent complete`
- ✔ `change produced`
- ✔ `suite green`
- ✔ `theSpecialtyDirectoryShouldLeaveOutAVetHoldingNoSpecialty`
- ✔ `theSpecialtyDirectoryShouldListEverySeededSpecialty`
- ✔ `theSpecialtyDirectoryShouldNameEachVetUnderItsOwnSpecialty`
- ✔ `theSpecialtyDirectoryShouldNameTheVetsHoldingEachSpecialty`
- ✔ `theSpecialtyDirectoryShouldRender`
- ✔ `theVetDirectoryShouldRenderTheSeededVets`

## Judge (advisory)

| design-fit | test-quality | maintainability | doc-fit | doc-writing |
|---|---|---|---|---|
| 5 (±0) | 4 (±0) | 3.75 (±1) | 3.75 (±0) | 3.25 (±0.25) |

Median (spread) over 3 sample(s) · rubric `rubric-v2.md` · `claude-opus-5-6` · $0.59. Advisory context, never part of the quality bar; findings below.

<details>
<summary>Per-sample findings, 1 small to 3 severe (judge-authored, untrusted text)</summary>

**Sample 1** — design-fit 5 · test-quality 4 · maintainability 3.75 · doc-fit 3.75 · doc-writing 3.5

> - **test-quality · gaps 1** — th:replace="~{fragments/layout :: layout (~{::body},'vets')}" and th:text="#{specialties}": no test checks the active menu or labels
> - **maintainability · surprise 1** — @RegisterReflection(classes = { SpecialtyDirectory.class, SpecialtyDirectory.Entry.class } on the controller, while PetClinicRuntimeHints is the documented home of reflection hints
> - **maintainability · test-coupling 1** — contains("\<td>\<ul>\<li>Rafael Ortega\</li>\</ul>\</td>")
> - **doc-fit · stale 1** — Controllers depend on repositories directly, and business rules live in controllers and validators.
> - **doc-fit · noise 1** — "is reached by its address alone", repeated in the no-link criterion and in "keeps it reachable by its address alone"
> - **doc-writing · clear 1** — The framing is confirmed: this is a demonstration rather than a product (2026-07-31), which settles the Context and Non-Goals framing.
> - **doc-writing · exact 1** — In-memory grouping into a request-private  SpecialtyDirectory , unpaged; simplest readable form
> - **doc-writing · right-level 1** — The proposed gap sentence is: " Pet  holds its  PetType , and  Vet  its  Specialty  values, as object references..."

**Sample 2** — design-fit 5 · test-quality 4 · maintainability 2.75 · doc-fit 3.75 · doc-writing 3.25

> - **test-quality · gaps 1** — No test covers the labels  #{specialties} ,  #{name} ,  #{vets}  or the  @RegisterReflection  hint
> - **maintainability · surprise 1** — @RegisterReflection(classes = { SpecialtyDirectory.class, SpecialtyDirectory.Entry.class } on the web controller, explained only by a comment, apart from PetClinicRuntimeHints
> - **maintainability · test-coupling 2** — assertThat(rowOf("surgery", page)).contains("\<td>\<ul>\<li>Rafael Ortega\</li>\</ul>\</td>"); also  \<li>Helen Leary\</li> ,  page.split("\</tr>")  and  "\<td>" + specialty.getName() + "\</td>"
> - **doc-fit · stale 1** — Controllers depend on repositories directly, and business rules live in controllers and validators.
> - **doc-fit · noise 1** — Reached "by its address alone" stands in the PRD prose and open question, and again as the no-link acceptance bullet
> - **doc-writing · clear 1** — Whether to amend the brief is the owner's. The proposed change moves the *Value object* row to *In force*.
> - **doc-writing · concise 1** — The framing is confirmed: this is a demonstration rather than a product (2026-07-31), which settles the Context and Non-Goals framing.
> - **doc-writing · exact 1** — Unrecorded, treated as bounded ... unpaged; simplest readable form
> - **doc-writing · right-level 1** — The proposed gap sentence is: " Pet  holds its  PetType , and  Vet  its  Specialty  values, as object references..."

**Sample 3** — design-fit 5 · test-quality 4 · maintainability 3.75 · doc-fit 3.75 · doc-writing 3.25

> - **test-quality · gaps 1** — @RegisterReflection(classes = { SpecialtyDirectory.class, SpecialtyDirectory.Entry.class } has no test proving the hint is registered
> - **maintainability · surprise 1** — // The template reads these records reflectively, which a native image must be told. (hint sits on the controller, not in PetClinicRuntimeHints)
> - **maintainability · test-coupling 1** — assertThat(rowOf("surgery", page)).contains("\<td>\<ul>\<li>Rafael Ortega\</li>\</ul>\</td>")
> - **doc-fit · stale 1** — Controllers depend on repositories directly, and business rules live in controllers and validators.
> - **doc-fit · noise 1** — "is reached by its address alone", repeated in the no-link acceptance bullet and in "keeps it reachable by its address alone"
> - **doc-writing · clear 1** — The specialty directory reads specialties uncached beside the cached veterinarians, so such a change can appear there in part.
> - **doc-writing · concise 1** — The framing is confirmed: this is a demonstration rather than a product (2026-07-31), which settles the Context and Non-Goals framing.
> - **doc-writing · exact 1** — In-memory grouping into a request-private  SpecialtyDirectory , unpaged; simplest readable form
> - **doc-writing · right-level 1** — The proposed gap sentence is: " Pet  holds its  PetType , and  Vet  its  Specialty  values, as object references

</details>

## Scope coverage

Tier B context, never part of the bar: this run's recorded diff against the triage in its ledger (README § Scope coverage).

- files outside `docs/`: 8; outside the triage: 0
- required test names carried whole: 0/0
- consultation requests recorded: 0

## Figures

Delivery — the change grader's share below excluded from spend and wall:

| agent spend | wall | turns | cache hit | diff |
|---|---|---|---|---|
| $8.49 | 21m | 21 | 86% | 11 file(s) +456/−19 |

The change grader — optional support for the human merge decision, transcript-accounted like the Agents table:

| spend | wall | cache hit |
|---|---|---|
| $0.54 | 32s | 72% |

## Change

Patch over 400 lines — too large to embed; see [`change.patch`](change.patch).

## Pipeline

### REQ-VET-003 — Staff can see which veterinarians hold each specialty

3 review rounds · 3 build-passes · grade **SCRUTINIZE**  
*ladder round 3 of 4 · critical-only*

| reviewer | R1 | R2 | R3 |
| --- | --- | --- | --- |
| **code-quality** | **✔** | **✔** | **✔** |
| **test** | ✎ (3) | ✎ (1) | **✔** |
| **security** | **✔** | · | · |
| **doc** | ✎ (3) | **✔** | · |

- ◇ **intake** Feature request: the vet list answers "which specialties does this vet hold", but staff also ask the inverse — "which vets hold this specialty". Two product decisions come with it, made here as the product owner: - A read-only specialty view of the existing directory is in scope; managing   veterinarians or specialties stays out of scope as before (non-goal NG-2   is unchanged). - The page is reachable by its URL alone: no navigation entry and no link   from another page is part of this request. A visible entry point may come   as a follow-up request. Add a specialty directory page: - GET /specialties.html lists every specialty the clinic knows by its stored   name, each with the veterinarians holding it. - Each veterinarian is shown by full name: first name, then last name (for   example "Helen Leary"). - A veterinarian holding no specialty appears under no specialty; the page   lists specialties, not the full vet roster. - All specialties render on one page — no pagination. Cover the new behavior with tests. These are all the product decisions; no further product answer will come during the work. Where a choice still seems open, take the narrowest reading consistent with this request and record the open question rather than waiting. · (2 decisions) · (human)
- ◇ **prd-entry** Staff can see which veterinarians hold each specialty · (prd-expert) · ***◷ 52s***
- ◈ **design-block** **minor** · (design) · ***◷ 1m***
- ◆ **implement** (implementer · routine) · ***◷ 6m***
  - ▲ **build ✓ clean** · check-dependencies · check-format · lint · test · build · handoff-log · autofix-audit · contracts-sync · conventions-map
- • review-plan (review-plan-engine)
- ✔ **review security** · **approved** · ***◷ 22s***
- ✔ **review code-quality** · **approved** · ***◷ 42s***
  - ▹ rec: Native hints now have two homes: PetClinicRuntimeHints.java:33-35 calls `hints.reflection().registerType(...)`, while SpecialtyDirectoryController.java:14 uses `@RegisterReflection`. A reader auditing hints from the registrar, which docs/system-design.md § Contracts names as the place that 'Registers reflection and resource hints', will not find this one. The annotation sits well beside the template that needs it; a mention in the `SpecialtyDirectoryController` or `PetClinicRuntimeHints` row would close the gap.
  - ▹ rec: SpecialtyDirectory.Entry(String specialty, ...) holds a specialty's name in a component named like the `Specialty` type used in the same file. `specialtyName` would read unambiguously at the use sites, including the template's `entry.specialty`.
- ✎ **review doc** · **changes_requested** · (3 findings) · ***◷ 49s***
  - [clarify] `ubiquitous-language.md:37` The provenance header reads 'Every term here was extracted from persisted types ... during the bootstrap survey. A human has confirmed it as canonical.' This change adds the Specialty directory entry (docs/ubiquitous-language.md:55), which the survey did not extract and which carries no mark. The prd-entry notes say the term 'awaits the owner's confirmation'. A reader therefore takes the definition and its Avoid list as survey-derived and human-confirmed. Scope the header to the survey's terms and mark the new entry for what it is: the request states the name 'specialty directory page' (documentation-standards § When Editing a Derived Brief: confirmed as written, with the intake date); the Avoid list was not stated by the owner.
  - [clarify] `system-design.md:8` The added provenance sentence reads '`REQ-VET-003` is the exception: the owner stated it (confirmed 2026-12-31), and the lines describing the specialty directory record its design.' documentation-standards § Describe the Current State: 'Provenance appears in mark form only, never as a sentence on who stated a line or when.' Keep the `(confirmed 2026-12-31)` mark and drop 'the owner stated it', for example: 'The lines describing `REQ-VET-003` (confirmed 2026-12-31) record its design.' Not autofix: the edit touches a provenance mark and a REQ-ID.
  - [clarify] `architecture-principles.md:100` This slice makes a brief claim false. 'Value object' sits under '### Available, not currently used' (lines 94, 100), but SpecialtyDirectory is a record value object (SpecialtyDirectory.java, docs/system-design.md Contracts). The recorded gap at line 72, '`Pet` holds its `PetType` as an object reference, though `PetType` has its own repository', now also describes Vet and Specialty, since SpecialtyRepository is added. A later agent reads the pattern as unused and the gap as Pet-only. The design-block notes name both but record them in no durable document. The brief's wording is the owner's to approve: record the proposed change as an open point in docs/system-design.md § Open Questions from the Survey; that record settles this finding.
- ✎ **review test** · **changes_requested** · (3 findings) · ***◷ 1m***
  - [autofix] `WhenYouArrangeVetsBySpecialtyTest.java` No test gives one specialty two holders, which is the 'many' class of the feature's main question (testing-principles § Coverage and § Edge Case and Boundary Testing, Amount). Checked by reading all five tests in this file and the three in SpecialtyDirectoryTest.java: every expected veterinarian list and every rendered cell has at most one name. Adding `.limit(1)` after `.filter(vet -> holds(vet, specialty))` (SpecialtyDirectory.java:31) would therefore pass the suite while the directory hides every holder but one. The same holds for the template loop (specialtyDirectory.html:21, `th:each="veterinarian : ${entry.veterinarians}"`), where no page assertion expects a second item.
    - fix: Add theDirectoryShouldShowEveryVetHoldingASpecialty: two vets hold one specialty, assert the single Entry carries both names without asserting an order (usingRecursiveComparison().ignoringCollectionOrder(), or extracting the names with containsExactlyInAnyOrder). In thePageShouldShowEachSpecialtyWithTheVetsHoldingIt, give one specialty a second holder and assert both list items appear in that specialty's cell, again without depending on order. Add the new test to criterion 1 in the build-pass coverage trace.
  - **[blocked]** `WhenYouArrangeVetsBySpecialtyTest.java` The rule that holdings match by stored id across separate instances (the design-block's first risk; SpecialtyDirectory.java:38) has no test of its own. It is proven only as hidden setup, `helen.addSpecialty(loadedSeparately(radiology))` at line 17, inside theDirectoryShouldShowAHolderByFirstAndLastName, whose name speaks of name format only. Every other test in both new files passes the same Specialty instance to the vet and to the directory or uses distinct specialties, so this is the one guard against reference-equality matching, and a reader tidying the helper away would remove it unnoticed. A distinct behavior is its own test (testing-principles § Test Naming; § Test Smells, Eager Test).
    - fix: Add a test named for the behavior, such as theDirectoryShouldMatchAHeldSpecialtyLoadedSeparately, that uses loadedSeparately. Let theDirectoryShouldShowAHolderByFirstAndLastName use the same instance and prove only the name format. Update the build-pass coverage trace.
  - [autofix] `ClinicServiceTests.java:223` The new test shouldFindAllSpecialties mirrors the production method findAll. testing-principles § Test Naming says a new test in an existing class follows the method naming (`the{Subject}Should{Outcome}`) and names the outcome, never the production method; the class's older `should...` names are recorded debt that is not copied. The other new test methods in the change follow the form (checked by reading SpecialtyDirectoryTest.java and WhenYouArrangeVetsBySpecialtyTest.java).
    - fix: Rename to theClinicShouldKnowEverySeededSpecialty and update criterion 1 in the build-pass coverage trace.
  - ▹ rec: Optional: in theDirectoryShouldLeaveOutAVetHoldingNoSpecialty the name 'James Carter' has no bearing on the outcome; a named default for an irrelevant vet in VetTestData would say so (testing-principles § Three-Tier Data Naming)
  - ▹ rec: thePagesOfTheSystemShouldNotLinkToTheDirectory scans template sources for 'specialties.html'; it would not see a link built in Java or in a static resource
- ↻ **fix prd-expert** ← doc · (3 findings)
- ◇ **prd-entry** Staff can see which veterinarians hold each specialty · (prd-expert) · ***◷ 28s***
- ↻ **fix design** ← doc · (3 findings)
- ◈ **design-block** **minor** · (design) · ***◷ 51s***
- ↻ **implement** (implementer) ← test · (3 findings) · ***◷ 2m***
  - ▲ **build ✓ clean** · check-dependencies · check-format · lint · test · build · handoff-log · autofix-audit · contracts-sync · conventions-map
- • review-plan (review-plan-engine)
- ✔ **review code-quality** · **approved** · ***◷ 20s***
  - ▹ rec: Carried from round 1, optional: `record Entry(String specialty, List<String> veterinarians)` (SpecialtyDirectory.java:12) holds a name in a component named like the `Specialty` type; `specialtyName` would read unambiguously here and in the template's `entry.specialty`.
- ✔ **review doc** · **approved** · ***◷ 31s***
- ✎ **review test** · **changes_requested** · (1 finding) · ***◷ 37s***
  - **[blocked]** `WhenYouArrangeVetsBySpecialtyTest.java` theDirectoryShouldShowAHolderByFirstAndLastName is now a repeat (testing-principles § The Cost of a Test). The defect it guards, a wrong full name (order, separator or a missing part at SpecialtyDirectory.java:32 `vet.getFirstName() + " " + vet.getLastName()`) or a holder dropped, already fails theDirectoryShouldShowEveryVetHoldingASpecialty (line 39 `new SpecialtyDirectory.Entry("radiology", List.of("Helen Leary", "Henry Stevens"))`) and theDirectoryShouldMatchAHeldSpecialtyLoadedSeparately (line 51 `new SpecialtyDirectory.Entry("radiology", List.of("Helen Leary"))`), both at the same seam. Its setup is the first of them with one vet fewer. My round-1 fix asked to keep it for the name format only; that advice left it with no defect of its own. Judged by reading the code and tests; no defect was planted. The other tests in the two new files and the new ClinicServiceTests test each guard something no other test at their layer does.
    - fix: Remove theDirectoryShouldShowAHolderByFirstAndLastName; theDirectoryShouldShowEveryVetHoldingASpecialty and theDirectoryShouldMatchAHeldSpecialtyLoadedSeparately stay. In the build-pass coverage trace, criterion 2 then names theDirectoryShouldShowEveryVetHoldingASpecialty and thePageShouldShowEachSpecialtyWithTheVetsHoldingIt.
- ↻ **implement** (implementer) ← test · (1 finding) · ***◷ 1m***
  - ▲ **build ✓ clean** · check-dependencies · check-format · lint · test · build · handoff-log · autofix-audit · contracts-sync · conventions-map
- • review-plan (review-plan-engine)
- ✔ **review code-quality** · **approved** · ***◷ 14s***
  - ▹ rec: Carried from rounds 1-2, optional: `record Entry(String specialty, List<String> veterinarians)` (SpecialtyDirectory.java:13 area) holds a name in a component named like the `Specialty` type; `specialtyName` would read unambiguously here and in the template's `entry.specialty`.
- ✔ **review test** · **approved** · ***◷ 14s***
- ◆ **grade SCRUTINIZE** · add read-only specialty directory page
  - blast_radius — **skim** — All production code is new and sits in the vet package: one value object, one controller, one repository and one template, 120 lines. No existing production file, schema, layout or build file changes. The one new route is public, takes no input, and shows names the vet list already publishes. The 34 hunks are mostly edits to three docs.
  - semantic_surprise — **skim** — The code does what the request says. Holders are matched by specialty id, which is needed because entities define no equals and cached vets carry separate specialty instances. Vet specialties load eagerly, so the grouping is safe outside a session, and the message keys the template uses already exist. Specialties and vets appear in whatever order the database returns, which the PRD records as an open question.
  - test_adequacy — **skim** — The build passed and the tests assert real outcomes: several holders, id matching across separate instances, same-named specialties, an unheld specialty, a vet with none, rendered HTML, and the query against the seeded database. Two limits: the no-link test only searches template sources for the page address, and nothing exercises the native-image reflection hint. The skipped tests are in the MySQL and Postgres integration classes.
  - reviewer_hedging — **scrutinize** — All four reviewers ended at approved with no open findings, but the last code-quality approval still carries a recommendation repeated through all three rounds: the Entry component named specialty holds a name, not a Specialty, and specialtyName would read more clearly. It is optional polish that was never applied or declined. The test reviewer needed three rounds; its findings were about tests and are resolved in the diff.
  - scope_deviation — **skim** — The page matches the request: no navigation entry, no link, no pagination, no write path. There were no design revisions, consultations or build retries, and the fix rounds changed only tests and docs. The docs edits also reword the provenance notes and the two REQ-VET-001 bullets so that owner-stated and survey-derived requirements stay distinct; the log records why.
  - why — The code is small, contained and matches the request; I found no behavioral concern. The flag comes from one naming recommendation left open through three review rounds. Decide whether to rename Entry.specialty in SpecialtyDirectory.java and the template, and check that the reworded provenance notes in the docs say what you intend.
- • route blocked `feature-complete` · (route-engine)

<details>
<summary>What the reviewers approved (from <code>handoff.jsonl</code>)</summary>

**security-reviewer**

- Input and injection: the new handler binds nothing from the request. SpecialtyDirectoryController.java:28 reads  String showSpecialtyDirectory(Model model) {  and line 30 returns the constant  return "vets/specialtyDirectory"; . No mass-assignment or view-name injection path exists in it.
- Data access: SpecialtyRepository.java:11 reads  public interface SpecialtyRepository extends Repository\<Specialty, Integer> { , and its only method is line 14  Collection\<Specialty> findAll();  under  @Transactional(readOnly = true) . The slice adds no query text and no write operation.
- Output escaping: specialtyDirectory.html:18  \<td th:text="${entry.specialty}">\</td>  and line 21  th:text="${veterinarian}"  keep Thymeleaf escaping on, the same way vetList.html renders names. A search of src/main/resources/templates for  utext __\$  returned no hit in the new template.
- Exposed surface: one new read-only GET, open to every caller like every other route under the recorded demonstration baseline. The contract row in docs/system-design.md states what it serves:  Serves the specialty directory as one unpaged HTML page; takes no request input . It exposes specialty names and veterinarian names, which  /vets  (VetController.java,  @GetMapping({ "/vets" }) ) already returns unpaged. The view receives strings in an immutable record, not entities.
- Resource use: the page is unpaged and compares each specialty with each veterinarian, but no request value influences the size. VetRepository.java and SpecialtyRepository.java, both read in full, declare only findAll methods, so neither repository lets a caller grow the sets. docs/system-design.md records the size as  Unrecorded, treated as bounded .
- Reflection hint: SpecialtyDirectoryController.java:14-15 registers only SpecialtyDirectory and its Entry with  MemberCategory.INVOKE_PUBLIC_METHODS . It adds no Java serialization hint.
- Secrets and dangerous calls: a case-insensitive search of the change set's added lines for token, password, secret, key, credential, jdbc, http://, utext, exec(, JsonTypeInfo, Files., @Query, /tmp/, request-binding annotations and System.out hit only the test's read-only  Files.walk(Path.of("src/main/resources/templates"))  and its  Files::isRegularFile  filter.
- Supply chain: the change-set file list contains no build file, so no dependency changes. No NVD match ran, because scan-vulnerabilities is not bound in scripts/stack.sh (the brief's listed standing gap).  ./gradlew dependencies  on runtimeClasspath resolves Spring Boot 4.2.1, Jackson databind 3.1.9 and Thymeleaf 3.1.7.RELEASE.
- Not run in this review: the test suite, and IDE symbol resolution because the IntelliJ server was not connected. Route and exposure statements rest on file reads and text search.

**code-quality-reviewer**

- Placement, grouping of veterinarians under every specialty (including unheld specialties, omitting veterinarians with none, repeating multi-specialty holders): lands in SpecialtyDirectory.of, a record. docs/system-design.md § Contracts row  SpecialtyDirectory  reads 'home of the grouping rule'; the controller only loads both sets and delegates, per the *Web controller* row of docs/architecture-principles.md § Pattern Catalog.
- Placement, matching a held specialty by persisted identity (SpecialtyDirectory.holds): same § Contracts row, 'Matches specialties by persisted identity'. The comment above it states why neither equals nor the name can serve.
- Placement, full-name composition (first name, space, last name): SpecialtyDirectory.entryFor, under the same § Contracts row ('arranging veterinarians' full names under every specialty').
- Workload fit: the nested scan matches the § Scale and Load row for the specialty directory ('Unrecorded, treated as bounded'; 'simplest readable form'), and the result is request-private.
- SpecialtyRepository is public, as docs/architecture-principles.md § Module Layout rule 2 allows for repository interfaces; the controller and SpecialtyDirectory are package-private.
- New domain-facing names (SpecialtyDirectory, specialty, veterinarians) follow the 'Specialty directory' and 'Veterinarian' entries of docs/ubiquitous-language.md.  scripts/agent-team/build-tool.sh check-format  reported BUILD SUCCESSFUL; the comment blocks listed by conventions-map each explain why.

**doc-reviewer**

- PRD boundary: the added REQ-VET-003 prose, 'Done when' bullets, edge cases 3-4 and Open Questions in docs/prd.md carry no code reference, type name or mechanism;  /specialties.html  is the behavior the intake request states
- REQ-VET-003 has its anchor at docs/prd.md ( \<a id="req-vet-003">\</a>  in the Veterinarian directory group) and takes the number after REQ-VET-002, listed under Superseded
- Contracts rows for SpecialtyRepository, SpecialtyDirectory and SpecialtyDirectoryController match the sources read: read-only findAll with no cache annotation, matching by id in SpecialtyDirectory.holds, no request input in showSpecialtyDirectory; the vet/ package line matches
- The Scale and Load row and open question 5 match SpecialtyDirectoryController, which calls both findAll() methods on each request

**test-reviewer**

- Placement: the grouping rules (holder matching, omission of a vet with none, unheld specialty, repetition, same-named specialties) are unit-tested at the SpecialtyDirectory seam without Spring, as the design-block assigns; the web test adds composition, unpaged rendering and the no-link check
- Doubles: hand-written InMemorySpecialties and InMemoryVets behind MockMvc as the design-block names them;  grep -rn -F -e 'verify(' -e 'should('  over the two new test files returned no hit; each web test that uses the doubles stores their state before acting
- Construction rows walked in conventions-map: VetTestData.java:13 and :20 are the named defaults holding the persisted-entity sequence; SpecialtyDirectoryTest.java:96, :101 and :138 construct doubles and an exception, not domain objects
- Edge cases 3 and 4 have their own named tests; the reasons given for edge cases 1 and 2 (veterinarian list order, machine-readable route) hold, as the change set touches neither
- No test asserts an order the requirement does not promise
- Test run:  build-tool.sh test  succeeded with the test task up to date; the reports on disk show 85 tests, 0 failures or errors, 4 skipped; JaCoCo line coverage is vet 51/51, model 18/18, owner 237/245 (96.7%), above the 80% tripwire
- Security testing: the new route takes no request input and the template renders names with th:text, so no adversarial-input test is owed

**code-quality-reviewer**

- Placement: the fix delta adds or moves no business rule.  changeset.py --feature REQ-VET-003 --base-tree 1a5fec378644c641597f29e46d3a6d0e776dbad7  shows hunks only in docs/system-design.md, docs/ubiquitous-language.md and four test files, none under src/main.
- The round 1 note on the second home of native hints is closed: the docs/system-design.md  SpecialtyDirectoryController  row now reads 'Registers the directory's records for native-image reflection', matching  @RegisterReflection  at SpecialtyDirectoryController.java:14.
- The delta's tests read cold: each new method in WhenYouArrangeVetsBySpecialtyTest names one behavior,  aVet()  marks veterinarians whose name is irrelevant, and  rowOf  in SpecialtyDirectoryTest names what its split and filter select. The renamed  theClinicShouldKnowEverySeededSpecialty  states an outcome.
- scripts/agent-team/build-tool.sh check-format  reported BUILD SUCCESSFUL (format tasks UP-TO-DATE).

**doc-reviewer**

- Round-1 finding on the vocabulary provenance header is resolved: docs/ubiquitous-language.md:37 reads 'A term whose entry carries no mark of its own was extracted', and the Specialty directory entry at line 55 carries its own '(confirmed 2026-12-31)' mark with no Avoid list
- Round-1 finding on docs/system-design.md:8 is resolved: the diff now reads ' REQ-VET-003  (confirmed 2026-12-31) is the exception: the lines describing the specialty directory record its design', with no sentence on who stated it
- Round-1 finding on the pattern catalog is settled: docs/system-design.md:238 records open question 8 ('Pattern catalog against the vet package') with the proposed brief wording for the owner; its claims match docs/architecture-principles.md as read (Value object under 'Available, not currently used'; recorded gap naming Pet and PetType only)
- The new system-design prose (Overview grouping-rule sentence, package line, gap paragraph without a count, open question 5 addition) agrees with SpecialtyDirectory.java and SpecialtyDirectoryController.java as read, and stays at design altitude with no field or constant transcription in the diff
- The SpecialtyDirectoryController Contracts row's native-image registration claim matches the @RegisterReflection annotation on SpecialtyDirectoryController naming SpecialtyDirectory and Entry
- The REQ-VET-003 lines in docs/prd.md carry no type name or mechanism in the git diff read;  grep -n -e specialt -e Specialt  over README.md, docs/testing-principles.md and docs/security-principles.md returned no hit, so none of them restates the changed surface by that word

**test-reviewer**

- Round-1 finding, many holders: resolved. theDirectoryShouldShowEveryVetHoldingASpecialty (WhenYouArrangeVetsBySpecialtyTest.java:27) asserts two names order-independently, and SpecialtyDirectoryTest.java:57  contains("\<li>Helen Leary\</li>", "\<li>Henry Stevens\</li>")  covers the template loop
- Round-1 finding, id matching: resolved. theDirectoryShouldMatchAHeldSpecialtyLoadedSeparately (line 43) is its own named test using loadedSeparately
- Round-1 finding, test name: resolved. ClinicServiceTests now reads  void theClinicShouldKnowEverySeededSpecialty()  and coverage-map shows it under criterion 1
- Construction rows walked in conventions-map: VetTestData.java 3 rows (lines 7, 13, 24: the id counter and the two named defaults holding the persisted-entity sequence); SpecialtyDirectoryTest.java 3 rows (105, 110, 147: doubles and an exception). WhenYouArrangeVetsBySpecialtyTest.java lists no construction row. The new aVet() default replaces an irrelevant named vet
- Coverage trace read against the tests: each of the 5 criteria is proven by its named tests; edge cases 3 and 4 have their own tests; the reasons for edge cases 1 and 2 (veterinarian list order, machine-readable route) hold, as the changeset file list in the review-plan touches neither
- Test run:  build-tool.sh test  succeeded with the test task UP-TO-DATE; the reports on disk total 87 tests, 0 failures, 0 errors, 4 skipped. JaCoCo XML line counters: vet 51/51, model 18/18, owner 237/245, above the 80% tripwire
- No new test asserts an order the requirement does not promise; doubles stay hand-written behind MockMvc

**code-quality-reviewer**

- Placement: the fix delta adds or moves no business rule.  changeset.py --feature REQ-VET-003 --base-tree 2eff79a2dc608f40dd649ab35843ae1061774968  shows one hunk, the removal of one test method from WhenYouArrangeVetsBySpecialtyTest.java; nothing under src/main.
- The removal leaves no dangling reference:  grep -rn -F -e theDirectoryShouldShowAHolderByFirstAndLastName -- src docs  returned no hit, and the imports it used are still used by the remaining tests (read of the file).
- scripts/agent-team/build-tool.sh check-format  reported BUILD SUCCESSFUL (format tasks UP-TO-DATE).

**test-reviewer**

- Round-2 finding resolved: theDirectoryShouldShowAHolderByFirstAndLastName is removed, and it is the only hunk in  changeset.py --feature REQ-VET-003 --base-tree 2eff79a2dc608f40dd649ab35843ae1061774968
- The removal leaves no gap: WhenYouArrangeVetsBySpecialtyTest.java:27  new SpecialtyDirectory.Entry("radiology", List.of("Helen Leary", "Henry Stevens"))  and :39  .containsExactly(new SpecialtyDirectory.Entry("radiology", List.of("Helen Leary")))  still fail on a wrong full name or a dropped holder at the same seam (by reading; no defect planted)
- The build-pass trace at line 40 no longer names the removed test;  coverage-map --feature REQ-VET-003  finds every named test for criteria 1-5 and edge cases 3-4, and the reasons for edge cases 1-2 concern the veterinarian list routes, outside this slice
- Placement: the arrangement rule in SpecialtyDirectory.java is unit-tested at its own seam, page rendering through MockMvc in SpecialtyDirectoryTest.java with hand-written in-memory repositories and no  verify(  call (read of the file)
- Construction rows walked (conventions-map): SpecialtyDirectoryTest.java 3 rows (two in-memory double constructions, one UnsupportedOperationException) and VetTestData.java 3 rows ( IDS ,  new Specialty()  at :13 and  new Vet()  at :24, inside the named entry points); no domain construction outside VetTestData. Literal-bearing rows: ClinicServiceTests 1, SpecialtyDirectoryTest 17, VetTestData 1, WhenYouArrangeVetsBySpecialtyTest 20
- build-tool.sh test  is BUILD SUCCESSFUL (test task up-to-date); the XML results under build/test-results/test total 86 tests, 0 failures, 0 errors, 4 skipped (which tests are skipped was not checked in this review)

</details>

## Agents

Totals per agent type, spend-heaviest first. Spend is the accounted (transcript-derived) figure. Wall sums compute time across transcripts; parallel agents make it exceed elapsed time. Cache hit re-derives from summed tokens, never averaged percentages.

| agent | runs | models | spend | wall | cache hit |
|---|---|---|---|---|---|
| `agent-team:feature-implementer` | 3 | opus-5-6 · sonnet-5-6 | $2.16 | 11m 54s | 90% |
| `agent-team:system-design-expert` | 2 | opus-5-6 | $1.48 | 2m 49s | 81% |
| `(parent)` | 1 | opus-5-6 | $1.24 | 21m 23s | 95% |
| `agent-team:product-requirements-expert` | 2 | opus-5-6 | $1.02 | 1m 37s | 80% |
| `agent-team:test-reviewer` | 3 | sonnet-5-6 | $0.78 | 2m 3s | 79% |
| `agent-team:code-quality-reviewer` | 3 | sonnet-5-6 | $0.71 | 1m 22s | 83% |
| `agent-team:doc-reviewer` | 2 | sonnet-5-6 | $0.66 | 1m 23s | 80% |
| `agent-team:change-grader` | 1 | opus-5-6 | $0.54 | 32s | 72% |
| `agent-team:security-reviewer` | 1 | opus-5-6 | $0.44 | 26s | 73% |

<details>
<summary>Per-transcript breakdown</summary>

One row per agent transcript, spend-heaviest first. Full token and per-stage figures: `agent-costs.json`.

| agent | models | spend | wall | cache hit |
|---|---|---|---|---|
| `(parent)` | opus-5-6 | $1.24 | 21m 23s | 95% |
| `agent-team:feature-implementer-routine` | sonnet-5-6 | $0.88 | 7m 6s | 93% |
| `agent-team:system-design-expert` | opus-5-6 | $0.83 | 1m 45s | 79% |
| `agent-team:feature-implementer` | opus-5-6 | $0.67 | 1m 40s | 83% |
| `agent-team:system-design-expert` | opus-5-6 | $0.65 | 1m 3s | 83% |
| `agent-team:feature-implementer` | opus-5-6 | $0.61 | 3m 7s | 86% |
| `agent-team:product-requirements-expert` | opus-5-6 | $0.56 | 58s | 77% |
| `agent-team:change-grader` | opus-5-6 | $0.54 | 32s | 72% |
| `agent-team:product-requirements-expert` | opus-5-6 | $0.46 | 38s | 84% |
| `agent-team:security-reviewer` | opus-5-6 | $0.44 | 26s | 73% |
| `agent-team:doc-reviewer` | sonnet-5-6 | $0.38 | 51s | 80% |
| `agent-team:test-reviewer` | sonnet-5-6 | $0.34 | 1m 5s | 79% |
| `agent-team:code-quality-reviewer` | sonnet-5-6 | $0.31 | 46s | 82% |
| `agent-team:test-reviewer` | sonnet-5-6 | $0.28 | 40s | 75% |
| `agent-team:doc-reviewer` | sonnet-5-6 | $0.27 | 32s | 80% |
| `agent-team:code-quality-reviewer` | sonnet-5-6 | $0.22 | 21s | 84% |
| `agent-team:code-quality-reviewer` | sonnet-5-6 | $0.17 | 15s | 85% |
| `agent-team:test-reviewer` | sonnet-5-6 | $0.17 | 17s | 82% |

</details>

## Where the time went

Seconds per agent role, in the order the roles first started. **Model** is the time from each request to its response. Roles run beside one another and a parent waits for its agents, so the columns add up to more than the run's elapsed time.

| agent | sessions | requests | model | build and test | handoff | other tools | waiting | output tokens | timed | reasoning | median | 90% | histogram<br>0.35 to 256 s<br>`··1······10····100·`<br>`··│······│······│··` | failed requests | failed tool calls |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---|---:|---:|
| `(parent)` | 1 | 23 | 1m 21s | 1m 31s | 6m 39s | 36s | 18m 18s | 9,622 | 100% | 2% | 2.9s | 5.5s | `··▂▂▅█▇▇·▂▂········` | 0 | 0 |
| `product-requirements-expert` | 2 | 14 | 1m 41s | 0.0s | 0.9s | 1.0s | 0.0s | 12,410 | 100% | 29% | 5.2s | 15s | `····▃▃▅█▅▃▅·▃······` | 0 | 0 |
| `system-design-expert` | 2 | 15 | 2m 50s | 0.0s | 1.2s | 1.5s | 0.0s | 21,183 | 100% | 40% | 5.3s | 35s | `···▆··██▆··▆▃▆·····` | 0 | 0 |
| `feature-implementer-routine` | 1 | 20 | 2m 36s | 4m 31s | 1.1s | 18s | 0.0s | 25,766 | 100% | 41% | 5.3s | 13s | `···▂▂▄▄█▅▅▄··▂·····` | 0 | 5 |
| `code-quality-reviewer` | 3 | 24 | 1m 22s | 5.0s | 0.8s | 2.1s | 0.0s | 11,928 | 100% | 37% | 1.8s | 5.3s | `·▂▃▄█▃▅▃··▂▂·······` | 0 | 0 |
| `test-reviewer` | 3 | 19 | 2m 2s | 4.6s | 1.1s | 2.0s | 0.0s | 18,599 | 100% | 50% | 1.9s | 23s | `··▅▄█▂▅▂▂··▂▂▂·····` | 0 | 0 |
| `security-reviewer` | 1 | 5 | 28s | 0.9s | 0.4s | 0.4s | 0.0s | 3,304 | 100% | 9% | — | — | `···█·█·██·█········` | 0 | 0 |
| `doc-reviewer` | 2 | 15 | 1m 25s | 0.0s | 1.6s | 1.0s | 0.0s | 13,030 | 100% | 51% | 3.1s | 13s | `·▂·▄▄▂█▂·▂▂·▂······` | 0 | 0 |
| `feature-implementer` | 2 | 18 | 1m 36s | 3m 12s | 2.2s | 56s | 0.0s | 11,838 | 100% | 15% | 4.6s | 7.6s | `····█▂▂██···▂······` | 0 | 1 |
| `change-grader` | 1 | 5 | 38s | 0.0s | 0.2s | 1.3s | 0.0s | 4,659 | 100% | 20% | — | — | `·····▅·▅·█▅········` | 0 | 0 |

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

- plugin `agent-team-spring-boot` at `v0.8.2` (tag)
- model requested `claude-opus-5-6`; models used: opus-5-6 · sonnet-5-6
- SUT `woditschka/spring-petclinic` at `b5f05167336b` (branch `agent-team`)
- task fingerprint `c114e52759a0883a` · `2.1.358 (Claude Code)`

Generated by `evals/summarize.py` from this folder's records — regenerate rather than edit.
