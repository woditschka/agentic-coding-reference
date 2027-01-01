# specialty-directory r2 of the trial agent-generalist — v0.8.2

Specialty directory page (feature) · started 2026-12-31T19:45:43+00:00 · exec `claude-dev` · status **complete** · router `feature-complete`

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
| 5 (±1) | 4 (±0) | 3.75 (±0.25) | 4 (±0) | 3.75 (±0.25) |

Median (spread) over 3 sample(s) · rubric `rubric-v2.md` · `claude-opus-5-6` · $0.60. Advisory context, never part of the quality bar; findings below.

<details>
<summary>Per-sample findings, 1 small to 3 severe (judge-authored, untrusted text)</summary>

**Sample 1** — design-fit 5 · test-quality 4 · maintainability 3.75 · doc-fit 4 · doc-writing 3.75

> - **test-quality · gaps 1** — \<h2 th:text="#{specialties}">Specialties\</h2> and the column headings: no test asserts any label
> - **maintainability · test-coupling 1** — .containsSubsequence("surgery", ">none\<") and .doesNotContain(">none\<") match markup as text
> - **maintainability · test-weight 1** — theVeterinarianHoldingNoSpecialtyShouldAppearNowhere catches the same dropped filter as theVeterinarianShouldBeListedByFullNameUnderTheHeldSpecialtyOnly
> - **doc-fit · noise 1** — "Staff open it by its address alone", repeated in the no-navigation-entry criterion and the open question "REQ-VET-003 has none"
> - **doc-writing · clear 1** — "server-rendered HTML pages via Thymeleaf, among them a read-only specialty directory that shows every caller the specialties and the names of the veterinarians holding them"
> - **doc-writing · exact 1** — "Two reads, matched in memory in the simplest readable form; no pagination"

**Sample 2** — design-fit 4 · test-quality 4 · maintainability 4 · doc-fit 4 · doc-writing 3.5

> - **design-fit · model 1** — private static boolean holds(Vet veterinarian, Specialty specialty) — a predicate about one Vet sits in the mapper instead of on Vet
> - **test-quality · gaps 1** — \<h2 th:text="#{specialties}">, \<th th:text="#{vets}"> — no test asserts the page heading or column labels
> - **maintainability · test-coupling 1** — .containsSubsequence("surgery", ">none\<") and .doesNotContain(">none\<") match markup as text
> - **doc-fit · noise 1** — "Staff open it by its address alone", repeated by the no-link criterion and by "REQ-VET-003 has none; a follow-up request may add one"
> - **doc-writing · clear 1** — "server-rendered HTML pages via Thymeleaf, among them a read-only specialty directory that shows every caller the specialties and the names of the veterinarians holding them"
> - **doc-writing · concise 1** — "One page answers "which veterinarians hold this specialty"" restates the sentence before it
> - **doc-writing · exact 1** — "Two reads, matched in memory in the simplest readable form"

**Sample 3** — design-fit 5 · test-quality 4 · maintainability 3.75 · doc-fit 4 · doc-writing 3.75

> - **test-quality · gaps 1** — veterinarianNames = List.copyOf(veterinarianNames); no test fails if the defensive copy is removed
> - **maintainability · test-coupling 1** — .containsSubsequence("surgery", ">none\<") and .doesNotContain(">none\<") match markup as text
> - **maintainability · test-weight 1** — theVeterinarianHoldingNoSpecialtyShouldAppearNowhere catches the same broken filter as theVeterinarianShouldBeListedByFullNameUnderTheHeldSpecialtyOnly
> - **doc-fit · noise 1** — prd.md states it three times: "Staff open it by its address alone", "no navigation entry" criterion, " REQ-VET-003  has none"
> - **doc-writing · clear 1** — "server-rendered HTML pages via Thymeleaf, among them a read-only specialty directory that shows every caller the specialties and the names of the veterinarians holding them"
> - **doc-writing · exact 1** — "Two reads, matched in memory in the simplest readable form"

</details>

## Figures

| agent spend | wall | turns | cache hit | diff |
|---|---|---|---|---|
| $4.87 | 27m | 56 | 92% | 15 file(s) +639/−7 |

## Change

Patch over 400 lines — too large to embed; see [`change.patch`](change.patch).

## Pipeline

### REQ-VET-003 — Specialty directory

2 review rounds · 2 build-passes · no grade yet

| reviewer | R1 | R2 |
| --- | --- | --- |
| **code-quality** | · | · |
| **test** | · | · |
| **security** | · | · |
| **doc** | · | · |
| **generalist** | ✎ (2) | **✔** |

- ◇ **intake** Feature request: the vet list answers "which specialties does this vet hold", but staff also ask the inverse — "which vets hold this specialty". Two product decisions come with it, made here as the product owner: - A read-only specialty view of the existing directory is in scope; managing   veterinarians or specialties stays out of scope as before (non-goal NG-2   is unchanged). - The page is reachable by its URL alone: no navigation entry and no link   from another page is part of this request. A visible entry point may come   as a follow-up request. Add a specialty directory page: - GET /specialties.html lists every specialty the clinic knows by its stored   name, each with the veterinarians holding it. - Each veterinarian is shown by full name: first name, then last name (for   example "Helen Leary"). - A veterinarian holding no specialty appears under no specialty; the page   lists specialties, not the full vet roster. - All specialties render on one page — no pagination. Cover the new behavior with tests. These are all the product decisions; no further product answer will come during the work. Where a choice still seems open, take the narrowest reading consistent with this request and record the open question rather than waiting. · (2 decisions) · (human)
- ◇ **prd-entry** Specialty directory · (generalist)
- ◈ **design-block** **minor** · (generalist)
- ▲ **build-pass** 20:06 · check-dependencies, check-format, lint, test, build, handoff-log, autofix-audit, contracts-sync, conventions-map
- ✎ **review generalist** · **changes_requested** · (2 findings) · ***◷ 1m***
  - **[blocked]** `WhenYouMapTheSpecialtyDirectoryTest.ja` No test fails when a veterinarian is listed under a specialty they do not hold, although "which vets hold this specialty" is the question the page answers (acceptance criterion 1). Read by hand, not run as a plant: if the match in SpecialtyDirectoryMapper.java:51 `anyMatch(held -> held.getId().equals(specialty.getId()))` became `anyMatch(held -> true)`, all seven mapper tests would still pass. They use either one specialty, no veterinarian, a veterinarian with no specialty (line 87), or one who holds both listed specialties (line 98). The page test would pass too: `.containsSubsequence("radiology", "Helen Leary", "Henry Stevens", "surgery", "Rafael Ortega")` (SpecialtyDirectoryPageTest.java:60) tolerates extra names between the expected ones. testing-principles.md § Coverage: a rule is covered when breaking it fails a test in the suite of the unit that owns it.
    - fix: Add a mapper test with two specialties and a veterinarian holding only one of them, and compare the whole entries: the name under the held specialty, an empty list under the other. See it fail with the match replaced by `true`, undo the plant by hand, and name the test under criterion 1 in the coverage trace.
  - **[blocked]** `WhenYouMapTheSpecialtyDirectoryTest.ja` `theVeterinarianShouldBeNamedByFirstThenLastNameUnderTheSpecialty` repeats its neighbor (testing-principles.md § The Cost of a Test). A wrong name order, a wrong separator or a dropped veterinarian already fails `theVeterinarianShouldBeFoundWhenTheSpecialtyWasLoadedSeparately` (line 42), which asserts the identical entry `new SpecialtyDirectoryEntry(RADIOLOGY, List.of("Helen Leary"))` and also catches comparison by instance. `theVeterinariansShouldBeListedByLastThenFirstName` (line 66) fails for the name format as well. The tests at 42 and 66 stay; the one at 32 catches no defect of its own.
    - fix: Turn this test into the missing case of the other finding, or remove it, and point criterion 3 of the coverage trace at a test that stays and asserts the full name.
- ▲ **build-pass** 20:11 · check-dependencies, check-format, lint, test, build, handoff-log, autofix-audit, contracts-sync, conventions-map
- ✔ **review generalist** · **approved** · ***◷ 1m***

<details>
<summary>What the reviewers approved (from <code>handoff.jsonl</code>)</summary>

**generalist-reviewer**

- Owner's decisions: compared line 1 with the PRD section, the Open Questions and the diff. Read-only page, URL-only access, every specialty, first name then last name, no veterinarian without a specialty and no pagination each appear in the REQ-VET-003 prose or bullets. The NG-2 row and all other Non-Goals rows are untouched by the diff. The two choices the owner left open, an unheld specialty shown as none and the listing order, are recorded in docs/prd.md § Open Questions together with the possible entry point. No principle brief is in the changed-file list.
- Documents: the req-vet-003 anchor exists, the number follows the withdrawn REQ-VET-002, and the PRD text names no code symbol. Neither edge case repeats a Done-when bullet. The four new Contracts rows and the changed Vet, Specialty and VetRepository rows match the sources I read and carry the requirement id.  Specialty directory  is defined in docs/ubiquitous-language.md:55. The cached-veterinarians and uncached-specialties skew is stated under Open Questions from the Survey, item 5.
- Code, placement walk: matching holders to a specialty, ordering specialties by name, ordering holders by last then first name, and composing the full name all land in  SpecialtyDirectoryMapper , a stateless class of static methods. architecture-principles.md § Logic Placement assigns a change of representation, a view model, to a mapper, and system-design.md § Contracts assigns this one.  SpecialtyController  only reads two repositories, calls the mapper and selects the view. The held-by-none wording is display logic in the template, as in vetList.html.
- Code, scope and vocabulary: names follow the vocabulary ( Vet  in code, Veterinarian in prose, Specialty).  SpecialtyDirectoryEntry  is public because  PetClinicRuntimeHints  in the root package uses it; the controller, mapper and repository are package-private. The native-image hint serves the supported native build that system-design.md § Overview records. I walked the 5 production comment rows of conventions-map; the one at SpecialtyDirectoryMapper.java:46-49 explains why identifiers are compared.
- Code, workload: the row in system-design.md § Scale and Load is marked  unrecorded, treated as bounded , so two reads and an in-memory match are the simplest correct form.  Vet.specialties  is  FetchType.EAGER , and no repository call sits inside a loop.
- Tests, apart from the two findings: read all 13 new tests and each test the coverage trace names. Unheld specialty, order, two specialties, no specialty, no pagination and no link are each asserted. The page test uses hand-written in-memory repositories with MockMvc and no Mockito, and each test sets both fakes before it acts. The entry-point test scans every template for the route. conventions-map lists 14 construction rows in the test files: entity construction stays in VetTestData.java:39 and :45, and the rest are expected records, the two fakes, the runtime hints, the id counter and one exception.
- Security: the route takes no request value, so it adds no binding, query or path composition. specialtyList.html renders stored values through  th:text ; a grep for  th:utext  and  __${  in it returned nothing. The new endpoint's exposure is stated in system-design.md § Security Context, as the brief's row on widening the exposed surface asks. git diff --stat shows no change to build.gradle or pom.xml. scan-vulnerabilities is not implemented in scripts/stack.sh, a standing gap the brief lists, so no CVE match ran; the dependency tree shows Spring Boot 4.2.1, Thymeleaf 3.1.7 and jackson-databind 3.1.9.
- Checks run once each:  test  ended BUILD SUCCESSFUL, but Gradle reported the test task UP-TO-DATE, so it confirmed the earlier result for the same inputs and did not execute the tests again. The result files show no failure or error; the MySQL and PostgreSQL integration tests are skipped there.  check-format  was successful and also up to date;  lint  was successful.
- Not run: a native-image build. Whether  #lists.isEmpty  in specialtyList.html:21, the only  #lists  use in the templates, resolves in a native image is not verified in this review. The page was not opened against MySQL or PostgreSQL.

**generalist-reviewer**

- Round 1 findings are resolved. Wrong-holder gap:  theVeterinarianShouldBeListedByFullNameUnderTheHeldSpecialtyOnly  (WhenYouMapTheSpecialtyDirectoryTest.java) maps two specialties with a veterinarian holding only one, and expects  new SpecialtyDirectoryEntry("surgery", List.of())  for the other. By reading, a match that is always true would put "Helen Leary" there and fail it; I did not run that plant. Repeat: the former full-name-only test is gone, and criterion 3 of the trace names the new test, which asserts "Helen Leary".
- Owner's decisions: compared line 1 with the whole specification change. Every specialty by stored name, first then last name, no veterinarian without a specialty, one page, read-only and reachable by URL alone are each stated under REQ-VET-003. The diff touches no Non-Goals row and no principle brief. What the owner left open (presentation of an unheld specialty, listing order, a later entry point) is recorded under docs/prd.md Open Questions.
- Documents: checked the changed parts of docs/prd.md, docs/system-design.md and docs/ubiquitous-language.md. The anchor req-vet-003 exists, the number follows the withdrawn REQ-VET-002, and the new PRD text names no code symbol or mechanism. The four new Contracts rows match the sources I read. The package tree, the Scale and Load row, the Security Context output and the cache question (Open Questions from the Survey, item 5) describe the code as it stands.  Specialty directory  is defined in the vocabulary.
- Code, placement walk: matching holders by identifier (SpecialtyDirectoryMapper.java:51), specialty order (:33), holder order (:41) and full-name composition (:42) all land in SpecialtyDirectoryMapper. architecture-principles.md Logic Placement assigns a change of representation,  a view model , to a mapper, and system-design.md Contracts assigns this mapping to that class. SpecialtyController reads two repositories, calls the mapper and selects the view, so it holds no rule. The none wording is display logic in the template, as in vetList.html.
- Code, scope, vocabulary and workload: nothing goes past the acceptance bullets. The native-image hint serves the native build that system-design.md Overview records, and is why SpecialtyDirectoryEntry is public. Names use the defined terms. The two reads and in-memory match fit the row marked  unrecorded, treated as bounded ; Vet.specialties is  FetchType.EAGER  and no repository call sits in a loop. The 5 production comment rows of conventions-map were read; none restates the code. Headings reuse existing message keys: a grep for specialties, name, vets and none found each in 10 of the 11 bundles, and messages_en.properties is empty by its own comment, falling back to the default.
- Tests: read all 12 new tests and every test the coverage trace names; each criterion and both edge cases are proven by the tests named for them. The no-specialty test also catches a match that is vacuously true for an empty list. conventions-map lists 14 construction rows in the test files: 2 in WhenYouBuildANativeImageTest, 3 in SpecialtyDirectoryPageTest, 3 in VetTestData and 6 in WhenYouMapTheSpecialtyDirectoryTest. The entity constructions sit only in VetTestData; the mapper rows are expected records with visible values. A grep for  verify( ,  should(  and  @Mock  in the new tests returned nothing; the page test uses hand-written in-memory repositories, set by each test before it acts. The JaCoCo report shows 100% instruction and branch coverage for the vet package.
- Security: the handler takes only  Model , so no request value is bound, queried or composed into a path. specialtyList.html renders stored values through  th:text ; a grep for  th:utext  and  __${  in it returned nothing. No secret, log line or exception message is added in production code. system-design.md Security Context states what the endpoint shows and to whom, as the brief's row on the exposed surface asks. build.gradle and pom.xml are unchanged. scan-vulnerabilities is not implemented in scripts/stack.sh, a gap the brief lists, so no CVE match ran; resolved versions are Spring Boot 4.2.1, Thymeleaf 3.1.7 and jackson-databind 3.1.9.
- Checks, once each: test, check-format and lint ended BUILD SUCCESSFUL. Gradle reported the test and format tasks UP-TO-DATE, so this review did not execute the tests again; the stored results are from 20:10:48 to 20:11:00 UTC, after the last change to the mapper and its test, with no failure or error. MySqlIntegrationTests and PostgresIntegrationTests are skipped there.
- Not run: a native-image build, so whether  #lists.isEmpty  (specialtyList.html:21) resolves in a native image is not verified in this review. The page was not opened in a browser, nor against MySQL or PostgreSQL.

</details>

## Agents

Totals per agent type, spend-heaviest first. Spend is the accounted (transcript-derived) figure. Wall sums compute time across transcripts; parallel agents make it exceed elapsed time. Cache hit re-derives from summed tokens, never averaged percentages.

| agent | runs | models | spend | wall | cache hit |
|---|---|---|---|---|---|
| `(parent)` | 1 | opus-5-6 | $3.08 | 26m 34s | 95% |
| `agent-team:generalist-reviewer` | 2 | opus-5-6 | $1.79 | 3m 19s | 80% |

<details>
<summary>Per-transcript breakdown</summary>

One row per agent transcript, spend-heaviest first. Full token and per-stage figures: `agent-costs.json`.

| agent | models | spend | wall | cache hit |
|---|---|---|---|---|
| `(parent)` | opus-5-6 | $3.08 | 26m 34s | 95% |
| `agent-team:generalist-reviewer` | opus-5-6 | $0.92 | 1m 59s | 80% |
| `agent-team:generalist-reviewer` | opus-5-6 | $0.87 | 1m 20s | 79% |

</details>

## Where the time went

Seconds per agent role, in the order the roles first started. **Model** is the time from each request to its response. Roles run beside one another and a parent waits for its agents, so the columns add up to more than the run's elapsed time.

| agent | sessions | requests | model | build and test | handoff | other tools | waiting | output tokens | timed | reasoning | median | 90% | histogram<br>0.35 to 256 s<br>`··1······10····100·`<br>`··│······│······│··` | failed requests | failed tool calls |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---|---:|---:|
| `(parent)` | 1 | 25 | 4m 47s | 3m 10s | 10m 2s | 7m 35s | 3m 24s | 36,755 | 100% | 27% | 4.9s | 30s | `···▂▂▆▅█·▅▂▂▅▂▂····` | 0 | 0 |
| `generalist-reviewer` | 2 | 13 | 2m 24s | 58s | 0.9s | 22s | 0.0s | 17,759 | 100% | 34% | 7.6s | 26s | `··▃▃▃·▃·█▃▃▆▆······` | 0 | 0 |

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
