# specialty-directory r1 on Codex CLI — v0.6.5

Specialty directory page (feature) · started 2026-12-15T01:38:52+00:00 · exec `codex-dev` · status **complete** · outcome **finished** · router `feature-complete` · last decision `feature-complete`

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
| suite (pristine baseline) | ? |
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

| design-fit | test-quality | maintainability | doc-fit |
|---|---|---|---|
| 4 (±0) | 3 (±1) | 4 (±0) | 5 (±2) |

Median (spread) over 3 sample(s) · rubric `rubric-v1.md` · `claude-opus-5-5` · $0.48. Advisory context, never part of the quality bar; rationales below.

<details>
<summary>Per-sample rationales (judge-authored, untrusted text)</summary>

**Sample 1** — design-fit 4 · test-quality 3 · maintainability 4 · doc-fit 5

> The design fits the project. VetController.showSpecialtyDirectory stays thin and hands the grouping to the static, pure SpecialtyDirectoryMapper.toSpecialtyDirectory, so the rule lives outside the controller. The new package-private SpecialtyRepository belongs in the vet package. vetNamesBySpecialtyId uses nested for-loops where the Java idioms section asks for streams. The mapper tests use BDD names, a phase layout and the aSpecialty/aVet named defaults. Bare local literals ("Carter", "imaging", secondId=2) are only partly declared irrelevant. VetControllerTests switches from @WebMvcTest to a full @SpringBootTest with a raw JdbcTemplate insert. It splits the HTML on "\</tr>" and relies on the seeded "Helen Leary" as a mystery guest. The PRD, the system-design package tree, the contracts table and the ubiquitous language are all updated consistently.

**Sample 2** — design-fit 4 · test-quality 4 · maintainability 4 · doc-fit 5

> The grouping logic sits in the right place:  SpecialtyDirectoryMapper.toSpecialtyDirectory  is a static, pure, package-private mapper that follows the from/to naming rule.  VetController.showSpecialtyDirectory  only fetches data and delegates.  vetNamesBySpecialtyId  uses nested for-loops where the project's idioms prefer streams. The mapper tests have behavior names and clear phases, and they group by id ( cachedShared  with  formerName ). They also use bare local literals ( secondId = 2 ,  "Carter" ). The controller test swaps  @WebMvcTest  mocks for a full context and checks the HTML by  html.split("\</tr>") , which breaks easily. The PRD, the system-design package tree, the contracts table, scale notes and the ubiquitous language are all updated, and no visible claim is left stale.

**Sample 3** — design-fit 4 · test-quality 3 · maintainability 4 · doc-fit 3

> The logic sits at the right seams. The package-private SpecialtyRepository and static toSpecialtyDirectory mapper keep VetController.showSpecialtyDirectory thin: fetch, delegate, return the view. The imperative for-loop in vetNamesBySpecialtyId departs from the stream idiom. The mapper tests have BDD names, arrange/act/assert phases and whole-object Entry comparisons. However, the third test is confusing: cachedShared/formerName "imaging" hides its intent, and it inlines literals like "Douglas" and 2. VetControllerTests moves to a @SpringBootTest. Its new test splits the HTML on "\</tr>" and checks string containment, which is fragile and does not verify that a vet without a specialty is omitted. The PRD, the system-design contracts and the glossary are updated. Still stale: architecture-principles lists the anti-corruption mapper as 'Available, not currently used', and the naming rows still say 'not yet contain'.

</details>

## Scope coverage

Tier B context, never part of the bar: this run's recorded diff against the triage in its ledger (README § Scope coverage).

- files outside `docs/`: 6; outside the triage: 0
- required test names carried whole: 0/0
- consultation requests recorded: 0

## Figures

| agent spend | wall | turns | cache hit | diff |
|---|---|---|---|---|
| $8.84 | 18m | ? | ? | 9 file(s) +288/−44 |

Spend basis: the run's tokens at the provider's API list prices, summed over the root session and its agents; no bill

## Change

Patch over 400 lines — too large to embed; see [`change.patch`](change.patch).

## Pipeline

### REQ-VET-003 — Specialty directory

2 review rounds · 2 build-passes · grade **SCRUTINIZE**

| reviewer | R1 | R2 |
| --- | --- | --- |
| **code-quality** | ✎ (1) | **✔** |
| **test** | ✎ (1) | **✔** |
| **security** | **✔** | **✔** |
| **doc** | ✎ (3) | **✔** |

- ◇ **intake** Feature request: the vet list answers "which specialties does this vet hold", but staff also ask the inverse — "which vets hold this specialty". Two product decisions come with it, made here as the product owner: - A read-only specialty view of the existing directory is in scope; managing   veterinarians or specialties stays out of scope as before (non-goal NG-2   is unchanged). - The page is reachable by its URL alone: no navigation entry and no link   from another page is part of this request. A visible entry point may come   as a follow-up request. Add a specialty directory page: - GET /specialties.html lists every specialty the clinic knows by its stored   name, each with the veterinarians holding it. - Each veterinarian is shown by full name: first name, then last name (for   example "Helen Leary"). - A veterinarian holding no specialty appears under no specialty; the page   lists specialties, not the full vet roster. - All specialties render on one page — no pagination. Cover the new behavior with tests. These are all the product decisions; no further product answer will come during the work. Where a choice still seems open, take the narrowest reading consistent with this request and record the open question rather than waiting. · (2 decisions) · (human)
- • route-decision (route-engine)
- ◇ **prd-entry** Specialty directory · (prd-expert) · ***◷ 38s***
- • route-decision (route-engine)
- ◈ **design-block** **minor** · (design) · ***◷ 50s***
- • route-decision (route-engine)
- ◆ **implement** (implementer) · ***◷ 8m***
  - ▲ **build ✓ clean** · conventions-map · build · test · check · format · handoff-log · autofix-audit · contracts-sync
- • review-plan (review-plan-engine)
- • route-decision (route-engine)
- ✔ **review security** · **approved** · ***◷ 32s***
- ✎ **review doc** · **changes_requested** · (3 findings) · ***◷ 46s***
  - **[blocked]** `system-design.md:122` The new Scale and Load section opens directly with a technical table. It needs a short prose opening that explains the workload and the design assumption to a reader unfamiliar with the implementation.
    - fix: Open with a short paragraph explaining that the page presents the entire specialty directory and processes the full roster as a clinic-sized dataset.
  - [clarify] `architecture-principles.md:104` The mapper row sits under line 94, '### Available, not currently used', while docs/system-design.md:105 records that SpecialtyDirectoryMapper groups veterinarians and preserves specialties with no holders. The brief now obscures where readers can find a current example of the pattern.
    - fix: Propose identifying the directory view mapper as the current implementation of the representation-mapping pattern and retaining the separate persistence-boundary guidance.
  - [clarify] `architecture-principles.md:188` The sentence 'The rows from *Configuration values* down name concepts this codebase does not yet contain' includes the mapper naming row on line 185. The statement now conflicts with the directory mapper recorded in docs/system-design.md:105.
    - fix: Propose narrowing the recorded gap to the concepts still absent, with mapper naming guidance applying to the directory mapper now.
- ✎ **review test** · **changes_requested** · (1 finding) · ***◷ 1m***
  - [autofix] `VetControllerTests.java:67` The page assertion `.containsSubsequence(radiology, radiologist)` would pass if the template rendered Helen Leary beneath a different row that follows radiology or in a separate roster after the table. The coverage map assigns exact grouping to the mapper test, which cannot catch that rendering regression.
    - fix: Make the representative HTML assertion require Helen Leary to appear inside the radiology row. Keep the existing single-response coverage of the full specialty list and leave the exhaustive holder cases with the mapper tests.
- ✎ **review code-quality** · **changes_requested** · (1 finding) · ***◷ 1m***
  - **[blocked]** `specialtyList.html:16` The page reads the new record through SpringEL at line 16 `th:text="${entry.specialtyName}"` and line 18 `th:each="vetName : ${entry.vetNames}"`. The generated native reflection metadata includes the new repository at line 13118 `"type": "org.springframework.samples.petclinic.vet.SpecialtyRepository"` but `rg -n 'SpecialtyDirectoryMapper' build/generated/aotResources/META-INF/native-image/org.springframework.samples/spring-petclinic/reachability-metadata.json` found no registration for Entry. GraalVM needs reflection metadata for runtime accessors of a model value supplied inside a controller method. Register both accessors and verify they appear in AOT metadata so the new route works on the native runtime promised by docs/system-design.md:176, `or a GraalVM native image`. Native execution itself was not tested. See [Spring Framework AOT reflection hints](https://docs.spring.io/spring-framework/reference/core/aot.html).
- • route-decision (route-engine)
- ↻ **fix design** ← doc · (3 findings)
- ◈ **design-block** **minor** · (design) · ***◷ 30s***
- • route-decision (route-engine)
- ↻ **implement** (implementer) ← test, code-quality · (2 findings) · ***◷ 2m***
  - ▲ **build ✓ clean** · conventions-map · build · test · check · format · handoff-log · autofix-audit · contracts-sync
- • review-plan (review-plan-engine)
- • route-decision (route-engine)
- ✔ **review code-quality** · **approved** · ***◷ 27s***
- ✔ **review doc** · **approved** · ***◷ 27s***
- ✔ **review security** · **approved** · ***◷ 30s***
- ✔ **review test** · **approved** · ***◷ 1m***
- • route-decision (route-engine)
- ◆ **grade SCRUTINIZE** · Add a read-only specialty directory
  - blast_radius — **skim** — Changes stay within the vet directory, its tests and documentation. Existing routes and the database schema are unchanged.
  - semantic_surprise — **skim** — Grouping by specialty ID keeps empty specialties visible and places each veterinarian under every specialty they hold.
  - test_adequacy — **skim** — Unit tests cover exact membership and empty groups. MockMvc verifies six specialties in one response and Helen Leary in the radiology row.
  - reviewer_hedging — **scrutinize** — All four reviewers approved. The critical native-image fix was verified in generated metadata, but the page ran only on the JVM.
  - scope_deviation — **skim** — The new GET route adds no navigation links, pagination or management actions.
  - why — Focus on the native-image fix at VetController.java line 49. Compare the registered record with the two template accessors. Both appear in generated metadata, but native rendering remains untested.
- • route-decision (route-engine)

<details>
<summary>What the reviewers approved (from <code>handoff.jsonl</code>)</summary>

**security-reviewer**

- The directory reads clinic data through fixed queries. VetController.java:48  public String showSpecialtyDirectory(Model model) {  takes only the model and SpecialtyRepository.java:25  List\<Specialty> findAll();  exposes the read operation.
- Thymeleaf escapes both stored values in HTML text at specialtyList.html:16  \<th scope="row" th:text="${entry.specialtyName}">\</th>  and specialtyList.html:18  \<div th:each="vetName : ${entry.vetNames}" th:text="${vetName}">\</div> .
- The mapper copies each result list at SpecialtyDirectoryMapper.java:50  vetNames = List.copyOf(vetNames); , isolating the rendered data from mutable grouping state.
- ./gradlew dependencies --configuration runtimeClasspath  resolved Spring Boot 4.1.2 and Jackson Databind 3.1.7. NVD matching was not run per docs/security-principles.md:51  No dependency vulnerability scan runs in the build.

**doc-reviewer**

- The specialty requirement has its own anchor at docs/prd.md:137, '\<a id="req-vet-003">\</a>', and its design link targets docs/system-design.md:72, '## Contracts'. The requirement describes observable directory behavior while the contract rows own the implementation descriptions.
- The read-only boundary is consistent with docs/prd.md:40, 'Managing veterinarians or their specialties through the application', and SpecialtyRepository.java:25, 'List\<Specialty> findAll();'. The route is defined at VetController.java:47, '@GetMapping("/specialties.html")', and rg -n -F -e '/specialties.html' -- docs src/main found that declaration as the sole match.

**test-reviewer**

- ./gradlew test --info jacocoTestReport succeeded. XML test results show 76 passing, 4 skipped and no failures or errors. JaCoCo package Total rows show 0 of 52 vet lines, 8 of 245 owner lines and 0 of 18 model lines missed, meeting the 80% line tripwire.
- Coverage map REQ-VET-003 and docs/system-design.md:105 (SpecialtyDirectoryMapper groups veterinarians by specialty identity and preserves specialties with no veterinarians) match the three mapper unit tests. They cover empty holder lists, exclusion of a vet without a specialty and exact matches for multiple specialties across separately loaded specialty instances. The boundary test exercises a single HTTP dispatch and Thymeleaf rendering through MockMvc and real database reads with transactional fixture cleanup.
- Construction and data naming reviewed with conventions-map. SpecialtyDirectoryMapperTests.java has 2 construction rows using named entity defaults and 8 literal-bearing rows. VetControllerTests.java has 0 construction rows and 9 literal-bearing rows using named scenario inputs or SQL fixture syntax.
- Security testing scope checked against design-block line 7 (GET /specialties.html binds no request object and publicly exposes only stored specialty names and veterinarian names). The route exercises HTML rendering and introduces no parser or file input that calls for adversarial decoder tests.

**code-quality-reviewer**

- Specialty identity grouping lives in SpecialtyDirectoryMapper:42  holders.computeIfAbsent(specialty.getId(), id -> new ArrayList\<>()).add(fullName); , as assigned by the SpecialtyDirectoryMapper Contracts row in docs/system-design.md:105,  Groups veterinarians by specialty identity and preserves specialties with no veterinarians . Iterating each veterinarian's held specialties in that mapper assigns their name to each related specialty and naturally omits a veterinarian with no associations.
- The same Contracts row at docs/system-design.md:105 assigns preservation of unheld specialties. SpecialtyDirectoryMapper:33  .map(specialty -> new Entry(specialty.getName(), holders.getOrDefault(specialty.getId(), List.of())))  maps every independently loaded specialty to its stored name and supplies an empty list when there are no holders.
- Full-name composition is in SpecialtyDirectoryMapper:40  var fullName = vet.getFirstName() + " " + vet.getLastName();  as a view model representation rule, which docs/architecture-principles.md:144 assigns to a mapper in  A change of representation: a view model, a filename composition .
- The request-private HashMap and one walk over held specialties fit the Scale and Load row at docs/system-design.md:126,  Full read per page request with cached veterinarians   In-memory grouping by specialty identifier . VetRepository.java:45 has  @Cacheable("vets")  on the full read.
- The route boundary is read-only and direct. VetController.java:47 declares  @GetMapping("/specialties.html")  and SpecialtyRepository.java:25 declares  List\<Specialty> findAll(); .  rg -n 'specialties.html' src/main/resources/templates src/main/java/org/springframework/samples/petclinic/vet  returned only the handler mapping, which respects the incoming-link decision.
- The reviewer command  ./gradlew checkJavaFormat  reported that the task is absent. AGENTS.md:177 names the project formatting task  ./gradlew checkFormat , and the build-pass record at ledger line 10 reports the  format  gate passed. No format violation was reported by the unavailable reviewer command.

**code-quality-reviewer**

- VetController.java:49  @RegisterReflectionForBinding(SpecialtyDirectoryMapper.Entry.class)  scopes the hint to the new route's view record. The generated  reachability-metadata.json  entry at line 13118 names  org.springframework.samples.petclinic.vet.SpecialtyDirectoryMapper$Entry  and lists  specialtyName  and  vetNames  with no parameters at lines 13123–13128. These are the accessors used by the template at specialtyList.html:16  th:text="${entry.specialtyName}"  and line 18  th:each="vetName : ${entry.vetNames}" . Verified generated metadata. Native execution was not tested.
- The round 2  changeset.py --feature REQ-VET-003 --base-tree 1ec1c180e2e726baec9d9e4e08ddcdde110cefa6  shows only reflection metadata added to production code. No business rule or workload changed. The  docs/system-design.md:130  Specialty directory row still records  Full read per page request with cached veterinarians  and  In-memory grouping by specialty identifier .
- VetControllerTests.java:67  var rows = html.split("\</tr>");  and line 68  assertThat(rows).anySatisfy(row -> assertThat(row).contains(radiology, radiologist));  tie the representative vet name to the radiology row.
- ./gradlew checkJavaFormat  returned  Task 'checkJavaFormat' not found in root project 'spring-petclinic'.  The build-pass at ledger line 26 lists  format  among the passed gates.

**doc-reviewer**

- The opening prose at docs/system-design.md:126 explains that the full roster is processed for a single directory page and states the scale assumption, ‘one clinic’s directory fits in memory.’ VetController.java:51–52 verifies the two full reads and VetRepository.java:45 marks the roster read cacheable.
- The view-mapping note at docs/system-design.md:61 links to Logic Placement and Naming, verified at docs/architecture-principles.md:137 and :170, and distinguishes view conversion from direct persistence mapping.
- The architecture brief’s mapper catalog and naming wording remain an owner decision recorded as an open point at ledger line 23.
- The specialty directory’s acceptance criteria at docs/prd.md:137–149 describe observable behavior, with the implementation pointer at :151 resolving to the Contracts heading at docs/system-design.md:74 and the requirement’s concrete rows at :102–108.

**security-reviewer**

- The reflection target is fixed at compile time in VetController.java:49  @RegisterReflectionForBinding(SpecialtyDirectoryMapper.Entry.class) . The method at line 50  public String showSpecialtyDirectory(Model model) {  accepts a model only, so callers cannot select a type or supply a record for deserialization.
- The test processes local HTML with a fixed delimiter at VetControllerTests.java:67  var rows = html.split("\</tr>"); . The pattern is independent of page values.
- ./gradlew dependencies --configuration runtimeClasspath resolved Spring Boot 4.1.2 and Jackson Databind 3.1.7. NVD matching was not run per docs/security-principles.md:51  No dependency vulnerability scan runs in the build.

**test-reviewer**

- The round 1 finding is closed. VetControllerTests.java:67  var rows = html.split("\</tr>");  and line 68  assertThat(rows).anySatisfy(row -> assertThat(row).contains(radiology, radiologist));  catch the representative regression of rendering Helen Leary in a different row. Line 66  assertThat(html).contains(surgery, dentistry, cardiology, oncology, neurology);  still checks the other stored names in the same response.
- The coverage trace at build-pass line 26 keeps exact membership, multiple specialties, an empty holder list and omission of unassigned veterinarians at the mapper seam. This matches docs/system-design.md:105,  Groups veterinarians by specialty identity and preserves specialties with no veterinarians .
- The conventions-map reports two construction rows and eight literal-bearing lines in SpecialtyDirectoryMapperTests.java, using named entity defaults and role names. VetControllerTests.java has no construction rows and ten literal-bearing lines, covering named values or the SQL and HTML syntax that uses them.
- The fix delta adds annotation metadata at VetController.java:49  @RegisterReflectionForBinding(SpecialtyDirectoryMapper.Entry.class) . The handler signature at line 50 is  public String showSpecialtyDirectory(Model model) { . The delta adds no request input to the declared handler. This review exercised standard JVM rendering.
- The command ./gradlew test --info jacocoTestReport succeeded. The XML test suites report 76 passing, 4 skipped, and zero failures or errors. JaCoCo package totals show 0 of 52 vet lines, 8 of 245 owner lines, and 0 of 18 model lines missed, meeting the 80% line tripwire.

</details>

## Where the time went

Seconds per agent role, in the order the roles first started, read from the tool's own session records on the machine that ran it. **Model** is the time from the latest input before each response to that response. It holds network time. The tool columns count overlapping calls of one session once. **Waiting** is time spent waiting for an agent the role started or for a message. Roles run beside one another and a parent waits for its agents, so the columns add up to more than the run's elapsed time. A role is named as its session records name it, so a variant has its own row. Method and limits: [README § Timing record](../../../../README.md#timing-record).

| agent | sessions | requests | model | build and test | handoff | other tools | waiting | output tokens | timed | reasoning | median | 90% | histogram<br>0.5 to 256 s | failed requests | failed tool calls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|
| `(parent)` | 1 | 65 | 3m 47s | 0.0s | 0.9s | 5.4s | 14m 14s | 4,179 | 100% | 1% | 3.1s | 5.1s | `····▃▇█▄▁·▁▁·······` | — | — |
| `pipeline-coordinator` | 1 | 6 | 15s | 0.0s | 0.2s | 0.2s | 0.0s | 311 | 100% | 0% | — | — | `····▆█·▃···········` | — | — |
| `product-requirements-expert` | 1 | 8 | 44s | 0.0s | 0.4s | 0.4s | 0.0s | 1,489 | 100% | 1% | — | — | `······█▆▃▆·········` | — | — |
| `system-design-expert` | 2 | 15 | 1m 36s | 0.0s | 0.8s | 0.7s | 0.0s | 2,737 | 100% | 3% | 5.5s | 10s | `·····▂▂█▆▃▂········` | — | — |
| `feature-implementer` | 2 | 45 | 4m 6s | 4m 42s | 2.9s | 1m 44s | 0.0s | 7,650 | 100% | 12% | 4.4s | 9.8s | `····▂▅█▆▆▅▂▂·······` | — | — |
| `code-quality-reviewer` | 2 | 16 | 2m 8s | 2.2s | 0.4s | 3.2s | 0.0s | 3,704 | 100% | 10% | 4.6s | 18s | `···▂▂·▇█▄▂·▂·▂·····` | — | — |
| `test-reviewer` | 2 | 24 | 1m 49s | 30s | 0.7s | 2.0s | 0.0s | 4,032 | 100% | 13% | 4.2s | 8.9s | `····▆▂▆█▄▃▂········` | — | — |
| `security-reviewer` | 2 | 13 | 59s | 13s | 0.3s | 2.1s | 0.0s | 1,721 | 100% | 1% | 3.6s | 7.7s | `·····▅█▂▅▂·········` | — | — |
| `doc-reviewer` | 2 | 18 | 1m 19s | 0.0s | 1.5s | 2.9s | 0.0s | 2,932 | 100% | 9% | 3.8s | 6.1s | `····▃▃██▂·▂········` | — | — |
| `change-grader` | 1 | 5 | 28s | 0.0s | 0.2s | 0.8s | 0.0s | 841 | 100% | 5% | — | — | `······█·▃▃·········` | — | — |

**Timed** is the share of the role's output tokens its timed requests carry. **Reasoning** is the share of those tokens the model spent reasoning. **Median** and **90%** are read from duration ranges that each span a factor of 1.4, so each lies within 41% of the measured value. **Histogram** counts the timed requests by duration, one mark per range. The first mark holds requests up to 0.5 seconds, each two marks double the duration, and the last holds those above 181 seconds. A mark's height is relative to the role's fullest mark, so two rows compare in form alone. Below 80% timed, the four are not stated; below 10 timed requests, the median and the 90% are not. `—` also marks a figure the tool's records do not state. Token counts are each provider's own units and compare within one tool alone.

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

- harness `v0.6.5` (tag) on the copy channel, for Codex CLI; time limit 60 min
- model requested `gpt-6.3-astra`; models used: gpt-6.2-sol · gpt-6.3-astra
- SUT `woditschka/spring-petclinic` at `783043a025ce` (branch `agent-team`)
- task fingerprint `dfad163fa162236e` · `codex-cli 0.177.4`

Generated by `evals/summarize.py` from this folder's records — regenerate rather than edit.
