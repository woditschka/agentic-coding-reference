# specialty-directory r3 — v0.6.0

Specialty directory page (feature) · started 2026-12-01T02:01:50+00:00 · exec `claude-dev` · status **complete**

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
| 5 (±0) | 2.75 (±1.25) | 3.5 (±0) | 4 (±0.25) | 3.5 (±0.25) |

Median (spread) over 3 sample(s) · rubric `rubric-v2.md` · `claude-opus-5-6` · $0.60. Advisory context, never part of the quality bar; findings below.

<details>
<summary>Per-sample findings, 1 small to 3 severe (judge-authored, untrusted text)</summary>

**Sample 1** — design-fit 5 · test-quality 3.75 · maintainability 3.5 · doc-fit 4 · doc-writing 3.75

> - **test-quality · gaps 1** — th:if="${entry.veterinarians.isEmpty()}" — no test asserts that a held specialty does not show the none label
> - **test-quality · independent 1** — private InMemorySpecialtyRepository specialties; — mutable context-shared bean, filled by store(...) and never reset between tests
> - **maintainability · one-place 1** — ORDER BY specialty.name in SpecialtyRepository, and again BY_NAME_THEN_ID in SpecialtyDirectory
> - **maintainability · test-coupling 1** — content().string(containsString(">" + none + "\<"))
> - **maintainability · test-weight 1** — theSpecialtyDirectoryShouldShowEachHolderByFirstNameThenLastName: same expected directory as the LeaveOut and DistinctInstance tests, which catch the same defect
> - **doc-fit · noise 1** — "reached by its address alone" stands in the PRD prose, the PRD open question and the VetController contract row
> - **doc-writing · clear 1** — A size nobody has recorded is treated as bounded, and its form is the simplest correct one.
> - **doc-writing · right-level 1** — one pass over veterinarian–specialty pairs keyed by specialty identity, then a sort per level

**Sample 2** — design-fit 5 · test-quality 2.75 · maintainability 3.5 · doc-fit 4 · doc-writing 3.5

> - **test-quality · proof 1** — theSpecialtyDirectoryPageShouldShowNoEntriesForAClinicWithNoSpecialties asserts only the model attribute, never the rendered page
> - **test-quality · gaps 2** — th:if="${entry.veterinarians.isEmpty()}" - no test shows that "none" is absent for a held specialty
> - **maintainability · one-place 1** — "ORDER BY specialty.name" in SpecialtyRepository and BY_NAME_THEN_ID in SpecialtyDirectory both state the name order
> - **maintainability · test-coupling 1** — content().string(containsString(">" + none + "\<"))
> - **maintainability · test-weight 1** — theSpecialtyDirectoryShouldShowEachHolderByFirstNameThenLastName asserts the same result as theSpecialtyDirectoryShouldLeaveOutAVeterinarianHoldingNoSpecialty, which also catches its defect
> - **doc-fit · noise 1** — "a veterinarian holding no specialty appears nowhere on it" recurs in the PRD prose, PRD bullet, glossary and Javadoc
> - **doc-writing · clear 1** — A size nobody has recorded is treated as bounded, and its form is the simplest correct one.
> - **doc-writing · exact 1** — "Order is stable at both levels" never says which order applies to the veterinarians
> - **doc-writing · right-level 1** — one pass over veterinarian–specialty pairs keyed by specialty identity, then a sort per level

**Sample 3** — design-fit 5 · test-quality 2.5 · maintainability 3.5 · doc-fit 3.75 · doc-writing 3.5

> - **test-quality · proof 1** — theSpecialtyDirectoryPageShouldShowNoEntriesForAClinicWithNoSpecialties checks only model().attribute("specialtyDirectory", ...), never the rendered page
> - **test-quality · gaps 2** — th:if="${entry.veterinarians.isEmpty()}": no test proves "none" is absent for a held specialty; runtime hints and defensive copies are also unproven
> - **test-quality · independent 1** — InMemorySpecialtyRepository is a shared context bean with mutable "stored" that is never reset between tests
> - **maintainability · one-place 1** — "ORDER BY specialty.name" in SpecialtyRepository repeats the ordering rule of BY_NAME_THEN_ID in SpecialtyDirectory
> - **maintainability · test-coupling 1** — content().string(containsString(">" + none + "\<")) matches markup as text
> - **maintainability · test-weight 1** — theSpecialtyDirectoryShouldShowEachHolderByFirstNameThenLastName: the leave-out and distinct-instance tests assert the same expected directory
> - **doc-fit · missing 1** — "in a stable order rather than an arbitrary one": no document states that holders sort by last name, then first name
> - **doc-fit · noise 1** — "a veterinarian holding no specialty appears nowhere on it" stands in PRD prose, a PRD bullet, the glossary and the Javadoc
> - **doc-writing · clear 1** — "A size nobody has recorded is treated as bounded, and its form is the simplest correct one."
> - **doc-writing · exact 1** — "Simplest readable form: one pass over veterinarian–specialty pairs"
> - **doc-writing · right-level 1** — "one pass over veterinarian–specialty pairs keyed by specialty identity, then a sort per level" puts algorithm detail in the design overview

</details>

Replaced scores, on another scale (samples: `result.json`):

- `rubric-v1.md` · `claude-opus-5`: design-fit 4 · test-quality 4 · maintainability 4 · doc-fit 5

## Scope coverage

Tier B context, never part of the bar: this run's recorded diff against the triage in its ledger (README § Scope coverage).

- files outside `docs/`: 18; outside the triage: 0
- required test names carried whole: 0/0
- consultation requests recorded: 0

## Figures

Delivery — the change grader's share below excluded from spend and wall:

| agent spend | wall | turns | cache hit | diff |
|---|---|---|---|---|
| $5.44 | 18m | 4 | 93% | 21 file(s) +524/−17 |

The change grader — optional support for the human merge decision, transcript-accounted like the Agents table:

| spend | wall | cache hit |
|---|---|---|
| $0.45 | 51s | 83% |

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
- ◇ **prd-entry** Staff can see which veterinarians hold each specialty · (prd-expert) · ***◷ 41s***
- • route-decision (route-engine)
- ◈ **design-block** **minor** · (design) · ***◷ 2m***
- • route-decision (route-engine)
- ◆ **implement** (implementer) · ***◷ 11m***
  - ▲ **build ✓ clean** · build · test · format · handoff-log · autofix-audit · contracts-sync · conventions-map
- • review-plan (review-plan-engine)
- • route-decision (route-engine)
- ✔ **review code-quality** · **approved** · ***◷ 17s***
  - ▹ rec: SpecialtyDirectory.of re-sorts specialties by name then id after SpecialtyRepository.findSpecialties already orders by name. The re-sort is needed for the id tie-break, so it can stay as is; if the repository ordered by name then id, the stream sort could go.
- ✔ **review doc** · **approved** · ***◷ 21s***
- ✔ **review security** · **approved** · ***◷ 29s***
- ✔ **review test** · **approved** · ***◷ 56s***
  - ▹ rec: VetControllerTests.java:148 `Specialty unheldSpecialty = new Specialty();` followed by setters is a raw entity construction, written beside the existing radiology() helper. A small named default, such as SpecialtyDirectoryTests' aSpecialty(), would keep construction in one place. Only the entity sequence is inline, so this does not block.
  - ▹ rec: ClinicServiceTests.java:225-230 declares a local `specialties` that shadows the new `specialties` field, so `List<Specialty> specialties = this.specialties.findSpecialties()` reads awkwardly. Renaming the local, for example `found`, would remove the shadow.
  - ▹ rec: SpecialtyDirectoryTests: theSpecialtyDirectoryShouldShowEachHolderByFirstNameThenLastName is the baseline case, and the LeaveOut and ListUnderEach tests repeat its holder assertion through the same equivalence class. Criterion 2 needs a named test, so it stays. Do not add further single-holder variants.
- • route-decision (route-engine)
- ◆ **grade SKIM** · add read-only specialty directory page
  - blast_radius — **skim** — 21 files but one module and purely additive: a new GET /specialties.html handler, a read-only SpecialtyRepository with a static JPQL query, a value record, one template, one message key per locale, and docs rows; the only edit to existing code is VetController gaining a second constructor dependency, and no sensitive path is touched.
  - semantic_surprise — **skim** — Reading the hunks shows no altered guard or flipped condition: grouping is keyed by specialty id (correct, since entities define no equality and the vets come from the cache), unheld specialties are kept via getOrDefault, and th:text escapes every value; the one drift is that holders sort by last then first name without the id tie-break the design-block named, which only affects vets with identical full names that render as identical strings.
  - test_adequacy — **skim** — build_passed is true and the tests assert real outcomes by whole-record equality at a plain unit seam, covering multi-specialty holders, unheld specialties, id-keyed matching across distinct instances, and both ordering levels, plus a real-database repository order test and MockMvc page tests using a hand-written repository double; they would fail against a broken grouping or ordering.
  - reviewer_hedging — **skim** — All four dispatched reviewers approved in the first round with no findings; the recommendations are test-construction and naming polish, the unverified items are the unavailable IDE oracle, the jacoco figure, and the standing dependency-scan gap, and the spot-checked citations (VetControllerTests.java:148, ClinicServiceTests.java:225-230, system-design.md:128) resolve.
  - scope_deviation — **skim** — No build retries, consultations, or design revisions; the diff stays within the intake's read-only, URL-only page (layout.html gains no menu entry), and the template rename from specialtyList.html to specialtyDirectory.html plus the runtime-hints and ClinicServiceTests edits are named in the design-block.
  - why — An additive, read-only page confined to the vet package with escaped output, a static query, and meaningful tests; four clean first-round approvals. A glance suffices. With the owner absent, the product expert decided that unheld specialties are listed as held by none and that ordering is stable; confirm those product choices.
- • route-decision (route-engine)

<details>
<summary>What the reviewers approved (from <code>handoff.jsonl</code>)</summary>

**code-quality-reviewer**

- Placement walk, rule 1 (grouping holders under a specialty, name-then-id and last-then-first-name ordering, full-name formatting): lands in the SpecialtyDirectory value object (SpecialtyDirectory.java), the component the docs/system-design.md Contracts row 'SpecialtyDirectory' assigns it; VetController only composes repository results and returns the view.
- Placement walk, rule 2 (read every specialty in name order): SpecialtyRepository.findSpecialties, the Contracts row 'SpecialtyRepository' assigns it; the controller holds no rule.
- Scale and Load: the new 'Specialty directory' row in docs/system-design.md names one pass over vet-specialty pairs keyed by specialty id plus a sort per level; SpecialtyDirectory.holdersBySpecialtyId (groupingBy) and sorted(...) match it, with no nested scan or per-row repository call.
- Scope: the diff delivers the five REQ-VET-003 acceptance bullets; /specialties.html is reached by address only, and the diff adds no navigation entry or link (the PRD records this). Vocabulary follows docs/ubiquitous-language.md 'Specialty directory' (type SpecialtyDirectory, bean attribute specialtyDirectory, message key specialtyDirectory).
- Comments: the conventions-map lists 4 comment blocks in SpecialtyDirectory.java and 2 in SpecialtyRepository.java; all are one-sentence Javadoc, and the id-keying line comment states a WHY (entities define no equality), so none is an autofix.
- Format: ./gradlew checkFormat passed. The checkJavaFormat task named in the contract does not exist in this build (gradle reports it as unknown), so checkFormat stands in for it.
- Records: SpecialtyDirectory and Entry are immutable records with defensive List.copyOf; the controller uses constructor injection.
- Not verified in this review: the IDE oracle was unavailable (connection refused), so no inspection pre-filter ran and consistent-with-codebase checks rest on reading the files.

**doc-reviewer**

- docs/prd.md:125 specialty directory paragraph states behavior only (no type, route, or framework names); the design link at the group's Design line resolves to system-design.md#contracts
- docs/prd.md:121 carries the req-vet-003 anchor beside req-vet-001, and all four REQ-VET-003 Done-when bullets plus edge cases 3-5 match the build-pass coverage trace
- docs/system-design.md Contracts rows for SpecialtyRepository, SpecialtyDirectory, VetController (lines 102, 103, 106) carry REQ-VET-003 and name the source file without field tables or constants; PetClinicRuntimeHints row (line 85) keeps '—' as it serves no single requirement
- docs/system-design.md Scale and Load row for the specialty directory states the invariant and complexity without constant literals
- docs/ubiquitous-language.md:55 defines Specialty directory with an Avoid list (Specialty search, Specialty list) that collides with no other entry's concept; grep -F for 'directory' in that file shows no other entry using it as an Avoid word
- Provenance notes in prd.md:8 and system-design.md:8 mark REQ-VET-003 as owner-stated, keeping the derived-versus-stated boundary honest
- No relative references, version numbers, or code blocks were added to the three changed docs

**security-reviewer**

- New route GET /specialties.html (VetController.showSpecialtyDirectory) binds no request input: its only parameter is Model, so no request-derived value reaches a query, path, template expression, or log; the widened surface is a read-only listing of specialty names and vet full names already exposed by /vets.html and /vets, consistent with the demonstration baseline in docs/security-principles.md § Language Realization
- Injection into data access: SpecialtyRepository.findSpecialties uses a static JPQL literal ("SELECT specialty FROM Specialty specialty ORDER BY specialty.name") with no concatenation and no parameters, and is @Transactional(readOnly = true)
- Cross-site scripting: specialtyDirectory.html renders every data value through escaping th:text (${entry.specialty}, ${veterinarian}); grep -rn -F 'th:utext' src/main/resources/templates returned no match, and the template uses no __${...}__ preprocessing; the layout menu argument is the fixed literal 'specialtyDirectory'
- Mass assignment: the change adds no @ModelAttribute or @RequestBody target and no binder; grep -rn -F -e '@PostMapping' src/main/java/org/springframework/samples/petclinic/vet/ returned no match, so no route writes vets or specialties
- Unbounded read: the directory loads every specialty and every vet unpaged, but both sets are seed-only (no write route, per the grep above), the vet collection comes from the existing @Cacheable("vets") findAll(), and the existing /vets route already returns the full vet set; docs/system-design.md line 128 records the unpaged read as treated-as-bounded, so this extends no new reach
- Runtime hints: PetClinicRuntimeHints registers SpecialtyDirectory and SpecialtyDirectory.Entry with MemberCategory.INVOKE_PUBLIC_METHODS only, not withJavaSerialization, so the Java-serialization surface (three types per the security brief) is unchanged
- Immutable value object: SpecialtyDirectory and Entry defensively copy their lists (List.copyOf) and hold names only, no entity, so no lazy-loading or entity leakage reaches the view; static Comparator fields hold no mutable shared state
- No secrets: grep -n -i -E 'password secret token apikey api_key' over the change set diff returned no match; message-property additions are UI labels only
- Supply chain: no build.gradle or pom.xml change (git diff --stat returned empty); no NVD match ran - dependencyCheckAnalyze is not configured, a standing gap listed in docs/security-principles.md § Standing Gaps; resolved versions from ./gradlew dependencies: Spring Boot 4.1.2, Thymeleaf 3.1.5.RELEASE, Jackson databind (tools.jackson.core) 3.1.7

**test-reviewer**

- ./gradlew test  run in this review: BUILD SUCCESSFUL. Not verified: the jacocoTestReport figure against the 80% tripwire.
- Coverage trace read against  coverage-map --feature REQ-VET-003 . Each named test exists, is enabled, and asserts its criterion or edge case. Criteria 1-4 and edge cases 3-5 are proven at SpecialtyDirectoryTests.java, VetControllerTests.java and ClinicServiceTests.java. Criterion 5 rides I18nPropertiesSyncTest, which scans src/main .html files and checks that the message files are in sync. The template's new text is all  th:text="#{...}" .
- The edge-case reasons for 1 and 2 hold. Edge case 4, the ordering this slice owns, has three distinct tests: by name, by id on a name tie, and holders by last then first name. Each differs in setup and branch.
- Placement follows the design assignment. The grouping and ordering rule lives in SpecialtyDirectory.of and is tested at a plain unit seam in SpecialtyDirectoryTests, with no framework or I/O. VetControllerTests keeps one representative path per controller decision: the page listing, the held-by-none row and the empty clinic. It does not repeat the ordering table. The repository's name-order query is covered once through the real database in ClinicServiceTests.
- Mocking: SpecialtyRepository is replaced by a hand-written InMemorySpecialtyRepository, and the existing MockitoBean for VetRepository is unchanged. MockMvc is the only mock added. The new tests contain no  verify( ; grep -F -e 'verify(' on the three changed test files finds no new hit.
- Outcomes use whole-object comparison:  isEqualTo(new SpecialtyDirectory(List.of(new Entry(...)))) . Names follow  the{Subject}Should{Outcome} . Test bodies have no branches or loops and no phase comments. Test data is named (RADIOLOGY, HELEN_LEARY, SOME_SPECIALTY_NAME, SOME_FIRST_NAME).
- Conventions-map rows walked. SpecialtyDirectoryTests: 12 construction rows, of which the  new SpecialtyDirectory / new Entry  rows are record entry points with named arguments, and the  new Specialty()  (175) and  new Vet()  (182) rows sit inside the named defaults aSpecialty()/aVet(), the persistence-entity exception. VetControllerTests: 4 construction rows (103, 148, 167, 190) and 4 literal rows (143, 152, 157, 167). ClinicServiceTests: 3 literal rows (225-227), each a role-named local. The remaining literal rows are role-named or derived (the  " "  separator, the "none" message key).

</details>

## Agents

Totals per agent type, spend-heaviest first. Spend is the accounted (transcript-derived) figure. Wall sums compute time across transcripts; parallel agents make it exceed elapsed time. Cache hit re-derives from summed tokens, never averaged percentages.

| agent | runs | models | spend | wall | cache hit |
|---|---|---|---|---|---|
| `agent-team:feature-implementer` | 1 | opus-5-5 | $2.33 | 11m 59s | 97% |
| `agent-team:system-design-expert` | 1 | opus-5-5 | $0.94 | 2m 28s | 92% |
| `(parent)` | 1 | opus-5-5 | $0.66 | 18m 47s | 96% |
| `agent-team:product-requirements-expert` | 1 | opus-5-5 | $0.56 | 1m 24s | 89% |
| `agent-team:change-grader` | 1 | opus-5-5 | $0.45 | 51s | 83% |
| `agent-team:security-reviewer` | 1 | opus-5-5 | $0.37 | 33s | 83% |
| `agent-team:test-reviewer` | 1 | sonnet-5-5 | $0.22 | 59s | 79% |
| `agent-team:doc-reviewer` | 1 | sonnet-5-5 | $0.18 | 25s | 83% |
| `agent-team:code-quality-reviewer` | 1 | sonnet-5-5 | $0.18 | 19s | 80% |

<details>
<summary>Per-transcript breakdown</summary>

One row per agent transcript, spend-heaviest first. Full token and per-stage figures: `agent-costs.json`.

| agent | models | spend | wall | cache hit |
|---|---|---|---|---|
| `agent-team:feature-implementer` | opus-5-5 | $2.33 | 11m 59s | 97% |
| `agent-team:system-design-expert` | opus-5-5 | $0.94 | 2m 28s | 92% |
| `(parent)` | opus-5-5 | $0.66 | 18m 47s | 96% |
| `agent-team:product-requirements-expert` | opus-5-5 | $0.56 | 1m 24s | 89% |
| `agent-team:change-grader` | opus-5-5 | $0.45 | 51s | 83% |
| `agent-team:security-reviewer` | opus-5-5 | $0.37 | 33s | 83% |
| `agent-team:test-reviewer` | sonnet-5-5 | $0.22 | 59s | 79% |
| `agent-team:doc-reviewer` | sonnet-5-5 | $0.18 | 25s | 83% |
| `agent-team:code-quality-reviewer` | sonnet-5-5 | $0.18 | 19s | 80% |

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
