# specialty-directory r2 — v0.7.1

Specialty directory page (feature) · started 2026-12-18T23:26:11+00:00 · exec `claude-dev` · status **complete** · router `feature-complete`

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
| 5 (±0) | 2.75 (±1) | 3.75 (±0.25) | 4 (±0) | 3.75 (±0.25) |

Median (spread) over 3 sample(s) · rubric `rubric-v2.md` · `claude-opus-5-6` · $0.83. Advisory context, never part of the quality bar; findings below.

<details>
<summary>Per-sample findings, 1 small to 3 severe (judge-authored, untrusted text)</summary>

**Sample 1** — design-fit 5 · test-quality 3.75 · maintainability 3.75 · doc-fit 4 · doc-writing 3.5

> - **test-quality · proof 1** — assertThat(page).contains(HELD_SPECIALTY_NAME, OTHER_SPECIALTY_NAME, ...) never checks which specialty the holder is listed under; SpecialtyDirectoryTests catches wrong grouping
> - **test-quality · gaps 1** — th:if="${heldByNone}": no test asserts the none marker is absent for a held specialty
> - **maintainability · surprise 1** — record Entry(String specialtyName, List\<String> holders): holders carries full names, while the glossary defines Holder as a Veterinarian
> - **maintainability · test-coupling 1** — .contains("\<span>" + messages.getMessage(HELD_BY_NONE_MESSAGE_KEY, null, PAGE_LOCALE) + "\</span>")
> - **doc-fit · noise 1** — "A veterinarian holding no specialty appears under none" repeats in the PRD criterion and the glossary's Specialty directory entry
> - **doc-writing · clear 1** — It reads the same holdings as the Veterinarian directory, inverted; a Veterinarian holding no Specialty appears in it nowhere.
> - **doc-writing · exact 1** — then a sort per list; simplest readable form
> - **doc-writing · right-level 1** — Built by one static pure function from all specialties and all veterinarians, matching holdings by specialty identity

**Sample 2** — design-fit 5 · test-quality 2.75 · maintainability 4 · doc-fit 4 · doc-writing 3.75

> - **test-quality · proof 1** — assertThat(page).contains(HELD_SPECIALTY_NAME, OTHER_SPECIALTY_NAME, HOLDER_FIRST_NAME + " " + HOLDER_LAST_NAME) never checks the holder sits under the held specialty
> - **test-quality · gaps 2** — \<span th:if="${heldByNone}" th:text="#{none}">: no test asserts the none label is absent for a held specialty
> - **maintainability · test-coupling 1** — .contains("\<span>" + messages.getMessage(HELD_BY_NONE_MESSAGE_KEY, null, PAGE_LOCALE) + "\</span>")
> - **doc-fit · noise 1** — "A veterinarian holding no specialty appears under none" stands in the PRD prose, its Done-when list and the glossary
> - **doc-writing · exact 1** — then a sort per list; simplest readable form
> - **doc-writing · right-level 1** — Built by one static pure function from all specialties and all veterinarians, matching holdings by specialty identity

**Sample 3** — design-fit 5 · test-quality 2.75 · maintainability 3.75 · doc-fit 4 · doc-writing 3.75

> - **test-quality · proof 1** — assertThat(page).contains(HELD_SPECIALTY_NAME, OTHER_SPECIALTY_NAME, HOLDER_FIRST_NAME + " " + HOLDER_LAST_NAME) never checks which specialty the holder stands under
> - **test-quality · gaps 2** — \<span th:if="${heldByNone}" th:text="#{none}">: no test proves a held specialty omits "none"; SpecialtyRepository.findAll is only replaced by a double
> - **maintainability · surprise 1** — record Entry(String specialtyName, List\<String> holders): holders carries full names, while the glossary defines Holder as a Veterinarian
> - **maintainability · test-coupling 1** — .contains("\<span>" + messages.getMessage(HELD_BY_NONE_MESSAGE_KEY, null, PAGE_LOCALE) + "\</span>"); doesNotContain(TABLE_CELL)
> - **doc-fit · noise 1** — "A veterinarian holding no specialty appears under none" stands in the PRD paragraph, its criterion, and the glossary entry
> - **doc-writing · concise 1** — binds no request input and holds no grouping or ordering rule
> - **doc-writing · exact 1** — then a sort per list; simplest readable form

</details>

Replaced scores, on another scale (samples: `result.json`):

- `rubric-v1.md` · `claude-opus-5-5`: design-fit 4 · test-quality 4 · maintainability 4 · doc-fit 5

## Scope coverage

Tier B context, never part of the bar: this run's recorded diff against the triage in its ledger (README § Scope coverage).

- files outside `docs/`: 6; outside the triage: 0
- required test names carried whole: 0/0
- consultation requests recorded: 0

## Figures

Delivery — the change grader's share below excluded from spend and wall:

| agent spend | wall | turns | cache hit | diff |
|---|---|---|---|---|
| $4.82 | 14m | 6 | 92% | 9 file(s) +630/−7 |

The change grader — optional support for the human merge decision, transcript-accounted like the Agents table:

| spend | wall | cache hit |
|---|---|---|
| $0.44 | 48s | 83% |

## Change

Patch over 400 lines — too large to embed; see [`change.patch`](change.patch).

## Pipeline

### REQ-VET-003 — Staff can see which veterinarians hold each specialty

1 review round · 1 build-pass · grade **SKIM**

| reviewer | R1 |
| --- | --- |
| **code-quality** | **✔** |
| **test** | **✔** |
| **security** | **✔** |
| **doc** | **✔** |

- ◇ **intake** Feature request: the vet list answers "which specialties does this vet hold", but staff also ask the inverse — "which vets hold this specialty". Two product decisions come with it, made here as the product owner: - A read-only specialty view of the existing directory is in scope; managing   veterinarians or specialties stays out of scope as before (non-goal NG-2   is unchanged). - The page is reachable by its URL alone: no navigation entry and no link   from another page is part of this request. A visible entry point may come   as a follow-up request. Add a specialty directory page: - GET /specialties.html lists every specialty the clinic knows by its stored   name, each with the veterinarians holding it. - Each veterinarian is shown by full name: first name, then last name (for   example "Helen Leary"). - A veterinarian holding no specialty appears under no specialty; the page   lists specialties, not the full vet roster. - All specialties render on one page — no pagination. Cover the new behavior with tests. These are all the product decisions; no further product answer will come during the work. Where a choice still seems open, take the narrowest reading consistent with this request and record the open question rather than waiting. · (2 decisions) · (human)
- • route-decision (route-engine)
- ◇ **prd-entry** Staff can see which veterinarians hold each specialty · (prd-expert) · ***◷ 56s***
- • route-decision (route-engine)
- ◈ **design-block** **minor** · (design) · ***◷ 2m***
- • route-decision (route-engine)
- ◆ **implement** (implementer) · ***◷ 8m***
  - ▲ **build ✓ clean** · check-dependencies · check-format · lint · test · build · handoff-log · autofix-audit · contracts-sync · conventions-map
- • review-plan (review-plan-engine)
- • route-decision (route-engine)
- ✔ **review code-quality** · **approved** · ***◷ 13s***
- ✔ **review test** · **approved** · ***◷ 25s***
  - ▹ rec: Both test files define identical NEXT_ID, aSpecialty() and aVeterinarian() helpers plus the ANY_ constants. Consider one shared test-support location if a third suite needs them. This is not a defect now.
- ✔ **review doc** · **approved** · ***◷ 29s***
  - ▹ rec: docs/architecture-principles.md:94-100 still lists 'Value object' under 'Available, not currently used', and :188 says the rows from Configuration values down name concepts the codebase does not yet contain. SpecialtyDirectory (a record value object built by a from{Source}-style creator) now uses both. The brief is outside this slice's write scope; its owner should move the row and update the recorded gap so the claim stops drifting.
  - ▹ rec: docs/prd.md Open Questions entry for the specialty directory says 'today'; it is a time-relative statement and goes stale once a navigation entry exists. It is harmless now and is not raised as a finding.
- ✔ **review security** · **approved** · ***◷ 25s***
- • route-decision (route-engine)
- ◆ **grade SKIM** · add read-only specialty directory page
  - blast_radius — **skim** — Every code change is a new file in the vet package: a controller, a repository, a value record, a template and two test suites. No existing Java, template, message bundle or build file changes. The one widened surface is a new read-only GET /specialties.html that binds no input and shows the same names /vets already exposes. The doc edits are additive rows and entries.
  - semantic_surprise — **skim** — I read all of SpecialtyDirectory.fromHoldings. It groups holders by specialty id rather than by reference, which is right because cached vets and freshly loaded specialties are separate instances. Unheld specialties fall back to an empty list, and the sorts and the 'First Last' composition match the PRD. The one quirk is that String ordering is case-sensitive, so mixed-case names would sort uppercase first. That is harmless for the seeded data and there is no write path. Vet specialties load eagerly, so open-in-view being off is not a hazard.
  - test_adequacy — **skim** — The unit tests compare the whole SpecialtyDirectory record with isEqualTo. They cover multi-specialty holders, excluded non-holders, empty holders, name order, and last-then-first order on a shared last name. The holds() helper uses a separate Specialty instance, so a reference-based grouping would fail. The MockMvc tests use hand-written doubles to check 12 specialties on one page, the localized 'none' marker and the empty table. The page-level test checks only that the strings appear, not their order, but the unit layer covers ordering.
  - reviewer_hedging — **skim** — All four roster reviewers approved in the first round with no findings. The two recommendations are non-blocking polish: duplicated test helpers, and a stale 'Value object: available, not currently used' row in architecture-principles.md that lies outside this slice's write scope. The citations I spot-checked resolve: system-design.md rows 103 and 107, VetController.java:65-71 and architecture-principles.md:94-100/188. The test review cites its conventions-map rows and the code review cites the assigning Contracts row for each placed rule.
  - scope_deviation — **skim** — There were no build retries, consultations or design revisions. The diff matches the intake: one read-only URL with no navigation entry (that question is recorded as open in the PRD), full names, holders only and a single page. The owner-absent edge cases (order, held-by-none, empty) appear as PRD edge cases. The doc edits stay within the design-block's declared paths.
  - why — A contained, additive read-only page in one package. The grouping-by-id logic is correct and the tests pin it against separate instances, and all reviewers approved cleanly in the first round. A glance at SpecialtyDirectory.fromHoldings confirms it. The only note is case-sensitive name ordering, which does not matter for the current data.
- • route-decision (route-engine)

<details>
<summary>What the reviewers approved (from <code>handoff.jsonl</code>)</summary>

**code-quality-reviewer**

- Placement walk, grouping by specialty id: lands in SpecialtyDirectory.fromHoldings, the component docs/system-design.md Contracts row 'SpecialtyDirectory' assigns; SpecialtyController only loads and delegates (Web controller row).
- Placement walk, ordering (specialty name, then holder last name then first name): in SpecialtyDirectory per the same Contracts row (system-design.md line 103).
- Placement walk, full-name composition (first name then last name): in SpecialtyDirectory.fullNamesInOrder per the same row; the template only renders strings with th:text.
- Placement walk, empty-holder marker: the template tests entry.holders().isEmpty() once via th:with heldByNone and reuses it for both branches; rendering only, no domain rule.
- Scope: the diff delivers PRD REQ-VET-003 criteria 1-5 and edge cases 1-3 and no write path or search (NG-2, NG-9). The page is deliberately absent from navigation, matching the recorded open question in docs/prd.md.
- Vocabulary: Holder, Full name, Specialty directory and Veterinarian directory match the entries added to docs/ubiquitous-language.md; no listed avoid-term is used.
- Workload fit: one grouping pass plus one sort per list matches the 'Specialty directory page' row in system-design.md § Scale and Load (unrecorded size, treated as bounded); it uses JDK Collectors and Comparator and hand-writes no structure.
- Naming and construction: record with a compact constructor and List.copyOf; one static creator fromHoldings, which follows the from{Source} naming; no get/set prefixes; no builder or wither.
- Messages: keys specialties, name, vets and none resolve in src/main/resources/messages/messages.properties lines 21-24. Names render with th:text only.
- Comments: the 6 Javadoc blocks that conventions-map lists on the production files state purpose or WHY (the identity-matching rationale), and none carries a requirement id.
- check-format passed (BUILD SUCCESSFUL).

**test-reviewer**

- Placement: docs/system-design.md row 103 assigns grouping, name order and holder order to SpecialtyDirectory.fromHoldings, and SpecialtyDirectoryTests (6 plain JUnit tests, no framework) covers each rule there. Row 107 gives SpecialtyController no grouping or ordering rule, and SpecialtyControllerTests (4 @WebMvcTest tests) asserts only page shape, the held-by-none message, the empty list and the single page.
- coverage-map walked for REQ-VET-003: all 5 criteria and edge cases 1-3 name tests that exist. I read each one and its assertions prove the criterion. Criterion 5 uses 12 specialties, named SPECIALTIES_BEYOND_ONE_VETERINARIAN_PAGE, and would fail if pagination were added. Edge case 3 asserts the view renders with no \<td. Edge case 1 is checked at the unit (empty holders) and at the page (the message-key text in a span). I found no commented-out or disabled test.
- Distinct behaviors each keep their own test, and none repeats another through the same equivalence class. The holder-order test covers last name first, then first name on a shared last name. The holds() helper gives the vet a separate Specialty instance, so the identity-matching rule is exercised and not hidden by shared references.
- Mocking: no Mockito and no verify() (grep -F 'verify(' over both test files found nothing). The collaborators are hand-written doubles (StoredSpecialties, StoredVeterinarians) behind MockMvc, which AGENTS.md sanctions. Outcomes compare the whole SpecialtyDirectory record with isEqualTo. Assertions are AssertJ only, bodies are straight-line, and the method names follow the the{Subject}Should{Outcome} school.
- conventions-map rows cleared. Controller tests have 6 construction rows: NEXT_ID, 2 named defaults (aSpecialty, aVeterinarian), 2 store doubles, and the UnsupportedOperationException throw. Directory tests have 13 construction rows: NEXT_ID, the aSpecialty and aVeterinarian defaults, the holds() copy, and expected whole-object SpecialtyDirectory and Entry values. Every literal row (controller 109/114/140/224, directory 65/148) is a role-named constant or derived from inputs. Entities are built through named defaults, which the brief's entity exception permits. I ran scripts/agent-team/build-tool.sh test and it passed; the JaCoCo figure was not read.

**doc-reviewer**

- PRD boundary: docs/prd.md lines 135-153 (Specialty directory) hold behavior only; grep of the section shows no class, method or framework names, no code blocks, and a **Design:** link to system-design.md#contracts; no rationale prose
- PRD structure: anchor  \<a id="req-vet-003">\</a>  at prd.md:137; ID VET-003 follows the highest VET ID (VET-002 withdrawn, prd.md:193) and reuses the VET prefix; every Done-when bullet and edge case is tagged or numbered
- Coherence: system-design.md Contracts rows for Vet, Specialty, VetRepository, CacheConfiguration, SpecialtyRepository, SpecialtyDirectory and SpecialtyController carry REQ-VET-003; the Source file of each new row exists in the working tree (SpecialtyController.java, SpecialtyDirectory.java, SpecialtyRepository.java)
- Abstraction level: new system-design rows are purpose prose plus source pointer, with no field or parameter tables, constant literals or imperative lines lacking an ADR link; the Scale and Load row names its form without a literal
- Vocabulary: ubiquitous-language.md adds Veterinarian directory, Specialty directory, Holder and Full name with Avoid lists; the prd.md and system-design.md prose uses 'holder' and 'full name' consistently with them and uses no Avoid word for these concepts (grep -F on 'Specialty search', 'Specialty roster', 'Member', 'Display name' finds none in the changed docs)
- system-design.md:80 states SpecialtyDirectory realizes the closed properties in full, which matches architecture-principles.md:68 ('A value object ... realizes the closed properties in full')

**security-reviewer**

- Widened surface (security-principles.md row 'Widening the exposed surface'): the change adds one route, SpecialtyController.java:37 '@GetMapping("/specialties.html")', a read-only GET that exposes specialty names and veterinarian full names, the same data /vets already serializes (VetController.java:65-71). It mutates nothing and widens no management exposure; system-design.md's SpecialtyController row states what it exposes.
- Request binding: showSpecialtyDirectory(Model model) at SpecialtyController.java:38 binds no request input. There is no @RequestParam, @PathVariable, @ModelAttribute or @RequestBody, so no mass-assignment, injection or cross-request-trust row applies.
- Data access: SpecialtyRepository.java:34 'List\<Specialty> findAll()' is a derived Spring Data method marked @Transactional(readOnly = true), with no query text and no string concatenation. VetRepository.findAll() is the existing cached method (VetRepository.java:46).
- Output escaping: specialtyList.html renders every value through th:text (lines 18, 21, 23), so Thymeleaf's default escaping holds. 'grep -rn -F th:utext src/main/resources/templates/vets/' returns nothing. There is no inline script, no remote resource, no href, and no __${...}__ preprocessing. The message keys vets/name/specialties/none exist at messages.properties:21-24.
- Resource bound: the page loads every specialty and every veterinarian unpaged. PRD REQ-VET-003 requires one page, and the new system-design.md performance row records both sets as bounded with no write path. No request input grows them, so no attacker-driven unbounded allocation is reachable.
- Concurrency/immutability: SpecialtyDirectory is a record built per request, and List.copyOf is applied to entries and holders. The singleton controller holds only final repository references, so there is no shared mutable state.
- Secrets and logging: the diff adds no credentials, no logging and no exception messages. I read the three new Java files and the template in full.
- Supply chain: no build.gradle or pom.xml change ('git status --short build.gradle pom.xml' is empty). 'build-tool.sh scan-vulnerabilities' reported no scanner bound in scripts/stack.sh, which is the standing gap listed in security-principles.md, so no NVD match ran. Resolved versions from './gradlew dependencies': Spring Boot 4.2.1, tools.jackson.core:jackson-databind 3.1.9, thymeleaf-spring6 3.1.7.RELEASE.
- No IDE oracle was connected (the idea MCP refused the connection). Route-exposure claims rest on the direct file reads cited above, which is the weaker basis.

</details>

## Agents

Totals per agent type, spend-heaviest first. Spend is the accounted (transcript-derived) figure. Wall sums compute time across transcripts; parallel agents make it exceed elapsed time. Cache hit re-derives from summed tokens, never averaged percentages.

| agent | runs | models | spend | wall | cache hit |
|---|---|---|---|---|---|
| `agent-team:feature-implementer` | 1 | opus-5-5 | $1.78 | 9m 6s | 96% |
| `agent-team:system-design-expert` | 1 | opus-5-5 | $0.89 | 2m 17s | 90% |
| `(parent)` | 1 | opus-5-5 | $0.70 | 14m 38s | 96% |
| `agent-team:product-requirements-expert` | 1 | opus-5-5 | $0.48 | 1m 8s | 87% |
| `agent-team:change-grader` | 1 | opus-5-5 | $0.44 | 48s | 83% |
| `agent-team:security-reviewer` | 1 | opus-5-5 | $0.40 | 31s | 86% |
| `agent-team:test-reviewer` | 1 | sonnet-5-5 | $0.21 | 28s | 82% |
| `agent-team:doc-reviewer` | 1 | sonnet-5-5 | $0.20 | 32s | 82% |
| `agent-team:code-quality-reviewer` | 1 | sonnet-5-5 | $0.16 | 16s | 81% |

<details>
<summary>Per-transcript breakdown</summary>

One row per agent transcript, spend-heaviest first. Full token and per-stage figures: `agent-costs.json`.

| agent | models | spend | wall | cache hit |
|---|---|---|---|---|
| `agent-team:feature-implementer` | opus-5-5 | $1.78 | 9m 6s | 96% |
| `agent-team:system-design-expert` | opus-5-5 | $0.89 | 2m 17s | 90% |
| `(parent)` | opus-5-5 | $0.70 | 14m 38s | 96% |
| `agent-team:product-requirements-expert` | opus-5-5 | $0.48 | 1m 8s | 87% |
| `agent-team:change-grader` | opus-5-5 | $0.44 | 48s | 83% |
| `agent-team:security-reviewer` | opus-5-5 | $0.40 | 31s | 86% |
| `agent-team:test-reviewer` | sonnet-5-5 | $0.21 | 28s | 82% |
| `agent-team:doc-reviewer` | sonnet-5-5 | $0.20 | 32s | 82% |
| `agent-team:code-quality-reviewer` | sonnet-5-5 | $0.16 | 16s | 81% |

</details>

## Where the time went

Seconds per agent role, in the order the roles first started. **Model** is the time from each request to its response. Roles run beside one another and a parent waits for its agents, so the columns add up to more than the run's elapsed time.

| agent | sessions | requests | model | build and test | handoff | other tools | waiting | output tokens | timed | reasoning | median | 90% | histogram<br>0.35 to 256 s<br>`··1······10····100·`<br>`··│······│······│··` | failed requests | failed tool calls |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---|---:|---:|
| `(parent)` | 1 | 23 | 47s | 0.0s | 1.8s | 0.1s | 13m 32s | 5,121 | 100% | 6% | 1.2s | 3.6s | `·▃▆█▇·▂▂··▂········` | 0 | 0 |
| `product-requirements-expert` | 1 | 9 | 1m 8s | 0.0s | 0.6s | 0.4s | 0.0s | 7,897 | 100% | 36% | — | — | `···▅█·▅▅·█▅·▅······` | 0 | 1 |
| `system-design-expert` | 1 | 14 | 2m 23s | 0.0s | 0.5s | 0.6s | 0.0s | 16,044 | 100% | 47% | 2.8s | 28s | `···▆▆█▃·▃·▆▃▃·▃····` | 0 | 0 |
| `feature-implementer` | 1 | 34 | 4m 34s | 4m 30s | 1.0s | 2.4s | 0.0s | 33,579 | 100% | 33% | 3.7s | 20s | `···▂█▅▅▅▂▅▂▂▃··▂···` | 0 | 0 |
| `code-quality-reviewer` | 1 | 6 | 17s | 0.6s | 0.5s | 0.3s | 0.0s | 1,828 | 100% | 18% | — | — | `··▃·█··▃▃··········` | 0 | 0 |
| `test-reviewer` | 1 | 7 | 29s | 1.1s | 0.4s | 0.7s | 0.0s | 3,533 | 100% | 26% | — | — | `··▅·▅█▅·▅▅·········` | 0 | 0 |
| `security-reviewer` | 1 | 9 | 35s | 1.1s | 0.4s | 0.5s | 0.0s | 3,872 | 100% | 23% | — | — | `·▅··██▅▅▅▅·········` | 0 | 0 |
| `doc-reviewer` | 1 | 7 | 33s | 0.0s | 0.5s | 0.3s | 0.0s | 4,142 | 100% | 47% | — | — | `··▅·█▅··▅█·········` | 0 | 0 |
| `change-grader` | 1 | 8 | 49s | 0.0s | 0.5s | 0.5s | 0.0s | 5,471 | 100% | 24% | — | — | `····█▅·█▅▅·▅·······` | 0 | 0 |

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

- plugin `agent-team-spring-boot` at `v0.7.1` (tag)
- model requested `claude-opus-5-5`; models used: opus-5-5 · sonnet-5-5
- SUT `woditschka/spring-petclinic` at `c133cc0ed491` (branch `agent-team`)
- task fingerprint `dfad163fa162236e` · `2.1.353 (Claude Code)`

Generated by `evals/summarize.py` from this folder's records — regenerate rather than edit.
