# specialty-directory r1 of the trial agent-generalist — v0.8.2

Specialty directory page (feature) · started 2026-12-31T15:44:35+00:00 · exec `claude-dev` · status **complete** · router `feature-complete`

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
| reading depth (pipeline grade) | — |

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
| 5 (±0) | 3.75 (±0) | 4 (±1) | 4 (±0) | 3.5 (±0) |

Median (spread) over 3 sample(s) · rubric `rubric-v2.md` · `claude-opus-5-6` · $0.59. Advisory context, never part of the quality bar; findings below.

<details>
<summary>Per-sample findings, 1 small to 3 severe (judge-authored, untrusted text)</summary>

**Sample 1** — design-fit 5 · test-quality 3.75 · maintainability 5 · doc-fit 4 · doc-writing 3.5

> - **test-quality · gaps 1** — @RegisterReflectionForBinding(SpecialtyDirectory.class) has no test; the heading and column labels are also unasserted
> - **test-quality · independent 1** — "/owners/1/edit", "/owners/1/pets/1/edit" rely on seeded owner 1 and pet 1, which the test neither creates nor names
> - **doc-fit · noise 1** — "reached by its address alone" is repeated in the PRD prose, a Done-when bullet and an open question
> - **doc-writing · clear 1** — server-rendered HTML pages via Thymeleaf, the read-only specialty directory among them, which shows any caller the specialty and veterinarian names
> - **doc-writing · concise 1** — The specialty directory is unpaged and has no page size.
> - **doc-writing · right-level 1** — never by object identity or name: the veterinarians come from the cache and the specialties from the database

**Sample 2** — design-fit 5 · test-quality 3.75 · maintainability 4 · doc-fit 4 · doc-writing 3.5

> - **test-quality · gaps 1** — @RegisterReflectionForBinding(SpecialtyDirectory.class) and the heading bindings th:text="#{specialties}", "#{vets}" have no test
> - **test-quality · independent 1** — "/owners/1/pets/1/edit", "/owners/1/pets/1/visits/new" rely on seeded owner 1 and pet 1, which the test neither creates nor names
> - **maintainability · surprise 1** — @RegisterReflectionForBinding(SpecialtyDirectory.class) on SpecialtyController, understood only through its comment, while PetClinicRuntimeHints is the home of reflection hints
> - **doc-fit · noise 1** — prd.md: "reached by its address alone", "no navigation entry for, and no link to", "leaves it reachable by its address alone"
> - **doc-writing · clear 1** — "server-rendered HTML pages via Thymeleaf, the read-only specialty directory among them, which shows any caller the specialty and veterinarian names; a serialized"
> - **doc-writing · concise 1** — "The specialty directory is unpaged and has no page size."
> - **doc-writing · right-level 1** — "Registers the native-image reflection hint for the package-private directory types"

**Sample 3** — design-fit 5 · test-quality 3.75 · maintainability 4 · doc-fit 4 · doc-writing 3.5

> - **test-quality · gaps 1** — \<h2 th:text="#{specialties}">Specialties\</h2> and the column labels are asserted by no test
> - **test-quality · independent 1** — "/owners/1/pets/1/edit", "/owners/1/pets/1/visits/new" rely on seeded owner 1 and pet 1, neither created nor named by the test
> - **maintainability · test-coupling 1** — return htmlOf(page).replaceAll("\<\[^>\]*>", " ").replaceAll("\\s+", " ");
> - **doc-fit · noise 1** — "reached by its address alone" stands in the PRD prose, again as a Done-when bullet, and again under Open Questions
> - **doc-writing · clear 1** — server-rendered HTML pages via Thymeleaf, the read-only specialty directory among them, which shows any caller the specialty and veterinarian names
> - **doc-writing · concise 1** — The specialty directory is unpaged and has no page size.
> - **doc-writing · right-level 1** — Registers the native-image reflection hint for the package-private directory types

</details>

## Figures

| agent spend | wall | turns | cache hit | diff |
|---|---|---|---|---|
| $5.90 | 17m | 53 | 91% | 11 file(s) +527/−19 |

## Change

Patch over 400 lines — too large to embed; see [`change.patch`](change.patch).

## Pipeline

### REQ-VET-003 — Specialty directory

3 review rounds · 3 build-passes · no grade yet

| reviewer | R1 | R2 | R3 |
| --- | --- | --- | --- |
| **code-quality** | · | · | · |
| **test** | · | · | · |
| **security** | · | · | · |
| **doc** | · | · | · |
| **generalist** | ✎ (4) | ✎ (1) | **✔** |

- ◇ **intake** Feature request: the vet list answers "which specialties does this vet hold", but staff also ask the inverse — "which vets hold this specialty". Two product decisions come with it, made here as the product owner: - A read-only specialty view of the existing directory is in scope; managing   veterinarians or specialties stays out of scope as before (non-goal NG-2   is unchanged). - The page is reachable by its URL alone: no navigation entry and no link   from another page is part of this request. A visible entry point may come   as a follow-up request. Add a specialty directory page: - GET /specialties.html lists every specialty the clinic knows by its stored   name, each with the veterinarians holding it. - Each veterinarian is shown by full name: first name, then last name (for   example "Helen Leary"). - A veterinarian holding no specialty appears under no specialty; the page   lists specialties, not the full vet roster. - All specialties render on one page — no pagination. Cover the new behavior with tests. These are all the product decisions; no further product answer will come during the work. Where a choice still seems open, take the narrowest reading consistent with this request and record the open question rather than waiting. · (2 decisions) · (human)
- ◇ **prd-entry** Specialty directory · (generalist)
- ◈ **design-block** **minor** · (generalist)
- ◈ **design-block** **minor** · (generalist) · supersedes L3
- ▲ **build-pass** 15:52 · check-dependencies, check-format, lint, test, build, handoff-log, autofix-audit, contracts-sync, conventions-map
- ✎ **review generalist** · **changes_requested** · (4 findings) · ***◷ 2m***
  - [autofix] `prd.md:8` The provenance note is false for the requirement this change adds. Line 8 says "Every requirement in this document was reconstructed from the running system's boundary surface during a bootstrap survey — not from any statement of intent", and line 10 says "Every individual requirement remains provisional". REQ-VET-003 comes from the owner's request and two recorded decisions of 2026-12-31. A cold reader is told to treat an owner-decided page as a possible accident. Same class in docs/system-design.md: line 8 ("Those requirements are themselves derived and provisional", "Every statement in this document was read off the working tree at the bootstrap survey") and line 229 ("Gaps found during the bootstrap survey"), under which the change adds item 7, a gap this feature created and the survey did not find.
    - fix: In docs/prd.md lines 8 and 10, scope the statements to the surveyed requirements and state that REQ-VET-003 was requested by the owner on 2026-12-31. Name its owner-undecided parts as the ones under Open Questions. In docs/system-design.md line 8, exempt REQ-VET-003 and its contracts in the same way. At line 229, let the intro cover gaps found since the survey, or date item 7.
  - [autofix] `system-design.md:196` The SQL injection row of the Threat Model reads "Data access is exclusively through Spring Data JPA derived queries and one static JPQL query". The change adds a second one. `grep -rn -F '@Query' src/main/java` returns PetTypeRepository.java:36 and SpecialtyRepository.java:30. The mitigation a security reader relies on no longer describes the code.
    - fix: Drop the count: "derived queries and static JPQL queries that take no request value".
  - **[blocked]** `SpecialtyDirectoryPageTest.java:96` Criterion 4 says no page of the system links to the specialty directory. The rows are "/", "/owners/find", "/owners?lastName=", "/vets.html" and the directory itself. The templates owners/ownerDetails.html, owners/createOrUpdateOwnerForm.html, pets/createOrUpdatePetForm.html, pets/createOrUpdateVisitForm.html and error.html are never checked, and they have bodies of their own beyond the shared layout. A link added to an owner's record, for example, would break the owner's decision and pass the suite. The templates are clean today: `grep -rn 'specialties.html' src/main` returns only SpecialtyController.java:40. The criterion is true but not proven as the trace claims.
  - **[blocked]** `WhenYouLookUpWhoHoldsASpecialtyTest.ja` theDirectoryShouldNameTheHoldersOfEachSpecialty is a repeat under docs/testing-principles.md § The Cost of a Test. By reading, each defect it could catch already fails a staying test in the same class. A dropped holder filter or a wrong name format fails theSpecialtiesSharingANameShouldKeepTheirOwnHolders. A wrong specialty name on an entry fails theVeterinarianHoldingSeveralSpecialtiesShouldAppearUnderEach. Those two stay and this one goes. Criterion 1 stays proven by them and by thePageShouldShowEachSpecialtyWithItsHolders, so its trace item needs updating. No defect was planted in this review, which changes no file.
  - ▹ rec: SpecialtyController registers its reflection hint by annotation, while system-design.md names PetClinicRuntimeHints as the place that registers hints. The annotation is reasonable, since the record is package-private to vet. One clause in the SpecialtyController contract row would let a native-image reader find it.
  - ▹ rec: SpecialtyRepository orders by name alone, so two specialties stored under the same name (edge case 4) have no defined order between them. No requirement asks for one.
- ◈ **design-block** **minor** · (generalist) · supersedes L4
- ▲ **build-pass** 15:58 · check-dependencies, check-format, lint, test, build, handoff-log, autofix-audit, contracts-sync, conventions-map
- ✎ **review generalist** · **changes_requested** · (1 finding) · ***◷ 1m***
  - [autofix] `ubiquitous-language.md:37` The provenance note is false for the entry this change adds. Line 37 says "Every term here was extracted from persisted types, table names, seed data, message-bundle keys, and page text during the bootstrap survey. A human has confirmed it as canonical", dated 2026-07-31. "Specialty directory" was added on 2026-12-31. The owner's request names "a specialty directory page", but the definition and the rejected synonym "Specialty list" are the author's words, which no human confirmed. A cold reader takes them as owner-confirmed. This is the class of the round-1 finding on docs/prd.md:8. The round-1 sweep covered docs/prd.md and docs/system-design.md and missed this third note; the entry is unchanged since then. Re-swept with grep for 'provisional', 'every requirement' and 'bootstrap survey' over docs/*.md: the notes in the other two documents now hold.
    - fix: Scope line 37 to the surveyed terms, for example "Every term without a later date was extracted ...". Mark the Specialty directory entry as added 2026-12-31, its name from the owner's request, its definition and Avoid word not yet confirmed.
  - ▹ rec: docs/architecture-principles.md lists Value object and Construction and update under "Available, not currently used". SpecialtyDirectory now uses both, a record with the creator `of`. The brief is the owner's and the change rightly left it alone. The move to "In force" could be proposed to the owner as an open point; docs/system-design.md does not mention it.
  - ▹ rec: SpecialtyRepository orders by name alone, so two specialties stored under the same name (edge case 4) have no defined order between them. No requirement asks for one.
- ▲ **build-pass** 16:00 · check-dependencies, check-format, lint, test, build, handoff-log, autofix-audit, contracts-sync, conventions-map
- ✔ **review generalist** · **approved** · ***◷ 1m***
  - ▹ rec: SpecialtyRepository orders by name alone, so two specialties stored under the same name (edge case 4) have no defined order between them. No requirement asks for one, and it can ship.
  - ▹ rec: docs/architecture-principles.md lists Value object and Construction and update under "Available, not currently used", and SpecialtyDirectory now uses both. The brief is the owner's and the change rightly left it alone. The move to "In force" could be put to the owner as an open point.

<details>
<summary>What the reviewers approved (from <code>handoff.jsonl</code>)</summary>

**generalist-reviewer**

- Owner's decisions: compared line 1 with the docs diff. Route, stored name, first-then-last name, no entry for a veterinarian without a specialty, one page, and no link or navigation entry are each a Done-when bullet or prose of REQ-VET-003. The NG-2 row is unchanged in the diff and no write path is added. The parts the owner left open (display for an unheld specialty, ordering, later entry point) are listed under Open Questions in docs/prd.md. No principle brief is in the changed-file list.
- Documents: REQ-VET-003 takes the next number after the withdrawn REQ-VET-002 and has its anchor. The PRD additions carry no code reference or mechanism. The Specialty directory term is defined in docs/ubiquitous-language.md and used consistently. The Contracts rows of the touched types carry REQ-VET-003, and Scale and Load has a row for the new path. The two document findings are the exceptions.
- Placement, holder match: Vet.holds decides whether one veterinarian holds a specialty, by stored id. docs/architecture-principles.md § Logic Placement assigns a decision about one object to a method on that object.
- Placement, grouping, holder order and full-name composition: these sit in SpecialtyDirectory, an immutable record with defensive copies (catalog row Value object), as pure code without I/O. SpecialtyController only reads two repositories, delegates and selects the view, as the Web controller row requires.
- Placement, specialty order: the ORDER BY sits in SpecialtyRepository, the same form as PetTypeRepository.java:36 (basis: grep, no IDE oracle used). The new types are package-private, which meets Minimal surface. Vet referencing Specialty as an object predates the change; the new repository makes the tension visible, and system-design.md states it openly as item 7.
- Workload fit: one in-memory pass over the veterinarians per specialty matches the Scale and Load row, "Unrecorded, treated as bounded". The page issues no repository call inside a loop.
- Tests: read all 8 page-test executions and 7 unit tests in the result files, none skipped or failed. Edge cases 3, 4 and 5 are each proven by the named test, and the reasons for edge cases 1 and 2 hold. conventions-map lists 2 domain constructions, both in the named defaults of VetDefaults (lines 27 and 33), and 10 rows in the unit test, all expected Entry values with role-named constants or derived names. No mock is used. The JaCoCo report shows no missed line in Vet, SpecialtyDirectory or SpecialtyController.
- Security: SpecialtyController binds no request value, the JPQL is static, and the template prints stored names through th:text;  grep -rn 'utext' src/main  finds nothing. The new exposure and its audience are stated in system-design.md § Security Context. No dependency changed. The vulnerability scan did not run: scan-vulnerabilities is not bound, a gap the security brief lists. Versions read from the dependency output: Spring Boot 4.2.1, Jackson databind 3.1.9, Thymeleaf 3.1.7.
- User-facing text: the template uses the keys specialties, name and vets, all in the default bundle messages.properties:21-23, and I18nPropertiesSyncTest passed in the result files.
- Checks: build-tool.sh test, check-format and lint each ended BUILD SUCCESSFUL. Gradle reported the test and format tasks UP-TO-DATE, so these runs confirmed the author's results for unchanged inputs and did not execute the tests again. The native image was not built in this review.

**generalist-reviewer**

- Round-1 findings, all four resolved. (1) docs/prd.md:8 and :10 now limit the survey statement to requirements without a confirmed mark, REQ-VET-003 carries "(confirmed 2026-12-31)" with its undecided parts named, and docs/system-design.md:8 and :229 are scoped the same way, with item 7 dated. (2) The SQL injection row reads "static JPQL queries that take no request value";  grep -rn '@Query'  over src/main finds SpecialtyRepository.java:30 and PetTypeRepository.java:36, neither with a parameter. (3) The no-link check now has 11 page rows plus the error page. Compared with the template list and the controllers' view names, every page template is rendered. (4) theDirectoryShouldNameTheHoldersOfEachSpecialty is gone, and the trace for criterion 1 names three existing tests.
- Owner's decisions: compared ledger line 1 with the docs diff again. Route, stored name, first-then-last name, no entry for a veterinarian without a specialty, one page, and no link or navigation entry each appear in REQ-VET-003 or its design. No NG row is in the docs/prd.md diff and no write path is added. The open choices (what stands beside an unheld specialty, the order, a later entry point) are under Open Questions. No principle brief is changed ( git diff --name-only  against the base).
- Documents: read the full diff of the three documents. REQ-VET-003 has its anchor and four Done-when bullets that match the four acceptance criteria. The Contracts rows, the Scale and Load row and the Security Context sentence match the code. The SpecialtyController row now names the native-image hint, as round 1 recommended. The vocabulary note is the one exception.
- Placement, holder match: Vet.holds decides whether one veterinarian holds a specialty. docs/architecture-principles.md § Logic Placement assigns a decision about one object to a method on that object.
- Placement, grouping, holder order and full-name composition: these sit in SpecialtyDirectory, an immutable record with List.copyOf (catalog row Value object), and the SpecialtyDirectory contract row assigns them there. SpecialtyController reads two repositories, delegates and selects the view, as the Web controller row requires.
- Placement, specialty order: the ORDER BY sits in SpecialtyRepository, as its contract row states, in the same form as PetTypeRepository.java:36 (basis: grep, no IDE oracle used). No production code outside the vet package is changed.
- Workload fit: one in-memory pass over the veterinarians per specialty matches the Scale and Load row, "Unrecorded, treated as bounded". No repository call runs inside a loop.
- Tests: read both test classes and the shared defaults. The result files show 15 page-test and 6 unit-test executions, no failure and no skip. Each test named in the trace proves its criterion or edge case, and the reasons for edge cases 1 and 2 hold. conventions-map rows walked: 2 domain constructions, both in VetDefaults (lines 27 and 33); 8 construction rows in the unit test, all expected Entry values built from named constants; 10 literal-bearing rows, 6 in the page test and 4 in the unit test. No mock is used. JaCoCo reports 0 missed lines in the vet package and 8 missed of 245 in owner.
- Security: SpecialtyController binds no request value, the JPQL is static, and the template prints stored names through th:text;  grep -rn 'utext'  over src/main finds nothing. The new exposure and its audience are stated in docs/system-design.md § Security Context. build.gradle and pom.xml are unchanged. The vulnerability scan was not run: scan-vulnerabilities is not bound, a gap the security brief lists. Versions from the dependency output: Spring Boot 4.2.1, Jackson databind 3.1.9, Thymeleaf 3.1.7.
- User-facing text: the template uses the keys specialties, name and vets, present in messages.properties:21-23, and I18nPropertiesSyncTest passed in the result files.
- Checks: build-tool.sh test, check-format and lint each ended BUILD SUCCESSFUL. Gradle reported the test and format tasks UP-TO-DATE, so those two runs confirm the author's results for unchanged inputs and did not execute the tests again; lint executed 12 tasks. The native image was not built in this review.

**generalist-reviewer**

- Round-2 finding resolved: docs/ubiquitous-language.md:37 now reads "Every term without an unconfirmed mark was extracted from persisted types", and the Specialty directory entry is marked "Name from the owner's request, 2026-12-31; definition and Avoid line unconfirmed". A grep for 'bootstrap survey', 'provisional' and 'every term/requirement/statement' over docs/*.md returned the scoped notes at docs/prd.md:8 and :10, docs/system-design.md:8 and :229, and this one. The round-1 fixes still stand.
- Owner's decisions: compared ledger line 1 with the docs diff. The route, stored name, first-then-last name, no entry for a veterinarian without a specialty, one page, and no link or navigation entry are all in REQ-VET-003 or its design. The docs/prd.md diff touches no Non-Goals row, and no write path is added. What stands beside an unheld specialty, the order, and a later entry point are recorded under Open Questions. The diff of the three principle briefs against the base is empty.
- Documents: read the full diff of the three changed documents. The four Done-when bullets match the four acceptance criteria, and REQ-VET-003 has its anchor. The Contracts rows, the Scale and Load row, the Security Context sentence and the cache note in item 5 match the code read.
- Placement, holder match: Vet.holds decides whether one veterinarian holds a specialty, by stored id. docs/architecture-principles.md § Logic Placement assigns a decision about one object to a method on that object.
- Placement, grouping, holder order and full-name composition: these sit in SpecialtyDirectory, an immutable record with List.copyOf (catalog row Value object), as its Contracts row assigns. SpecialtyController reads two repositories, delegates and selects the view, as the Web controller row requires.
- Placement, specialty order: the ORDER BY sits in SpecialtyRepository, whose Contracts row says "returning them in name order". It has the form of PetTypeRepository.java:36 (basis: grep, no IDE oracle used).
- Workload fit: one in-memory pass over the veterinarians per specialty matches the Scale and Load row, "Unrecorded, treated as bounded". The handler makes two repository calls, neither inside a loop.
- Tests: read both test classes and VetDefaults in full. The result files show 15 page-test and 6 unit-test executions, none failed or skipped. In the whole suite only the MySQL and PostgreSQL integration classes were skipped, 2 tests each, so the page was proven on H2 only. Each test the trace names proves its criterion or edge case, and the reasons for edge cases 1 and 2 hold. The 11 page rows and the error page cover the page templates found under templates/. conventions-map rows walked: 2 domain constructions, both in VetDefaults (lines 27 and 33); 8 construction rows in the unit test, all expected Entry values built from named constants; 10 literal-bearing rows, 6 in the page test and 4 in the unit test. No mock is used. JaCoCo line coverage: vet 0 missed of 54, model 0 of 18, owner 8 of 245.
- Security: SpecialtyController binds no request value, and both @Query strings in src/main are static (SpecialtyRepository.java:30, PetTypeRepository.java:36). The template prints stored names through th:text, and a grep for 'utext' over src/main finds nothing. docs/system-design.md § Security Context states what the new endpoint exposes and to whom. build.gradle and pom.xml are unchanged. The vulnerability scan was not run: scan-vulnerabilities is not bound, a gap the security brief lists. Versions from the dependency output: Spring Boot 4.2.1, Jackson databind 3.1.9, Thymeleaf 3.1.7.
- Checks: build-tool.sh test, check-format and lint each ended BUILD SUCCESSFUL. Gradle reported the test and format tasks UP-TO-DATE, so those two runs confirm the author's results for unchanged inputs and did not execute the tests again; lint executed 12 tasks. The native image was not built in this review, so the reflection hint is checked by reading only.

</details>

## Agents

Totals per agent type, spend-heaviest first. Spend is the accounted (transcript-derived) figure. Wall sums compute time across transcripts; parallel agents make it exceed elapsed time. Cache hit re-derives from summed tokens, never averaged percentages.

| agent | runs | models | spend | wall | cache hit |
|---|---|---|---|---|---|
| `(parent)` | 1 | opus-5-6 | $3.24 | 17m 4s | 96% |
| `agent-team:generalist-reviewer` | 3 | opus-5-6 | $2.66 | 4m 41s | 80% |

<details>
<summary>Per-transcript breakdown</summary>

One row per agent transcript, spend-heaviest first. Full token and per-stage figures: `agent-costs.json`.

| agent | models | spend | wall | cache hit |
|---|---|---|---|---|
| `(parent)` | opus-5-6 | $3.24 | 17m 4s | 96% |
| `agent-team:generalist-reviewer` | opus-5-6 | $0.99 | 2m 2s | 80% |
| `agent-team:generalist-reviewer` | opus-5-6 | $0.89 | 1m 27s | 80% |
| `agent-team:generalist-reviewer` | opus-5-6 | $0.78 | 1m 10s | 81% |

</details>

## Where the time went

Seconds per agent role, in the order the roles first started. **Model** is the time from each request to its response. Roles run beside one another and a parent waits for its agents, so the columns add up to more than the run's elapsed time.

| agent | sessions | requests | model | build and test | handoff | other tools | waiting | output tokens | timed | reasoning | median | 90% | histogram<br>0.35 to 256 s<br>`··1······10····100·`<br>`··│······│······│··` | failed requests | failed tool calls |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---|---:|---:|
| `(parent)` | 1 | 26 | 4m 57s | 7m 17s | 1.5s | 1m 30s | 4m 48s | 37,801 | 100% | 27% | 6.9s | 26s | `···▂·▆▃▂█▄▂▄▂▂▂····` | 0 | 0 |
| `generalist-reviewer` | 3 | 21 | 3m 46s | 1m 5s | 0.6s | 42s | 0.0s | 26,862 | 100% | 32% | 7.2s | 26s | `···▄▄▂·▄█▂▅▄▄▂·····` | 0 | 3 |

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
- model requested `claude-opus-5-6`; models used: opus-5-6
- SUT `woditschka/spring-petclinic` at `b5f05167336b` (branch `agent-team`)
- task fingerprint `c114e52759a0883a` · `2.1.358 (Claude Code)`

Generated by `evals/summarize.py` from this folder's records — regenerate rather than edit.
