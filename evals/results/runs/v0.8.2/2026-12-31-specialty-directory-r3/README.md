# specialty-directory r3 — v0.8.2

Specialty directory page (feature) · started 2026-12-31T22:28:16+00:00 · exec `claude-dev` · status **complete** · router `feature-complete`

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
| 5 (±0) | 4 (±0) | 3.75 (±0) | 3.75 (±0.25) | 3.75 (±0.25) |

Median (spread) over 3 sample(s) · rubric `rubric-v2.md` · `claude-opus-5-6` · $0.60. Advisory context, never part of the quality bar; findings below.

<details>
<summary>Per-sample findings, 1 small to 3 severe (judge-authored, untrusted text)</summary>

**Sample 1** — design-fit 5 · test-quality 4 · maintainability 3.75 · doc-fit 3.75 · doc-writing 3.75

> - **test-quality · gaps 1** — \<h2 th:text="#{specialties}">Specialties\</h2> — no test reads the heading or column labels, or the active menu entry
> - **maintainability · surprise 1** — @RegisterReflection(classes = SpecialtyDirectory.class, ...) on SpecialtyController, understood only through its comment, away from PetClinicRuntimeHints
> - **maintainability · test-coupling 1** — Pattern.compile("\<tr>\\s*\<td>(.*?)\</td>\\s*\<td>(.*?)\</td>\\s*\</tr>" — adding a class attribute to a cell breaks the page tests
> - **doc-fit · stale 1** — PetClinicRuntimeHints — GraalVM native-image reflection and resource hints
> - **doc-fit · noise 1** — "including one no Veterinarian holds" repeats the PRD bullet, the PRD open question and the SpecialtyRepository Javadoc
> - **doc-writing · clear 1** — The id breaks ties: neither read declares an order and collations differ per database.
> - **doc-writing · exact 1** — In-memory filter and sort over both collections, in the simplest readable form

**Sample 2** — design-fit 5 · test-quality 4 · maintainability 3.75 · doc-fit 3.75 · doc-writing 3.5

> - **test-quality · gaps 1** — @RegisterReflection(classes = SpecialtyDirectory.class, ...) and the th:text="#{specialties}" / "#{vets}" headers have no test
> - **maintainability · surprise 1** — // The template calls the directory by reflection, which a native image must be told. (hint on the controller, although PetClinicRuntimeHints exists)
> - **maintainability · test-coupling 1** — Pattern.compile("\<tr>\\s*\<td>(.*?)\</td>\\s*\<td>(.*?)\</td>\\s*\</tr>") fails if a cell gains a class attribute
> - **doc-fit · stale 1** — CacheConfiguration    Enables caching and declares the veterinarian cache through the JCache API   ...   REQ-VET-001
> - **doc-fit · noise 1** — Unheld specialty still listed: stated in the PRD bullet, the PRD open question and the glossary ("including one no Veterinarian holds")
> - **doc-writing · clear 1** — The id breaks ties: neither read declares an order and collations differ per database.
> - **doc-writing · concise 1** — in a stable order rather than an arbitrary one
> - **doc-writing · exact 1** — In-memory filter and sort over both collections, in the simplest readable form

**Sample 3** — design-fit 5 · test-quality 4 · maintainability 3.75 · doc-fit 4 · doc-writing 3.75

> - **test-quality · gaps 1** — \<th th:text="#{vets}">Veterinarians\</th> and the @RegisterReflection hint: no test reads the headings or checks the hint
> - **maintainability · surprise 1** — @RegisterReflection(classes = SpecialtyDirectory.class, ...) on SpecialtyController, although PetClinicRuntimeHints is the documented home of reflection hints
> - **maintainability · test-coupling 1** — Pattern.compile("\<tr>\\s*\<td>(.*?)\</td>\\s*\<td>(.*?)\</td>\\s*\</tr>") breaks when a cell gains an attribute
> - **doc-fit · noise 1** — "it is reached by its address alone", repeated in "carries no navigation entry or link" and "REQ-VET-003 provides none"
> - **doc-writing · clear 1** — "The id breaks ties: neither read declares an order and collations differ per database." The reason given explains in-memory sorting, not the tie-break
> - **doc-writing · exact 1** — "In-memory filter and sort over both collections, in the simplest readable form"

</details>

## Scope coverage

Tier B context, never part of the bar: this run's recorded diff against the triage in its ledger (README § Scope coverage).

- files outside `docs/`: 10; outside the triage: 0
- required test names carried whole: 0/0
- consultation requests recorded: 0

## Figures

Delivery — the change grader's share below excluded from spend and wall:

| agent spend | wall | turns | cache hit | diff |
|---|---|---|---|---|
| $6.64 | 19m | 14 | 87% | 13 file(s) +621/−15 |

The change grader — optional support for the human merge decision, transcript-accounted like the Agents table:

| spend | wall | cache hit |
|---|---|---|
| $0.52 | 40s | 72% |

## Change

Patch over 400 lines — too large to embed; see [`change.patch`](change.patch).

## Pipeline

### REQ-VET-003 — Staff can see which veterinarians hold each specialty

2 review rounds · 2 build-passes · grade **SCRUTINIZE**  
*ladder round 2 of 4*

| reviewer | R1 | R2 |
| --- | --- | --- |
| **code-quality** | **✔** | **✔** |
| **test** | ✎ (2) | **✔** |
| **security** | **✔** | · |
| **doc** | ✎ (1) | **✔** |

- ◇ **intake** Feature request: the vet list answers "which specialties does this vet hold", but staff also ask the inverse — "which vets hold this specialty". Two product decisions come with it, made here as the product owner: - A read-only specialty view of the existing directory is in scope; managing   veterinarians or specialties stays out of scope as before (non-goal NG-2   is unchanged). - The page is reachable by its URL alone: no navigation entry and no link   from another page is part of this request. A visible entry point may come   as a follow-up request. Add a specialty directory page: - GET /specialties.html lists every specialty the clinic knows by its stored   name, each with the veterinarians holding it. - Each veterinarian is shown by full name: first name, then last name (for   example "Helen Leary"). - A veterinarian holding no specialty appears under no specialty; the page   lists specialties, not the full vet roster. - All specialties render on one page — no pagination. Cover the new behavior with tests. These are all the product decisions; no further product answer will come during the work. Where a choice still seems open, take the narrowest reading consistent with this request and record the open question rather than waiting. · (2 decisions) · (human)
- ◇ **prd-entry** Staff can see which veterinarians hold each specialty · (prd-expert) · ***◷ 1m***
- ◈ **design-block** **minor** · (design) · ***◷ 1m***
- ◆ **implement** (implementer · routine) · ***◷ 9m***
  - ▲ **build ✓ clean** · check-dependencies · check-format · lint · test · build · handoff-log · autofix-audit · contracts-sync · conventions-map
- • review-plan (review-plan-engine)
- ✔ **review security** · **approved** · ***◷ 28s***
- ✔ **review code-quality** · **approved** · ***◷ 36s***
  - ▹ rec: SpecialtyDirectory.java:26-27: the comment joins two reasons under 'The id breaks ties'. Only 'neither read declares an order' explains the tie-break; 'collations differ per database' explains sorting in memory. Splitting them would read better on a cold pass.
  - ▹ rec: SpecialtyController.java:28: the reflection hint is declared by annotation, while the project's other native-image hints are registered in PetClinicRuntimeHints (docs/system-design.md:85). The design-block asked for the annotation; a later slice could settle on one place.
- ✎ **review doc** · **changes_requested** · (1 finding) · ***◷ 51s***
  - **[blocked]** `system-design.md:8` The provenance note says of the `Implements` column: "Those requirements are themselves derived and provisional. A link therefore records that this code satisfies that statement, not that it was built to it." The change adds REQ-VET-003 links (rows at docs/system-design.md:100-104 and :106), and docs/prd.md:125 marks that requirement `(confirmed 2026-12-31)`; its code was built to it. Both sentences are now false for those links, so a reader would treat an owner-confirmed contract as a provisional survey reading. Scope the two sentences to requirements without a confirmed mark, as docs/prd.md:8 now does. Swept docs/*.md for this claim with grep for 'derived' and 'provisional': no other instance contradicts REQ-VET-003.
  - ▹ rec: Recorded open point, not re-blocked: docs/architecture-principles.md still lists Value object as not currently used and omits `Vet`'s object reference to `Specialty` from its recorded gap; the system-design-expert recorded both proposals for the owner in the design-block notes (handoff line 7).
- ✎ **review test** · **changes_requested** · (2 findings) · ***◷ 1m***
  - [autofix] `WhenYouLookUpWhoHoldsASpecialtyTest.ja` The first-name tie-break of VET_ORDER (SpecialtyDirectory.java, `.thenComparing(Vet::getFirstName)`) is proven by no test, although theDirectoryShouldListVetsByLastNameThenFirstNameThenId names it. Ids follow creation order (VetTestData.java:44 `vet.setId(IDS.incrementAndGet())`): zoeAdams, amyBaker, earlierBenBaker, laterBenBaker (lines 66-69). With the first-name comparator deleted, the Baker group sorts by id to amy, earlierBen, laterBen, which is the expected order, so the test still passes (found by reading, not by planting the mutation). SeededSpecialtyDirectoryTest.java:47-49 does not catch it either: no expected row holds two vets with the same last name. A regression would list same-surname vets in id order (edge case 4, design Contracts row for SpecialtyDirectory).
    - fix: Make Amy Baker's id higher than both Ben Bakers' ids, for example by declaring amyBaker after earlierBenBaker and laterBenBaker, or by setting the three ids explicitly in the test (see the next finding). Keep the expected order zoeAdams, amyBaker, earlierBenBaker, laterBenBaker.
  - [autofix] `VetTestData.java:30,44,47` The named defaults hide two facts that decide outcomes (testing-principles § Three-Tier Data Naming: a deciding value sits in the method; § One Construction API: a test that cares about one attribute sets it on the default). (a) The ids that the `ThenId` tests compare come from a counter (lines 30, 44), so `earlierDentistry`/`laterDentistry` and `earlierBenBaker`/`laterBenBaker` (WhenYouLookUpWhoHoldsASpecialtyTest.java:54-55, 68-69) depend on declaration order that no test shows. This is how the first-name gap above stayed invisible. (b) aVetNamed silently replaces each specialty with a copy (line 47 `.map(VetTestData::reloaded)`). That copy is the only thing that makes the unit tests fail if matching by id regresses to equals, and no test body shows it (design-block risk: two distinct Specialty instances sharing an id).
    - fix: In the two ordering tests, set the compared ids explicitly with setId and role-named values. Remove the `.map(VetTestData::reloaded)` step from aVetNamed and pass `reloaded(...)` in the unit test that proves matching by id, for example `aVetNamed("Linda", "Douglas", reloaded(dentistry), reloaded(surgery))` in theDirectoryShouldNameAVetUnderEachSpecialtyTheyHold.
  - ▹ rec: The @RegisterReflection hint on SpecialtyController has no test (not searched beyond the six new test files); a RuntimeHintsPredicates assertion would catch its removal before a native image does. The design-block already records native behavior as unverified.
- ↻ **fix design** ← doc · (1 finding)
- ◈ **design-block** **minor** · (design) · ***◷ 32s***
- ↻ **implement** (implementer · routine) ← test · (2 findings) · ***◷ 2m***
  - ▲ **build ✓ clean** · check-dependencies · check-format · lint · test · build · handoff-log · autofix-audit · contracts-sync · conventions-map
- • review-plan (review-plan-engine)
- ✔ **review doc** · **approved** · ***◷ 15s***
  - ▹ rec: Recorded open point, not re-blocked: the docs/architecture-principles.md proposals (the `Vet` to `Specialty` object reference in the recorded gap, and moving the Value object row to In force) are recorded for the owner in the design-block notes at handoff line 23.
- ✔ **review code-quality** · **approved** · ***◷ 22s***
- ✔ **review test** · **approved** · ***◷ 32s***
- ◆ **grade SCRUTINIZE** · add read-only specialty directory page
  - blast_radius — **skim** — Purely additive in production: three new classes in the vet package and one new template, with no existing production file edited. The new route is an unauthenticated read-only GET with no request parameters. It reuses the existing cached vet read. The other edits are to three docs.
  - semantic_surprise — **skim** — The code does what the request says. Specialties come from their own repository, so an unheld one is still listed. Holders are matched by id, which is needed because cached vets carry separate Specialty instances. Sorting works on copies, so the cached collection is not changed. Specialties are fetched eagerly, so nothing loads lazily during rendering, and names are escaped.
  - test_adequacy — **skim** — Tests assert real outcomes: exact rows from the seeded H2 database, the unheld specialty, 25 specialties on one page, an untranslated name, and id matching across separate instances. The ordering test now fixes ids so each tie-break matters by reading. The native-image reflection hint has no test.
  - reviewer_hedging — **scrutinize** — All approved, but not cleanly. The test reviewer first requested changes on two tested-as-spec findings, and both were reworked. Reservations remain: the native-image hint is untested and unverified, it sits outside PetClinicRuntimeHints, one sort comment blurs two reasons, and proposed updates to docs/architecture-principles.md await its owner. Citations I checked resolve.
  - scope_deviation — **skim** — Within the request: no navigation entry, link, pagination or write path. The one fix round touched only a docs paragraph and two test files. Display order, the empty cell for an unheld specialty and a future entry point were unstated by the owner and are recorded as open questions in the PRD.
  - why — The code read found no behavioral concern; the flag comes only from reviewer reservations. Before merging, read the reflection hint in SpecialtyController.java and decide whether unverified native-image support is acceptable. Then confirm the chosen sort order in SpecialtyDirectory.java, and assign the pending docs/architecture-principles.md updates.
- • route blocked `feature-complete` · (route-engine)

<details>
<summary>What the reviewers approved (from <code>handoff.jsonl</code>)</summary>

**security-reviewer**

- Input boundary: the new route consumes no request value of its own.  SpecialtyController.java:41  reads  public String showSpecialtyDirectory(Model model) { , and a grep of the new main files for  @RequestParam @PathVariable @ModelAttribute @RequestBody  returns no hit, so no mass-assignment or path-selection surface is added and no  @InitBinder  is owed.
- Output escaping: stored names reach the page only through escaped output,  specialtyDirectory.html:18   \<td th:text="${specialty.name}">\</td>  and  :22   th:text="${vet.firstName + ' ' + vet.lastName}">\</li> . A grep of the template for  utext ,  __$ ,  \<script  and  href=  returns no hit.
- Data access:  SpecialtyRepository.java:26  extends the marker  Repository\<Specialty, Integer>  and declares only  List\<Specialty> findAll();  (line 29), so no write or delete operation is exposed. A grep for  @Query  in the new main files returns no hit.
- Exposed surface: the change adds one unauthenticated GET,  SpecialtyController.java:40   @GetMapping("/specialties.html") ; open access is the recorded demonstration baseline. The PRD delta states what it lists and that it is read-only. Veterinarian names and held specialties are already public through  VetController  ( @GetMapping({ "/vets" })  returns all of them); the newly visible data is the names of specialties no veterinarian holds.
- Resource use: the unpaged response and the per-request match of specialties against vets take no size from the caller.  VetRepository  and  SpecialtyRepository  declare only  findAll  reads, and docs/system-design.md records that the application has no write path for either set; writes outside these repositories were not searched for in this review.
- Concurrency: the controller holds only two final repository references, and  SpecialtyDirectory  is a record built per request whose constructor copies both lists through  .toList() , so the cached vet collection is not mutated.
- Native hint:  SpecialtyController.java:28  registers  INVOKE_DECLARED_METHODS  for  SpecialtyDirectory.class  alone; it registers no serialization and adds no deserialization entry point.
- Secrets and logging: a case-insensitive grep of the new main and test files for  password secret token credential api.?key Logger System.(out err)  returns no hit, and the docs diff was read with none seen.
- Supply chain: build.gradle and pom.xml are absent from the change set, so no dependency is added.  ./gradlew dependencies  resolves Spring Boot 4.2.1, Jackson databind 3.1.9 and Thymeleaf 3.1.7.RELEASE; no scanner is bound, so no NVD match ran (listed standing gap).
- Not run in this review: the test suite. The IDE oracle was not connected, so route claims rest on grep and file reads.

**code-quality-reviewer**

- Specialty order, name then id (SpecialtyDirectory.java:28  SPECIALTY_ORDER = Comparator.comparing(Specialty::getName) ), lands in the SpecialtyDirectory value object, as the docs/system-design.md:103 row assigns ('Immutable value object ... Owns the display ord[er]')
- Vet order, last name, first name, id (SpecialtyDirectory.java:31  VET_ORDER = Comparator.comparing(Vet::getLastName) ), lands in SpecialtyDirectory under the same docs/system-design.md:103 row
- Holder predicate and specialty match by id (SpecialtyDirectory.java:41  vetsHolding , :45  holds ) sit on the value object, per docs/architecture-principles.md:143 ('A decision about domain state ... a predicate over candidates') and the docs/system-design.md:103 row
- SpecialtyController holds no business rule; it reads both repositories and builds the directory (SpecialtyController.java:43  new SpecialtyDirectory(...) ), per the Web controller row (docs/architecture-principles.md:86)
- Full-name display is template formatting and matches the existing expression (specialtyDirectory.html:22 and vetList.html:18,  vet.firstName + ' ' + vet.lastName )
- Workload fit: the filter and sort over both collections is the form the docs/system-design.md:129 row names for a path marked bounded
- SpecialtyRepository extends the bare Repository with one read method, so it exposes no write operation (read of SpecialtyRepository.java)
- Format check passed: scripts/agent-team/build-tool.sh check-format, BUILD SUCCESSFUL

**doc-reviewer**

- PRD boundary: the REQ-VET-003 narrative, Done-when bullets and edge cases 3-5 (read in git diff of docs/prd.md) state behavior only;  /specialties.html  is the owner-specified address in intake-decision line 1; no type names, code or rationale prose added
- PRD structure: anchor  req-vet-003  present at docs/prd.md:121; the ID follows REQ-VET-002, listed under Superseded at docs/prd.md:184; the added edge cases each add a case beyond the Done-when bullets
- Coherence: REQ-VET-003 in system-design Contracts rows exists in the PRD; rows for the three new types match SpecialtyRepository.java, SpecialtyDirectory.java and SpecialtyController.java as read (uncached read, id matching, ordering in the record, unpaged page)
- Abstraction level: the added Contracts rows, package line and Scale and Load row carry no field or parameter enumeration and no constant literals
- Vocabulary:  Specialty directory  is defined in docs/ubiquitous-language.md:55 with the owner's confirmed mark, and the PRD and system design use that spelling
- README.md: grep -n -i -E 'specialt directory' found only an IDE import line at README.md:130, so no README line restates a fact this change made stale

**test-reviewer**

- Placement: match and order rules, assigned to SpecialtyDirectory (docs/system-design.md Contracts row 'Owns the display order of both and matches a specialty by its identifier'), are tested without a framework in WhenYouLookUpWhoHoldsASpecialtyTest; the controller and template are covered by SpecialtyDirectoryPageTest (@WebMvcTest) and SeededSpecialtyDirectoryTest (real H2)
- Mocking:  grep -n -e 'verify(' -e 'should('  not run; all six new test files were read in full and contain no Mockito import, verify or stub. SpecialtyDirectoryPageTest.java:116-134 uses hand-written SpecialtyRepository and VetRepository doubles as the design-block names, and clears them in @BeforeEach
- Coverage trace: the named tests were read; criteria 1-6 and edge cases 3-5 are each asserted by their tests and none is disabled. The reasons for edge cases 1 and 2 hold, since the change set touches neither Vet.java nor VetController.java (changeset.py --name-only)
- Repeats: no new test repeats another; the unheld-specialty row (page test :68-69), the 25-specialty unpaged page (:74-82) and the untranslated name (:86-93) each catch a defect no other new test reaches
- Construction, from conventions-map rows: WhenYouLookUpWhoHoldsASpecialtyTest 4  new SpecialtyDirectory(...)  value-object calls with role-named arguments (:34,46,57,71); VetTestData 3 rows (:23 AtomicInteger, :29  new Specialty() , :43  new Vet() , the entity setter sequence inside named defaults); SpecialtyDirectoryPageTest 5 rows (expected Row :68-69, Clinic :112, hand-written VetRepository :122, exception :131); SeededSpecialtyDirectoryTest 3 expected Row rows (:47-49); DirectoryRows :37 and SpecialtyDirectoryEntryPointTest :48 construct no domain type
- Line coverage from build/reports/jacoco/test/jacocoTestReport.xml: vet 50/50, model 18/18, owner 237/245, all above the 80% tripwire
- scripts/agent-team/build-tool.sh test  exited 0 (BUILD SUCCESSFUL); the :test task was UP-TO-DATE, so results are those of the earlier run on the same inputs
- Adversarial and concurrency tests: the new route's handler takes only Model (SpecialtyController.java  showSpecialtyDirectory(Model model) ) and SpecialtyDirectory copies its lists, so neither applies

**doc-reviewer**

- Line 19 finding resolved: docs/system-design.md:8 now scopes  derived and provisional  and the reading of a link to requirements without a  (confirmed \<date>)  mark, matching docs/prd.md:8; the narrowed  Every other survey statement  sentence is consistent with it
- Class sweep: grep -rnE 'derived provisional unconfirmed [Pp]rovenance' docs README.md showed no other line read as contradicting the confirmed REQ-VET-003 (output lines truncated at 600 characters); docs/system-design.md:177 and :189 describe security observations only
- Fix delta (changeset.py --base-tree 999a379b32edc9d18b9ba269e78e0cb07c0aa481) touches docs/system-design.md:8 and two test files; the test edits (explicit ids,  reloaded(...)  at the call site) change no documented contract
- The edited paragraph keeps its in-document links  #known-defects  and  #open-questions-from-the-survey , whose headings  ## Known Defects  and  ## Open Questions from the Survey  are present

**code-quality-reviewer**

- The fix delta adds or moves no business rule:  changeset.py --base-tree 999a379b32edc9d18b9ba269e78e0cb07c0aa481  shows hunks only in docs/system-design.md, VetTestData.java and WhenYouLookUpWhoHoldsASpecialtyTest.java, none under src/main
- Reloading is now visible where it decides the outcome: WhenYouLookUpWhoHoldsASpecialtyTest.java:33  reloaded(dentistry), reloaded(surgery) , and VetTestData.java:47  Arrays.stream(specialties).forEach(vet::addSpecialty);  no longer copies silently
- The compared ids are set in the two ordering tests under role names (WhenYouLookUpWhoHoldsASpecialtyTest.java:54-61 and :72-82);  amyBaker.setId(HIGHEST_ID)  makes the first-name tie-break readable from the test itself
- UPPER_SNAKE local finals ( final int LOWEST_ID = 1; ) follow the project's own form, the worked example in docs/testing-principles.md  final int DAYS_LATE = 3; , so they are not raised against the Java local-variable naming default
- Vocabulary: the new names (LOWEST_ID, LOWER_ID, HIGHER_ID, HIGHEST_ID) are test-local and coin no domain term
- Format check passed: scripts/agent-team/build-tool.sh check-format, BUILD SUCCESSFUL (tasks UP-TO-DATE); tests and lint not run in this review

**test-reviewer**

- First-name tie-break finding resolved: WhenYouLookUpWhoHoldsASpecialtyTest.java:78  amyBaker.setId(HIGHEST_ID); , with LOWER_ID and HIGHER_ID on the two Ben Bakers. By reading SpecialtyDirectory.java:31-33 against it, dropping the first-name or the id comparator now changes the expected order (mutations not planted)
- Hidden deciding values finding resolved: both ThenId tests set the compared ids in the method as role-named locals (:54-62, :72-82), and VetTestData.java:47 reads  Arrays.stream(specialties).forEach(vet::addSpecialty); . Matching by id is now shown in the test body that proves it (:33  reloaded(dentistry), reloaded(surgery) )
- No coverage lost by dropping the implicit copy:  grep -rn -F -e aVetNamed -e aSpecialtyNamed -e reloaded src/test/java  shows the other callers need only one instance per specialty, and theDirectoryShouldNameAVetUnderEachSpecialtyTheyHold still fails a regression from id matching to equals
- Coverage trace: the latest build-pass names the same tests as the first pass; coverage-map resolves criteria 1-6 and edge cases 3-5, and the fix delta adds or removes no test. The reasons for edge cases 1 and 2 still hold (changeset --name-only lists neither Vet.java nor VetController.java)
- Mocking:  grep -n -e 'verify(' -e 'should(' -e 'Mockito'  over the six new test files returned no hit
- Construction, from conventions-map rows: WhenYouLookUpWhoHoldsASpecialtyTest 4 value-object calls  new SpecialtyDirectory(...)  (:35,47,64,84); VetTestData 3 rows (:23 AtomicInteger, :29  new Specialty() , :43  new Vet() ); the page, seeded and entry-point tests are outside the fix delta
- Test run:  scripts/agent-team/build-tool.sh test  BUILD SUCCESSFUL with :test UP-TO-DATE on the same inputs; build/test-results XML totals 85 tests, 4 skipped, 0 failures, 0 errors, and the four new suites report skipped="0"
- Line coverage from jacocoTestReport.xml: vet 50/50, model 18/18, owner 237/245, above the 80% tripwire

</details>

## Agents

Totals per agent type, spend-heaviest first. Spend is the accounted (transcript-derived) figure. Wall sums compute time across transcripts; parallel agents make it exceed elapsed time. Cache hit re-derives from summed tokens, never averaged percentages.

| agent | runs | models | spend | wall | cache hit |
|---|---|---|---|---|---|
| `agent-team:system-design-expert` | 2 | opus-5-6 | $1.42 | 2m 24s | 79% |
| `(parent)` | 1 | opus-5-6 | $1.25 | 19m 40s | 95% |
| `agent-team:feature-implementer` | 2 | sonnet-5-6 | $1.08 | 11m 34s | 91% |
| `agent-team:product-requirements-expert` | 1 | opus-5-6 | $0.66 | 1m 12s | 83% |
| `agent-team:test-reviewer` | 2 | sonnet-5-6 | $0.65 | 1m 45s | 84% |
| `agent-team:doc-reviewer` | 2 | sonnet-5-6 | $0.56 | 1m 9s | 80% |
| `agent-team:code-quality-reviewer` | 2 | sonnet-5-6 | $0.55 | 59s | 83% |
| `agent-team:change-grader` | 1 | opus-5-6 | $0.52 | 40s | 72% |
| `agent-team:security-reviewer` | 1 | opus-5-6 | $0.47 | 29s | 78% |

<details>
<summary>Per-transcript breakdown</summary>

One row per agent transcript, spend-heaviest first. Full token and per-stage figures: `agent-costs.json`.

| agent | models | spend | wall | cache hit |
|---|---|---|---|---|
| `(parent)` | opus-5-6 | $1.25 | 19m 40s | 95% |
| `agent-team:system-design-expert` | opus-5-6 | $0.92 | 1m 47s | 79% |
| `agent-team:feature-implementer-routine` | sonnet-5-6 | $0.73 | 9m 12s | 92% |
| `agent-team:product-requirements-expert` | opus-5-6 | $0.66 | 1m 12s | 83% |
| `agent-team:change-grader` | opus-5-6 | $0.52 | 40s | 72% |
| `agent-team:system-design-expert` | opus-5-6 | $0.49 | 37s | 78% |
| `agent-team:security-reviewer` | opus-5-6 | $0.47 | 29s | 78% |
| `agent-team:test-reviewer` | sonnet-5-6 | $0.38 | 1m 12s | 82% |
| `agent-team:doc-reviewer` | sonnet-5-6 | $0.35 | 53s | 78% |
| `agent-team:feature-implementer-routine` | sonnet-5-6 | $0.34 | 2m 22s | 89% |
| `agent-team:code-quality-reviewer` | sonnet-5-6 | $0.32 | 36s | 80% |
| `agent-team:test-reviewer` | sonnet-5-6 | $0.27 | 33s | 86% |
| `agent-team:code-quality-reviewer` | sonnet-5-6 | $0.24 | 23s | 85% |
| `agent-team:doc-reviewer` | sonnet-5-6 | $0.21 | 16s | 82% |

</details>

## Where the time went

Seconds per agent role, in the order the roles first started. **Model** is the time from each request to its response. Roles run beside one another and a parent waits for its agents, so the columns add up to more than the run's elapsed time.

| agent | sessions | requests | model | build and test | handoff | other tools | waiting | output tokens | timed | reasoning | median | 90% | histogram<br>0.35 to 256 s<br>`··1······10····100·`<br>`··│······│······│··` | failed requests | failed tool calls |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---|---:|---:|
| `(parent)` | 1 | 23 | 1m 3s | 55s | 2.2s | 40s | 16m 39s | 6,557 | 100% | 4% | 2.2s | 5.1s | `···▃▆█▃▂▂▂·········` | 0 | 0 |
| `product-requirements-expert` | 1 | 8 | 1m 12s | 0.0s | 1.3s | 0.9s | 0.0s | 8,864 | 100% | 37% | — | — | `····▃·█·▃▃·▃▃······` | 0 | 0 |
| `system-design-expert` | 2 | 13 | 2m 26s | 0.0s | 1.8s | 1.7s | 0.0s | 18,347 | 100% | 38% | 5.3s | 29s | `····▆·▆█▃▆▃·▃·▃····` | 0 | 0 |
| `feature-implementer-routine` | 2 | 26 | 3m 26s | 8m 10s | 1.9s | 1.5s | 0.0s | 33,821 | 100% | 35% | 4.3s | 20s | `····▄█▃▆▄▂▂▃▂▂·····` | 0 | 2 |
| `code-quality-reviewer` | 2 | 15 | 1m 1s | 1.9s | 0.4s | 1.6s | 0.0s | 8,982 | 100% | 39% | 2.7s | 10s | `·▃▃▃▆█▆▃▃▆▃········` | 0 | 0 |
| `test-reviewer` | 2 | 17 | 1m 45s | 2.0s | 0.4s | 2.3s | 0.0s | 16,084 | 100% | 46% | 3.0s | 18s | `·▂··█▄▅▂▄▂·▂·▂·····` | 0 | 0 |
| `security-reviewer` | 1 | 6 | 30s | 0.7s | 0.2s | 0.7s | 0.0s | 3,509 | 100% | 13% | — | — | `··▅·▅··█▅▅·········` | 0 | 0 |
| `doc-reviewer` | 2 | 14 | 1m 11s | 0.0s | 1.0s | 1.4s | 0.0s | 10,849 | 100% | 44% | 2.5s | 18s | `··▃▃██▃▃▆··▆·······` | 0 | 0 |
| `change-grader` | 1 | 5 | 43s | 0.0s | 0.2s | 1.0s | 0.0s | 5,164 | 100% | 23% | — | — | `······████·█·······` | 0 | 0 |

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
