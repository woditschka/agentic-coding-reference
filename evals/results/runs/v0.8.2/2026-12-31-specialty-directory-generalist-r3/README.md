# specialty-directory r3 of the trial agent-generalist — v0.8.2

Specialty directory page (feature) · started 2026-12-31T22:51:07+00:00 · exec `claude-dev` · status **complete** · router `feature-complete`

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
| 4 (±1) | 4 (±0) | 3.75 (±0.25) | 4 (±0) | 3.75 (±0) |

Median (spread) over 3 sample(s) · rubric `rubric-v2.md` · `claude-opus-5-6` · $0.56. Advisory context, never part of the quality bar; findings below.

<details>
<summary>Per-sample findings, 1 small to 3 severe (judge-authored, untrusted text)</summary>

**Sample 1** — design-fit 4 · test-quality 4 · maintainability 3.75 · doc-fit 4 · doc-writing 3.75

> - **design-fit · model 1** — private static boolean holds(Vet vet, Specialty specialty): a question about one Vet, answered in the directory entry instead of on Vet
> - **test-quality · gaps 1** — @RegisterReflection(classes = SpecialtyDirectoryEntry.class, ...) has no test that the hint is registered
> - **maintainability · test-coupling 1** — html.replaceAll("\<\[^>\]*>", " ") matched against one contiguous string, so a column or label change breaks it
> - **maintainability · test-weight 1** — theVeterinarianShouldBeShownByFirstNameThenLastName: swapped names already fail the containsExactly assertions in the other entry tests
> - **doc-fit · noise 1** — prd.md states three times that the page has no link: "by its address  /specialties.html  alone", the Done-when bullet, "reachable by its address alone"
> - **doc-writing · exact 1** — Simplest readable form: one read of each collection, matched in memory and rendered unpaged
> - **doc-writing · right-level 1** — Registers the native-image reflection hint its template needs for  SpecialtyDirectoryEntry

**Sample 2** — design-fit 4 · test-quality 4 · maintainability 4 · doc-fit 4 · doc-writing 3.75

> - **design-fit · model 1** — private static boolean holds(Vet vet, Specialty specialty); private static String fullName(Vet vet): single-vet behavior kept outside Vet
> - **test-quality · gaps 1** — @RegisterReflection(classes = SpecialtyDirectoryEntry.class, memberCategories = MemberCategory.INVOKE_PUBLIC_METHODS) has no test
> - **maintainability · test-weight 1** — theVeterinarianShouldBeShownByFirstNameThenLastName: the ordering test's containsExactly("Bruno Leary", "Helen Leary", "Adam Stevens") already catches a wrong name order
> - **doc-fit · noise 1** — "staff reach it by its address  /specialties.html  alone", repeated in a Done-when bullet and in "keeps it reachable by its address alone"
> - **doc-writing · exact 1** — "Simplest readable form: one read of each collection, matched in memory and rendered unpaged"
> - **doc-writing · right-level 1** — "Registers the native-image reflection hint its template needs for  SpecialtyDirectoryEntry "

**Sample 3** — design-fit 5 · test-quality 4 · maintainability 3.75 · doc-fit 4 · doc-writing 3.75

> - **test-quality · gaps 1** — @RegisterReflection(classes = SpecialtyDirectoryEntry.class, memberCategories = MemberCategory.INVOKE_PUBLIC_METHODS) has no test
> - **maintainability · test-coupling 1** — return html.replaceAll("\<\[^>\]*>", " ").replaceAll("\\s+", " "); then the whole table is matched as one text run
> - **maintainability · test-weight 1** — theVeterinarianShouldBeShownByFirstNameThenLastName: the name order is also caught by every containsExactly assertion in the same class
> - **doc-fit · noise 1** — " REQ-VET-003  keeps it reachable by its address alone" repeats the narrative and the no-link acceptance bullet in prd.md
> - **doc-writing · exact 1** — Simplest readable form: one read of each collection, matched in memory and rendered unpaged
> - **doc-writing · right-level 1** — Registers the native-image reflection hint its template needs for  SpecialtyDirectoryEntry

</details>

## Figures

| agent spend | wall | turns | cache hit | diff |
|---|---|---|---|---|
| $4.36 | 13m | 42 | 90% | 9 file(s) +402/−10 |

## Change

Patch over 400 lines — too large to embed; see [`change.patch`](change.patch).

## Pipeline

### REQ-VET-003 — Staff can see which veterinarians hold each specialty

2 review rounds · 2 build-passes · no grade yet

| reviewer | R1 | R2 |
| --- | --- | --- |
| **code-quality** | · | · |
| **test** | · | · |
| **security** | · | · |
| **doc** | · | · |
| **generalist** | ✎ (2) | **✔** |

- ◇ **intake** Feature request: the vet list answers "which specialties does this vet hold", but staff also ask the inverse — "which vets hold this specialty". Two product decisions come with it, made here as the product owner: - A read-only specialty view of the existing directory is in scope; managing   veterinarians or specialties stays out of scope as before (non-goal NG-2   is unchanged). - The page is reachable by its URL alone: no navigation entry and no link   from another page is part of this request. A visible entry point may come   as a follow-up request. Add a specialty directory page: - GET /specialties.html lists every specialty the clinic knows by its stored   name, each with the veterinarians holding it. - Each veterinarian is shown by full name: first name, then last name (for   example "Helen Leary"). - A veterinarian holding no specialty appears under no specialty; the page   lists specialties, not the full vet roster. - All specialties render on one page — no pagination. Cover the new behavior with tests. These are all the product decisions; no further product answer will come during the work. Where a choice still seems open, take the narrowest reading consistent with this request and record the open question rather than waiting. · (2 decisions) · (human)
- ◇ **prd-entry** Staff can see which veterinarians hold each specialty · (generalist)
- ◈ **design-block** **minor** · (generalist)
- ◈ **design-block** **minor** · (generalist) · supersedes L3
- ◈ **design-block** **minor** · (generalist) · supersedes L4
- ▲ **build-pass** 22:58 · check-dependencies, check-format, lint, test, build, handoff-log, autofix-audit, contracts-sync, conventions-map
- ✎ **review generalist** · **changes_requested** · (2 findings) · ***◷ 2m***
  - [autofix] `WhenYouListASpecialtyTest.java:42` No test fails when veterinarians are matched to a specialty by its name instead of its identity. docs/system-design.md:103 states the rule: 'Matches by specialty identity, never by name or instance'. Matching by instance is caught, because radiology() builds a new object per call. Matching by name is not: the unit test's specialties are aSpecialty(1, "radiology") (line 78) and aSpecialty(2, "surgery") (line 82), so name and id always agree, and the three seeded names in db/h2/data.sql are distinct too. The case is reachable: all three schema.sql files give specialties.name only an index, with no uniqueness constraint. If SpecialtyDirectoryEntry.java:44 compared names, two specialties of the same name would each list the holders of both, which breaks the criterion 'exactly the veterinarians holding it', and the suite would stay green. docs/testing-principles.md § Coverage: 'A rule is covered when breaking it fails a test in the suite of the unit that owns it'. Established by reading; no mutation was run.
    - fix: Add one unit test in WhenYouListASpecialtyTest with two specialties of the same name and different ids, one veterinarian holding each, and assert that the entry of the first lists only its own holder. Production code does not change.
  - [autofix] `system-design.md:8 and docs/prd.md:10` Two provenance notes that this change edited now contradict the rows it added. docs/system-design.md:8 still says 'Every statement in this document was read off the working tree at the bootstrap survey', but the SpecialtyRepository, SpecialtyDirectoryEntry and SpecialtyController rows, the Scale and Load row and the Specialty directory exposure bullet were written for this feature. docs/prd.md:10 still says 'One thing has since been confirmed: this is a demonstration', while the same paragraph now speaks of requirements marked confirmed and REQ-VET-003 carries '(confirmed 2026-12-31)'. A cold reader takes the new design for survey output and the owner's request for unconfirmed. The third such note, in docs/ubiquitous-language.md, was amended with its exception and is sound.
    - fix: In docs/system-design.md:8, limit the survey claim to the statements that do not serve REQ-VET-003. In docs/prd.md:10, name REQ-VET-003 beside the demonstration framing as confirmed, without a count.
  - ▹ rec: specialtyDirectory.html:21 calls 'entry.veterinarianNames.isEmpty()', the only template expression that calls a method directly on a list. The hint on SpecialtyController covers the record's two accessors only: in the generated reachability-metadata.json, java.util.List is registered without methods and no list type registers isEmpty. The page may therefore fail in a native image, although docs/system-design.md:104 says the hint is what the template needs. This is unproven, as no native image was built. Confirm it in a native run or avoid the method call.
  - ▹ rec: SpecialtyDirectoryTest.java:65 asserts '" none dentistry"'. The reader must work out that dentistry is there only as the next row. An assertion on the one row would say what is meant. The expected text at line 57 also joins two literals on one line for no reason.
- ◈ **design-block** **minor** · (generalist) · supersedes L5
- ▲ **build-pass** 23:03 · check-dependencies, check-format, lint, test, build, handoff-log, autofix-audit, contracts-sync, conventions-map
- ✔ **review generalist** · **approved** · ***◷ 1m***

<details>
<summary>What the reviewers approved (from <code>handoff.jsonl</code>)</summary>

**generalist-reviewer**

- Owner's decisions: each specification change was compared with intake line 1. The read-only view, the URL-only access, stored names, first-then-last name, no entry for a veterinarian without a specialty and the single page each trace to a quoted sentence. The Non-Goals table has no changed row, so NG-2 stands. The three choices the owner left open (a specialty nobody holds, ordering, a later entry point) are recorded under Open Questions in docs/prd.md. No principle brief is in the change set (changeset --name-only).
- Documents: the req-vet-003 anchor exists, the ID follows the withdrawn REQ-VET-002, the PRD text names no code symbol, and Specialty Directory is defined in the vocabulary. The design rows match the code they point at. The two provenance notes are the exception, see findings.
- Placement, holder match: 'private static boolean holds(Vet vet, Specialty specialty)' (SpecialtyDirectoryEntry.java:43) sits in an immutable value object, per architecture-principles § Logic Placement, which sends a predicate over candidates out of the bean.
- Placement, veterinarian order: '.sorted(Comparator.comparing(Vet::getLastName).thenComparing(Vet::getFirstName))' (SpecialtyDirectoryEntry.java:36) sits in the same value object, per the same section.
- Placement, full-name composition: 'private static String fullName(Vet vet)' (SpecialtyDirectoryEntry.java:47) is a change of representation, kept out of the bean by the same section in a static pure creator without framework imports.
- Placement, specialty order: findAllByOrderByName in SpecialtyRepository, per the Repository row; PetTypeRepository returns its types in name order the same way. SpecialtyController only sequences two reads and selects the view, per the Web controller row.
- Code, scope and workload: nothing beyond the acceptance bullets was added. Each collection is read once per request (SpecialtyController.java:45-46), with no query in the loop, and the nested in-memory match fits the Scale and Load row 'Unrecorded, treated as bounded'. New types are package-private. The template's four message keys (specialties, name, vets, none) are present in the ten bundles a grep of messages/*.properties listed.
- Tests: all seven new tests were read against the trace, and each criterion and in-scope edge case has a test that proves it, apart from the identity gap in the findings. The reasons for edge cases 1 and 2 hold, since the change touches neither VetController nor Vet. conventions-map rows walked: SpecialtyDirectoryTest 1 construction and 6 literal lines, WhenYouListASpecialtyTest 3 constructions and 10 literal lines. Entities are built by the no-argument constructor and setters inside named functions, as the persistence exception allows. No mocks are used.
- Checks run once each: build-tool test, check-format and lint all ended BUILD SUCCESSFUL. test and check-format reported UP-TO-DATE, so the results are those of the preceding build on the same inputs: 7 new tests, 0 failures. The MySQL and PostgreSQL integration classes were skipped (2 of 2 each), so the page is not proven on those databases. JaCoCo line coverage of the vet package: 54 covered, 0 missed.
- Security: the route binds no request value and changes nothing. Names are rendered through th:text; grep for utext, innerHTML and preprocessing in specialtyDirectory.html returned nothing. The added exposure is stated in docs/system-design.md:181. No dependency changed: build.gradle and pom.xml are not in the change set. The vulnerability scan was not run because no scanner is bound; resolved versions are Spring Boot 4.2.1, Thymeleaf 3.1.7 and Jackson databind 3.1.9.
- Not run: a native-image build, and the IDE oracle. Symbol claims rest on grep and file reads.

**generalist-reviewer**

- Round 1 findings, resolved. Identity gap: WhenYouListASpecialtyTest.java:57 'theVeterinariansOfAnotherSpecialtyWithTheSameNameShouldNotBeListed' gives a namesake specialty id 3 and the name of radiology, and expects only the holder of radiology. A match by name would list both holders and fail it. Established by reading; no mutation was run. Provenance notes: docs/system-design.md:8 now reads 'except those on the specialty directory ( REQ-VET-003 )', and docs/prd.md:10 names 'REQ-VET-003' as confirmed, without a count.
- Round 1 recommendations, also taken up: the template no longer calls a method on a list. specialtyDirectory.html:21 reads 'th:if="${entry.unheld}"', served by 'public boolean isUnheld()' (SpecialtyDirectoryEntry.java:41). The generated reachability-metadata.json registers SpecialtyDirectoryEntry with allPublicMethods true, which covers that method.
- Owner's decisions: the whole specification change was compared again with intake line 1. The read-only view, URL-only access, stored names, first-then-last name, no entry for a veterinarian without a specialty and the single page each trace to a quoted sentence. No Non-Goals row changed, so NG-2 stands. Showing an unheld specialty as having none, the ordering, and a later entry point are recorded under Open Questions in docs/prd.md. No principle brief is in the change set (changeset --name-only).
- Documents: the req-vet-003 anchor exists, the ID follows the withdrawn REQ-VET-002, the PRD text names no code symbol, and Specialty Directory is defined in the vocabulary. The SpecialtyRepository, SpecialtyDirectoryEntry and SpecialtyController rows, the Scale and Load row and the exposure bullet were compared with the code and match it.
- Placement, holder match: 'private static boolean holds(Vet vet, Specialty specialty)' (SpecialtyDirectoryEntry.java:47) is a predicate over candidates in an immutable value object, outside the bean, per architecture-principles § Logic Placement.
- Placement, veterinarian order: '.sorted(Comparator.comparing(Vet::getLastName).thenComparing(Vet::getFirstName))' (SpecialtyDirectoryEntry.java:36) sits in the same value object, per the same section.
- Placement, full-name composition: 'private static String fullName(Vet vet)' (SpecialtyDirectoryEntry.java:51) is a change of representation in a pure static function, kept out of the bean per the same section.
- Placement, the predicate this round added: 'public boolean isUnheld()' (SpecialtyDirectoryEntry.java:41) concerns one object and is a method on that value object, as § Logic Placement assigns.
- Placement, specialty order: 'List\<Specialty> findAllByOrderByName();' (SpecialtyRepository.java:29), per the Repository row. SpecialtyController sequences two reads and selects the view, per the Web controller row.
- Code, scope and workload: nothing beyond the acceptance bullets was added. Each collection is read once per request (SpecialtyController.java:46-47) with no query in the loop, and the in-memory match fits the Scale and Load row 'Unrecorded, treated as bounded' (docs/system-design.md:129). New types are package-private. The message keys specialties, name, vets and none are each in 10 of the 11 bundles; messages_en.properties lacks them, and English comes from the default bundle.
- Tests: all eight new tests were read against the coverage map. Every criterion and edge cases 3 and 4 have a test that proves them, and the reasons for edge cases 1 and 2 hold, since the change touches neither VetController nor Vet. The seeded-page test asserts the exact text of the held rows, so a wrong 'none' on a held specialty fails it. conventions-map rows walked: SpecialtyDirectoryTest 1 construction and 6 literal lines, WhenYouListASpecialtyTest 3 constructions and 13 literal lines. Entities are built by constructor and setters inside named functions, as the persistence exception allows. No mocks are used.
- Checks run once each: build-tool test, check-format and lint all ended BUILD SUCCESSFUL. test and check-format reported UP-TO-DATE, so their results are those of the preceding build on the same inputs. The result files show 8 new tests with 0 failures. MySqlIntegrationTests and PostgresIntegrationTests were skipped (2 of 2 each), so the page is not proven on those databases. JaCoCo line coverage of the vet package: 55 covered, 0 missed.
- Security: the route binds no request value and changes nothing. Names are rendered through th:text; a grep of specialtyDirectory.html for utext, innerHTML and '__$' preprocessing returned nothing. The added exposure is stated in docs/system-design.md:181 'Specialty directory exposure'. build.gradle and pom.xml are unchanged against ed89493. No vulnerability scan ran, because no scanner is bound; resolved versions are Spring Boot 4.2.1, Thymeleaf 3.1.7 and Jackson databind 3.1.9.
- Not run: a native-image build, a mutation of the code, and the IDE oracle. Symbol claims rest on grep and file reads.

</details>

## Agents

Totals per agent type, spend-heaviest first. Spend is the accounted (transcript-derived) figure. Wall sums compute time across transcripts; parallel agents make it exceed elapsed time. Cache hit re-derives from summed tokens, never averaged percentages.

| agent | runs | models | spend | wall | cache hit |
|---|---|---|---|---|---|
| `(parent)` | 1 | opus-5-6 | $2.30 | 13m 19s | 93% |
| `agent-team:generalist-reviewer` | 2 | opus-5-6 | $2.06 | 3m 49s | 86% |

<details>
<summary>Per-transcript breakdown</summary>

One row per agent transcript, spend-heaviest first. Full token and per-stage figures: `agent-costs.json`.

| agent | models | spend | wall | cache hit |
|---|---|---|---|---|
| `(parent)` | opus-5-6 | $2.30 | 13m 19s | 93% |
| `agent-team:generalist-reviewer` | opus-5-6 | $1.25 | 2m 34s | 88% |
| `agent-team:generalist-reviewer` | opus-5-6 | $0.81 | 1m 15s | 81% |

</details>

## Where the time went

Seconds per agent role, in the order the roles first started. **Model** is the time from each request to its response. Roles run beside one another and a parent waits for its agents, so the columns add up to more than the run's elapsed time.

| agent | sessions | requests | model | build and test | handoff | other tools | waiting | output tokens | timed | reasoning | median | 90% | histogram<br>0.35 to 256 s<br>`··1······10····100·`<br>`··│······│······│··` | failed requests | failed tool calls |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---|---:|---:|
| `(parent)` | 1 | 17 | 3m 35s | 5m 51s | 1.1s | 2m 21s | 3m 54s | 27,555 | 100% | 32% | 6.2s | 21s | `····▆▆▆▆▆▆▃█···▃···` | 0 | 1 |
| `generalist-reviewer` | 2 | 18 | 3m 9s | 42s | 0.8s | 4.3s | 0.0s | 22,828 | 100% | 39% | 6.2s | 24s | `···▅▃▃▃▆█▃▃▅▃·▃····` | 0 | 1 |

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
