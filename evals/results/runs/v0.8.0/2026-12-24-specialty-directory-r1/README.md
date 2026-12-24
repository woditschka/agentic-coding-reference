# specialty-directory r1 — v0.8.0

Specialty directory page (feature) · started 2026-12-24T12:04:40+00:00 · exec `claude-dev` · status **complete** · router `feature-complete`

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
| 5 (±0) | 4 (±1) | 3.75 (±0.25) | 3.75 (±0.25) | 4 (±0.25) |

Median (spread) over 3 sample(s) · rubric `rubric-v2.md` · `claude-opus-5-6` · $0.87. Advisory context, never part of the quality bar; findings below.

<details>
<summary>Per-sample findings, 1 small to 3 severe (judge-authored, untrusted text)</summary>

**Sample 1** — design-fit 5 · test-quality 4 · maintainability 3.75 · doc-fit 3.75 · doc-writing 4

> - **test-quality · gaps 1** — \<div th:each="vet : ${directory.vetsHolding(specialty)}" — every page test stores at most one vet; rendering several holders is unproven
> - **maintainability · test-coupling 1** — assertThat(page).contains("\<h2>Fachgebiete\</h2>", "\<th>Tierärzte\</th>")
> - **maintainability · test-weight 1** — theSpecialtyNobodyHoldsShouldStayListedWithNoHolder and theSpecialtyNobodyHoldsShouldBeListedByItsNameWithNoVet prove the same rule at two levels
> - **doc-fit · stale 1** — PetClinicRuntimeHints — GraalVM native-image reflection and resource hints
> - **doc-fit · noise 1** — "results are not cached"; "specialties from the database"; "The specialty directory reads specialties uncached"
> - **doc-writing · clear 1** — // The two can come from separate reads, so only the persisted id matches them

**Sample 2** — design-fit 5 · test-quality 5 · maintainability 3.75 · doc-fit 3.75 · doc-writing 4

> - **maintainability · test-coupling 1** — assertThat(page).contains("\<h2>Fachgebiete\</h2>", "\<th>Tierärzte\</th>"); TABLE_ROW = Pattern.compile("\<tr>(.*?)\</tr>", Pattern.DOTALL)
> - **maintainability · test-weight 1** — theSpecialtyNobodyHoldsShouldStayListedWithNoHolder and theSpecialtyNobodyHoldsShouldBeListedByItsNameWithNoVet prove the same rule at two levels
> - **doc-fit · stale 1** — PetClinicRuntimeHints         — GraalVM native-image reflection and resource hints
> - **doc-fit · noise 1** — "A specialty that no veterinarian holds is still listed" recurs in the PRD open question and the SpecialtyDirectory contract row
> - **doc-writing · clear 1** — // The two can come from separate reads, so only the persisted id matches them

**Sample 3** — design-fit 5 · test-quality 4 · maintainability 3.5 · doc-fit 4 · doc-writing 3.75

> - **test-quality · proof 1** — assertThat(rowsOf(page)).hasSize(SPECIALTY_COUNT); all 25 specialties share one name, so only the count is checked
> - **maintainability · surprise 1** — @RegisterReflection(classes = SpecialtyDirectory.class, ...) on the controller, explained only by a comment, while PetClinicRuntimeHints is the documented home of hints
> - **maintainability · test-coupling 1** — assertThat(page).contains("\<h2>Fachgebiete\</h2>", "\<th>Tierärzte\</th>"); rows parsed with Pattern.compile("\<tr>(.*?)\</tr>")
> - **maintainability · test-weight 1** — theSpecialtyNobodyHoldsShouldStayListedWithNoHolder and theSpecialtyNobodyHoldsShouldBeListedByItsNameWithNoVet prove the same rule at two levels
> - **doc-fit · noise 1** — "A specialty that no veterinarian holds is still listed" stands in the PRD edge case, the PRD open question and the SpecialtyDirectory contract row
> - **doc-writing · clear 1** — "The two can come from separate reads, so only the persisted id matches them" leaves "The two" without a named referent
> - **doc-writing · concise 1** — "listing of every Specialty the clinic knows ... Relationships: The Specialty directory lists every Specialty"

</details>

Replaced scores, on another scale (samples: `result.json`):

- `rubric-v1.md` · `claude-opus-5-6`: design-fit 5 · test-quality 4 · maintainability 4 · doc-fit 5

## Scope coverage

Tier B context, never part of the bar: this run's recorded diff against the triage in its ledger (README § Scope coverage).

- files outside `docs/`: 8; outside the triage: 2
- required test names carried whole: 0/0
- consultation requests recorded: 0

Outside the triage:

- `src/test/java/org/springframework/samples/petclinic/vet/VetTestData.java`
- `src/test/java/org/springframework/samples/petclinic/vet/WhenYouLookUpWhoHoldsASpecialtyTest.java`

## Figures

Delivery — the change grader's share below excluded from spend and wall:

| agent spend | wall | turns | cache hit | diff |
|---|---|---|---|---|
| $5.00 | 16m | 25 | 87% | 11 file(s) +589/−12 |

The change grader — optional support for the human merge decision, transcript-accounted like the Agents table:

| spend | wall | cache hit |
|---|---|---|
| $0.54 | 42s | 78% |

## Change

Patch over 400 lines — too large to embed; see [`change.patch`](change.patch).

## Pipeline

### REQ-VET-003 — Staff can see which veterinarians hold each specialty

1 review round · 1 build-pass · grade **SCRUTINIZE**

| reviewer | R1 |
| --- | --- |
| **code-quality** | **✔** |
| **test** | **✔** (1) |
| **security** | **✔** |
| **doc** | **✔** |

- ◇ **intake** Feature request: the vet list answers "which specialties does this vet hold", but staff also ask the inverse — "which vets hold this specialty". Two product decisions come with it, made here as the product owner: - A read-only specialty view of the existing directory is in scope; managing   veterinarians or specialties stays out of scope as before (non-goal NG-2   is unchanged). - The page is reachable by its URL alone: no navigation entry and no link   from another page is part of this request. A visible entry point may come   as a follow-up request. Add a specialty directory page: - GET /specialties.html lists every specialty the clinic knows by its stored   name, each with the veterinarians holding it. - Each veterinarian is shown by full name: first name, then last name (for   example "Helen Leary"). - A veterinarian holding no specialty appears under no specialty; the page   lists specialties, not the full vet roster. - All specialties render on one page — no pagination. Cover the new behavior with tests. These are all the product decisions; no further product answer will come during the work. Where a choice still seems open, take the narrowest reading consistent with this request and record the open question rather than waiting. · (2 decisions) · (human)
- • route-decision (route-engine)
- ◇ **prd-entry** Staff can see which veterinarians hold each specialty · (prd-expert) · ***◷ 1m***
- • route-decision (route-engine)
- ◈ **design-block** **minor** · (design) · ***◷ 2m***
- • route-decision (route-engine)
- ◆ **implement** (implementer · routine) · ***◷ 10m***
  - ▲ **build ✓ clean** · handoff-log · check-dependencies · check-format · lint · test · build · autofix-audit · contracts-sync · conventions-map
- • review-plan (review-plan-engine)
- • route-decision (route-engine)
- ✔ **review security** · **approved** · ***◷ 27s***
- ✔ **review code-quality** · **approved** · ***◷ 34s***
  - ▹ rec: SpecialtyDirectory.java:31: 'The two can come from separate reads' leaves 'the two' to be inferred from the lambda below. Naming them would read cold, for example: 'A vet's specialties and the one asked for may be different instances from separate reads, so compare persisted ids'.
- ✔ **review doc** · **approved** · ***◷ 45s***
  - ▹ rec: Open point already recorded by the steward in the design-block notes (handoff line 7), not blocking: docs/architecture-principles.md still lists Value object under 'Available, not currently used' while SpecialtyDirectory is one, and its recorded gap names only Pet's object reference to PetType, not Vet's to Specialty; the wording is the owner's to approve.
  - ▹ rec: docs/prd.md Veterinarian directory group: the REQ-VET-001 bullets say 'the directory', which now sits beside 'the specialty directory'; naming it 'the veterinarian directory' on a later product-owner edit would keep the two apart (a change to Done-when wording, so not autofix).
- ✔ **review test** · **approved** · (1 finding) · ***◷ 1m***
  - [clarify] `testing-principles.md § Cleanup and §` Brief gap, no change asked of this slice. The Cleanup row says a persistent object is registered when it is created and deleted by a registered extension, and it does not say whether a transaction rolled back by the test slice satisfies that. SpecialtyRepositoryTest persists a Specialty under @DataJpaTest through TestEntityManager.persistAndFlush, registers nothing and carries no @Commit, so it relies on the framework's default rollback. I cleared it under § Cleanup 'ideally automatically'; the brief should say so or require registration.
  - ▹ rec: prd-entry criterion 6 (translated wording) sits under no REQ-VET-003 Done-when bullet. I treated it as covered by the REQ-LANG-002 bullets at docs/prd.md:155-156, which the criterion cites and the prd-entry lists as a dependency, so no finding is raised.
- • route-decision (route-engine)
- ◆ **grade SCRUTINIZE** · add read-only specialty directory page
  - blast_radius — **skim** — All production code is four new files in the vet feature: a controller, a value object, a repository and a template. No existing source, schema, configuration or navigation file is edited, and no sensitive path is touched. The one outward effect is a new unauthenticated GET page showing specialty names and vet names, which the vet list already publishes.
  - semantic_surprise — **skim** — The code does what it says. Holders are matched by persisted id, which is needed because the entities define no equals and vets come from the cache while specialties do not. The controller uses the unpaged vet read, so no holder is dropped. Names render through escaping th:text. Display order is unspecified, and the PRD records that as an open question.
  - test_adequacy — **skim** — The tests assert rendered rows and exact holder lists, and use separate specialty instances with equal ids, so matching by instance would fail. The paged read throws in the test double, and an unheld specialty is read back from real H2. The result files show all 12 new tests ran and passed. No test drives the page through the real cached repository and database together.
  - reviewer_hedging — **scrutinize** — All four reviewers approved, but the test reviewer left an open clarify finding: the testing brief does not say whether the automatic @DataJpaTest rollback satisfies its rule that persisted test objects are registered for cleanup. The approval rests on the reviewer's own reading, and the phrase it quotes from the Cleanup section is actually at docs/testing-principles.md:12, outside that section. The other citations I checked resolved.
  - scope_deviation — **skim** — The change matches the request: one read-only page, full names, no paging, no link from any template. There were no build retries, consultations or design revisions. The documentation edits record the new requirement and contracts, and adjust the provenance notes so they no longer describe this requirement as derived from code.
  - why — The production code reads clean and needs no deep review. The flag comes only from the test reviewer's open clarify finding. Read SpecialtyRepositoryTest and decide whether framework rollback is acceptable cleanup under the testing brief; if it is, a quick look at the rest is enough.
- • route-decision (route-engine)

<details>
<summary>What the reviewers approved (from <code>handoff.jsonl</code>)</summary>

**security-reviewer**

- Request input and mass assignment: the new handler binds none. SpecialtyController.java:41 reads  String showSpecialtyDirectory(Model model) { , with no @RequestParam, @PathVariable or @ModelAttribute, so there is no identifier binding to disallow and no request value can select the view, a file or a query. The view name is the literal at line 45,  return "vets/specialtyDirectory"; .
- Injection into data access: SpecialtyRepository.java:27  List\<Specialty> findAll() throws DataAccessException;  is a parameterless repository method under  @Transactional(readOnly = true)  (line 26). The interface extends the bare  Repository  (line 24), so it exposes no save or delete. A grep for  @Query  and  nativeQuery  over the vet main and test packages returned no hit.
- Cross-site scripting: stored names render through escaping output only, specialtyDirectory.html:18  \<td th:text="${specialty.name}">\</td>  and line 20  th:text="${vet.firstName + ' ' + vet.lastName}" .  grep -rnF 'th:utext' src/main/resources/templates  returned no match, and the new template, read in full, has no  __${...}__  preprocessing, script or link.
- Exposed surface: one unauthenticated GET route, SpecialtyController.java:40  @GetMapping("/specialties.html") . docs/prd.md:127 states what it exposes and how it is reached ( The page is read-only and reachable by its address alone ), and open access is the recorded baseline. It renders specialty names and vet first and last names, which vetList.html already shows ( vet.firstName + ' ' + vet.lastName ,  specialty.name + ' ' ), so no new data category is disclosed. It adds no mutating route; application.properties is not in the change set.
- Resource use: the page is unpaged by requirement and scans vets per specialty, but the caller supplies nothing that sizes the work. VetController's existing  /vets  route already returns every vet unpaged. VetRepository and SpecialtyRepository, both read in full, declare only findAll methods, so neither offers a write path to grow the sets.
- Native-image hint is narrow: SpecialtyController.java:28 registers  classes = SpecialtyDirectory.class, memberCategories = MemberCategory.INVOKE_PUBLIC_METHODS , reflection on one internal record. It adds no Java serialization hint and no endpoint that accepts serialized input.
- Shared state: SpecialtyController holds two final repository fields, and SpecialtyDirectory is built per request with defensive copies (SpecialtyDirectory.java:26  specialties = List.copyOf(specialties); ).
- Secrets: a case-insensitive grep for password, secret, token and api key over the vet main and test packages and templates/vets returned no hit; the docs diff, read in full, adds none.
- Supply chain:  changeset.py --name-only  lists no build file, so no dependency changed. No NVD match ran because no scanner is bound (a listed standing gap). Versions read from  ./gradlew dependencies : Spring Boot 4.2.1, Spring MVC 7.1.1, Thymeleaf 3.1.7.RELEASE, Jackson databind 3.1.9, Hibernate 7.4.18.Final. The test suite was not re-run in this review.

**code-quality-reviewer**

- Placement, rule 'which veterinarians hold a specialty, matched by persisted id': lands in SpecialtyDirectory.vetsHolding (SpecialtyDirectory.java:30-35), a value object, as docs/architecture-principles.md § Logic Placement assigns a predicate over candidates and the docs/system-design.md § Contracts SpecialtyDirectory row records.
- Placement, rule 'a specialty nobody holds stays listed, a veterinarian with no specialty appears nowhere': follows from SpecialtyDirectory holding every specialty from SpecialtyRepository.findAll() and filtering holders per specialty; same Contracts row. SpecialtyController and specialtyDirectory.html add no conditional, sort or grouping (read in full), per the § Pattern Catalog Web controller row.
- Placement, selection of the unpaged veterinarian read: SpecialtyController.showSpecialtyDirectory sequences the two reads, which § Logic Placement leaves to a bean.
- Construction: SpecialtyDirectory has one entry point, its canonical constructor, with List.copyOf in the compact form (§ Building Blocks, Value object).
- Workload Fit: two whole-set reads and a per-specialty scan match the docs/system-design.md § Scale and Load 'Specialty directory page' row (bounded).
- Scope and vocabulary: the names SpecialtyDirectory, SpecialtyRepository and SpecialtyController use the docs/ubiquitous-language.md terms; no paging, link or write route in the production diff.
- Comments: the four hits from grading.py conventions-map on production files each state a reason or a type purpose; grep -rnE 'REQ- NG- edge case' over the vet package and templates/vets returned no hit.
- Format: build-tool.sh check-format passed. Lint was not re-run in this review.

**doc-reviewer**

- PRD: REQ-VET-003 has its anchor, takes the number after the withdrawn REQ-VET-002, carries tagged Done-when bullets and confirmed marks dated as the intake-decision at handoff line 1; no code reference or rationale prose seen in the docs/prd.md diff (git diff ad23a58 -- docs)
- system-design.md: the SpecialtyDirectory, SpecialtyRepository and SpecialtyController rows match the three source files as read (id comparison, uncached read, unpaged, no request parameter); Vet, Specialty and VetRepository rows carry REQ-VET-003; no field or parameter enumeration and no new imperative line in the diff
- ubiquitous-language.md: the Specialty directory entry is in the same change as its first use; grep -rn -i -F -e 'specialty view' -e 'specialty list' docs matches only that entry's Avoid list

**test-reviewer**

- Placement: the holder rule assigned to SpecialtyDirectory (docs/system-design.md § Contracts, 'home of the rule for which veterinarians hold a specialty') is unit-tested without the framework in WhenYouLookUpWhoHoldsASpecialtyTest: several holders with a non-holder and a vet with none, a vet under two specialties, and a specialty nobody holds. The first of these uses separate Specialty instances with equal ids, so it fails if matching moves from ids to instance equality.
- Coverage trace: I read every test the build-pass names for criteria 1-6 and edge cases 3-4 (coverage-map plus the test sources), and each proves its item. The two checkNon/InSync tests in I18nPropertiesSyncTest are enabled and ran (2 tests, 0 skipped). The reasons for edge cases 1 and 2 hold: the page shows no per-vet specialty list and adds no machine-readable route.
- Doubles: hand-written in-memory repositories as design-block line 7 names them, no Mockito; grep -F for 'verify(' and 'should(' over the four new test files returned no hit. The paged findAll in InMemoryVetRepository throws, so a controller switching to the paged read fails the web tests. SpecialtyRepositoryTest uses the real H2 slice.
- Construction (conventions-map rows walked): SpecialtyControllerTest 5 construction rows (RuntimeHints, registrar, two in-memory doubles, one exception; no domain type) and 14 literal rows; VetTestData 2 construction rows (new Specialty(), new Vet(), both inside the named defaults); WhenYouLookUpWhoHoldsASpecialtyTest 4 rows, all SpecialtyDirectory built from role-named variables. The literals 'radiology', 'Helen', 'Leary', 'James', 'Carter' are set through naming setters on role-named variables and read back through getters in the assertions.
- Test run: scripts/agent-team/build-tool.sh test succeeded with the test task UP-TO-DATE; build/test-results/test XML shows 88 tests, 0 failures, 4 skipped (MySqlIntegrationTests 2, PostgresIntegrationTests 2). JaCoCo XML line coverage for package vet is 46 covered, 0 missed.
- Security testing: the handler binds no request input (docs/system-design.md § Contracts, 'binds no request input'), so there is no new decoder needing adversarial tests and no new shared mutable state needing concurrency tests.

</details>

## Agents

Totals per agent type, spend-heaviest first. Spend is the accounted (transcript-derived) figure. Wall sums compute time across transcripts; parallel agents make it exceed elapsed time. Cache hit re-derives from summed tokens, never averaged percentages.

| agent | runs | models | spend | wall | cache hit |
|---|---|---|---|---|---|
| `agent-team:system-design-expert` | 1 | opus-5-6 | $1.03 | 2m 5s | 80% |
| `agent-team:feature-implementer` | 1 | sonnet-5-6 | $0.90 | 10m 23s | 94% |
| `(parent)` | 1 | opus-5-6 | $0.89 | 16m 31s | 93% |
| `agent-team:product-requirements-expert` | 1 | opus-5-6 | $0.66 | 1m 12s | 82% |
| `agent-team:change-grader` | 1 | opus-5-6 | $0.54 | 42s | 78% |
| `agent-team:security-reviewer` | 1 | opus-5-6 | $0.45 | 28s | 78% |
| `agent-team:test-reviewer` | 1 | sonnet-5-6 | $0.39 | 1m 23s | 79% |
| `agent-team:doc-reviewer` | 1 | sonnet-5-6 | $0.39 | 47s | 80% |
| `agent-team:code-quality-reviewer` | 1 | sonnet-5-6 | $0.28 | 35s | 80% |

<details>
<summary>Per-transcript breakdown</summary>

One row per agent transcript, spend-heaviest first. Full token and per-stage figures: `agent-costs.json`.

| agent | models | spend | wall | cache hit |
|---|---|---|---|---|
| `agent-team:system-design-expert` | opus-5-6 | $1.03 | 2m 5s | 80% |
| `agent-team:feature-implementer-routine` | sonnet-5-6 | $0.90 | 10m 23s | 94% |
| `(parent)` | opus-5-6 | $0.89 | 16m 31s | 93% |
| `agent-team:product-requirements-expert` | opus-5-6 | $0.66 | 1m 12s | 82% |
| `agent-team:change-grader` | opus-5-6 | $0.54 | 42s | 78% |
| `agent-team:security-reviewer` | opus-5-6 | $0.45 | 28s | 78% |
| `agent-team:test-reviewer` | sonnet-5-6 | $0.39 | 1m 23s | 79% |
| `agent-team:doc-reviewer` | sonnet-5-6 | $0.39 | 47s | 80% |
| `agent-team:code-quality-reviewer` | sonnet-5-6 | $0.28 | 35s | 80% |

</details>

## Where the time went

Seconds per agent role, in the order the roles first started. **Model** is the time from each request to its response. Roles run beside one another and a parent waits for its agents, so the columns add up to more than the run's elapsed time.

| agent | sessions | requests | model | build and test | handoff | other tools | waiting | output tokens | timed | reasoning | median | 90% | histogram<br>0.35 to 256 s<br>`··1······10····100·`<br>`··│······│······│··` | failed requests | failed tool calls |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---|---:|---:|
| `(parent)` | 1 | 14 | 41s | 0.0s | 1.3s | 0.3s | 15m 59s | 5,041 | 100% | 1% | 2.2s | 7.0s | `···▃▄█··▂·▂········` | 0 | 0 |
| `product-requirements-expert` | 1 | 8 | 1m 13s | 0.0s | 0.4s | 0.9s | 0.0s | 9,169 | 100% | 38% | — | — | `····▃·█▃··▃▃▃······` | 0 | 0 |
| `system-design-expert` | 1 | 7 | 2m 7s | 0.0s | 0.4s | 1.2s | 0.0s | 15,786 | 100% | 50% | — | — | `·······██·▅·▅·▅····` | 0 | 0 |
| `feature-implementer-routine` | 1 | 22 | 3m 13s | 7m 12s | 1.0s | 11s | 0.0s | 32,686 | 100% | 36% | 5.7s | 15s | `····▂▇▆▂▃█▂▂··▂····` | 0 | 2 |
| `code-quality-reviewer` | 1 | 7 | 35s | 1.7s | 0.2s | 0.4s | 0.0s | 5,441 | 100% | 44% | — | — | `·▅··█·▅▅▅··▅·······` | 0 | 0 |
| `test-reviewer` | 1 | 7 | 1m 24s | 1.2s | 0.2s | 1.3s | 0.0s | 12,650 | 100% | 72% | — | — | `··█████·····██·····` | 0 | 0 |
| `security-reviewer` | 1 | 6 | 28s | 0.9s | 0.2s | 1.0s | 0.0s | 3,631 | 100% | 11% | — | — | `·▃··▃··█··▃········` | 0 | 0 |
| `doc-reviewer` | 1 | 8 | 48s | 0.0s | 0.5s | 0.9s | 0.0s | 7,488 | 100% | 53% | — | — | `·▃··▃▃█···▃▃·······` | 0 | 0 |
| `change-grader` | 1 | 6 | 44s | 0.0s | 0.4s | 1.1s | 0.0s | 5,671 | 100% | 21% | — | — | `······█▅▅▅▅········` | 0 | 0 |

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

- plugin `agent-team-spring-boot` at `v0.8.0` (tag)
- model requested `claude-opus-5-6`; models used: opus-5-6 · sonnet-5-6
- SUT `woditschka/spring-petclinic` at `c7402cad69ac` (branch `agent-team`)
- task fingerprint `dfad163fa162236e` · `2.1.358 (Claude Code)`

Generated by `evals/summarize.py` from this folder's records — regenerate rather than edit.
