# specialty-directory r3 of the trial agent-generalist on Codex CLI — v0.8.2

Specialty directory page (feature) · started 2027-01-01T07:27:15+00:00 · exec `codex-dev` · status **complete** · outcome **finished** · router `feature-complete`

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
| suite (pristine baseline) | ? |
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
| 3 (±1) | 3.5 (±0.25) | 4 (±0.25) | 4 (±1) | 4 (±0.25) |

Median (spread) over 3 sample(s) · rubric `rubric-v2.md` · `claude-opus-5-6` · $0.51. Advisory context, never part of the quality bar; findings below.

<details>
<summary>Per-sample findings, 1 small to 3 severe (judge-authored, untrusted text)</summary>

**Sample 1** — design-fit 3 · test-quality 3.75 · maintainability 3.75 · doc-fit 4 · doc-writing 4

> - **design-fit · model 2** — static Map\<Integer, List\<Vet>> fromVets(Collection\<Vet> vets); template joins with vetsBySpecialty\[specialty.id\] and relies on null for unheld specialties
> - **test-quality · readable 1** — theDirectoryShouldShowAllSpecialtiesIncludingThoseWithoutHoldersOnOnePage also asserts doesNotContain(DIRECTORY_LINK, FORM, WITHOUT_SPECIALTY), which its name does not state
> - **test-quality · independent 1** — "Linda Douglas", "Rafael Ortega", "Helen Leary" and "James Carter" come from seed data the test neither creates nor names as its source
> - **maintainability · test-coupling 1** — "Eye &amp; Ear\</th>\\s*\<td>\\s*\</td>" and page.split("\</tr>") match table markup as text
> - **maintainability · test-weight 1** — WITHOUT_SPECIALTY = "James Carter" and RADIOLOGY_ONLY on the page re-prove the exclusions already proven in theGroupsShouldContainOnlyTheHoldersOfEachSpecialty
> - **doc-fit · noise 1** — The template iterates over all specialties and escapes stored names. Missing groups yield empty lists.
> - **doc-writing · clear 1** — Groups veterinarians by stored specialty identity independently of cached object identity

**Sample 2** — design-fit 3 · test-quality 3.5 · maintainability 4 · doc-fit 5 · doc-writing 3.75

> - **design-fit · model 2** — static Map\<Integer, List\<Vet>> fromVets(Collection\<Vet> vets); template joins it through vetsBySpecialty\[specialty.id\], with null standing for no holders
> - **test-quality · gaps 1** — \<h2 th:text="#{specialties}">Specialties\</h2> and the column labels are asserted by no test
> - **test-quality · readable 1** — theDirectoryShouldShowAllSpecialtiesIncludingThoseWithoutHoldersOnOnePage also asserts .doesNotContain(DIRECTORY_LINK, FORM, WITHOUT_SPECIALTY), which its name omits
> - **test-quality · independent 1** — SHARED_HOLDER = "Linda Douglas"; SURGERY_ONLY = "Rafael Ortega" rely on seed rows the test neither creates nor names as seed data
> - **maintainability · test-coupling 1** — EMPTY_HOLDER_CELL = "Eye &amp; Ear\</th>\\s*\<td>\\s*\</td>"; page.split(ROW_END)
> - **doc-writing · clear 1** — Groups veterinarians by stored specialty identity independently of cached object identity
> - **doc-writing · right-level 1** — The template iterates over all specialties and escapes stored names. Missing groups yield empty lists.

**Sample 3** — design-fit 4 · test-quality 3.5 · maintainability 4 · doc-fit 4 · doc-writing 4

> - **design-fit · model 1** — static Map\<Integer, List\<Vet>> fromVets(Collection\<Vet> vets)
> - **test-quality · gaps 1** — \<h2 th:text="#{specialties}">Specialties\</h2>
> - **test-quality · readable 1** — .doesNotContain(DIRECTORY_LINK, FORM, WITHOUT_SPECIALTY) in theDirectoryShouldShowAllSpecialtiesIncludingThoseWithoutHoldersOnOnePage
> - **test-quality · independent 1** — final String SHARED_HOLDER = "Linda Douglas"; final String SURGERY_ONLY = "Rafael Ortega";
> - **maintainability · test-coupling 1** — final String EMPTY_HOLDER_CELL = "Eye &amp; Ear\</th>\\s*\<td>\\s*\</td>"; page.split(ROW_END)
> - **doc-fit · noise 1** — The template iterates over all specialties and escapes stored names. Missing groups yield empty lists.
> - **doc-writing · clear 1** — Groups veterinarians by stored specialty identity independently of cached object identity

</details>

## Figures

| agent spend | wall | turns | cache hit | diff |
|---|---|---|---|---|
| $5.58 | 12m | ? | ? | 9 file(s) +319/−12 |

Spend basis: the run's tokens at the provider's API list prices, summed over the root session and its agents; no bill

## Change

Patch over 400 lines — too large to embed; see [`change.patch`](change.patch).

## Pipeline

### REQ-VET-003 — Staff can see veterinarians by specialty

2 review rounds · 2 build-passes · no grade yet

| reviewer | R1 | R2 |
| --- | --- | --- |
| **code-quality** | · | · |
| **test** | · | · |
| **security** | · | · |
| **doc** | · | · |
| **generalist** | ✎ (2) | **✔** |

- ◇ **intake** Feature request: the vet list answers "which specialties does this vet hold", but staff also ask the inverse — "which vets hold this specialty". Two product decisions come with it, made here as the product owner: - A read-only specialty view of the existing directory is in scope; managing   veterinarians or specialties stays out of scope as before (non-goal NG-2   is unchanged). - The page is reachable by its URL alone: no navigation entry and no link   from another page is part of this request. A visible entry point may come   as a follow-up request. Add a specialty directory page: - GET /specialties.html lists every specialty the clinic knows by its stored   name, each with the veterinarians holding it. - Each veterinarian is shown by full name: first name, then last name (for   example "Helen Leary"). - A veterinarian holding no specialty appears under no specialty; the page   lists specialties, not the full vet roster. - All specialties render on one page — no pagination. Cover the new behavior with tests. These are all the product decisions; no further product answer will come during the work. Where a choice still seems open, take the narrowest reading consistent with this request and record the open question rather than waiting. · (2 decisions) · (human)
- ◇ **prd-entry** Staff can see veterinarians by specialty · (generalist)
- ◈ **design-block** **minor** · (generalist)
- ◈ **design-block** **minor** · (generalist) · supersedes L3
- ▲ **build-pass** 07:34 · conventions-map, check-dependencies, check-format, lint, test, build, handoff-log, autofix-audit, contracts-sync
- ✎ **review generalist** · **changes_requested** · (2 findings) · ***◷ 1m***
  - [autofix] `SpecialtyDirectoryTest.java:46,61` docs/system-design.md:113 promises “Repository failures propagate through the standard error path.” Both directory tests open a functioning store. A controller that swallows a failed read and renders an empty directory would pass both. The sweep grep -rnF -e 'SpecialtyController' -e 'SpecialtyRepository' -e 'specialties.html' -- src/test found only the directory URL. Testing Principles § Edge Case and Boundary Testing requires proof of this documented reaction.
    - fix: Add a focused test of the directory request with a failing repository read and assert propagation of the failure. A handwritten persistence boundary double and standalone MockMvc can exercise this without changing production code.
  - [autofix] `WhenYouGroupVetsBySpecialtyTest.java:4` The assertion containsExactlyInAnyOrderEntriesOf ignores the order of map entries but compares List.of(surgeon, both) in sequence. Reordering those holders breaks the test despite preserving the specified grouping. docs/prd.md:193 says “No order is specified for specialties or their holders.” This is a Fragile Test under Testing Principles § Test Smells.
    - fix: Assert the exact key set and compare each group's members with containsExactlyInAnyOrder, preserving multiplicity and rejecting extra groups.
- ◈ **design-block** **minor** · (generalist) · supersedes L4
- ▲ **build-pass** 07:37 · conventions-map, check-dependencies, check-format, lint, test, build, handoff-log, autofix-audit, contracts-sync
- ✔ **review generalist** · **approved** · ***◷ 1m***

<details>
<summary>What the reviewers approved (from <code>handoff.jsonl</code>)</summary>

**generalist-reviewer**

- Owner decisions in intake line 1 match docs/prd.md:139 “No menu or other page links to it.” and the three bullets at 142–144. The read-only listing preserves NG-2. grep -rnF -e '/specialties.html' src/main returned only SpecialtyController.java:34 @GetMapping("/specialties.html") (text search, weaker than IDE resolution).
- Documents use the next veterinarian ID at docs/prd.md:137 \<a id="req-vet-003">\</a>, link the three new contracts in docs/system-design.md:104–106 to that anchor, and define the view at docs/ubiquitous-language.md:55 “A read-only list of the clinic’s specialties and the veterinarians who hold each one.” The display order question remains open.
- Code placement follows Architecture Principles § Logic Placement and Domain service. GroupVetsBySpecialty.java:31 static Map\<Integer, List\<Vet>> fromVets(Collection\<Vet> vets) handles cross-entity membership by stored ID. The JDK grouping collector fits the bounded, request-private workload in docs/system-design.md:131 “Unrecorded, treated as bounded”.
- The Repository and Web controller rows assign the complete catalog read to SpecialtyRepository.java:26 List\<Specialty> findAll() and orchestration to SpecialtyController.java:35 String showSpecialties(Model model). Thymeleaf renders the per-specialty lookup and full names as response presentation at specialtyList.html:17 th:each="vet : ${vetsBySpecialty[specialty.id]}". Imports keep these types within vet.
- Tests in coverage-map prove criteria 1–3 and edge 1 with real entities, H2, MockMvc and rendered output. conventions-map walked SpecialtyDirectoryTest 0 constructions and 1 literal line (storedNames), WhenYouGroupVetsBySpecialtyTest 2 constructions in named defaults and 0 literal lines. Test, check-format and lint passed. JaCoCo XML package LINE counters show vet 42/42, model 18/18 and owner 237/245.
- Security checks covered binding, query inputs, HTML escaping, output and credentials. SpecialtyController.java:35 String showSpecialties(Model model) binds only the model. specialtyList.html:15 th:text="${specialty.name}" and line 17 th:text="${vet.firstName + ' ' + vet.lastName}" escape stored data. The diff credential sweep matched message-bundle keys and Map.Entry::getKey. Gradle dependencies resolved Spring Boot 4.2.1 and Jackson Databind 3.1.9. NVD scan not run because scan-vulnerabilities is unbound. The recorded lockfile, checksum and demonstration access-control gaps remain baseline.

**generalist-reviewer**

- Round 2 resolves both line 7 findings. SpecialtyDirectoryTest.java:89 “assertThatThrownBy(() -> request.perform(get(DIRECTORY))).hasCause(failure);” checks propagation of the injected read failure through MVC. WhenYouGroupVetsBySpecialtyTest.java:40 “containsExactlyInAnyOrder(surgeon, both)” preserves exact membership and permits reordering as docs/prd.md:193 states “No order is specified for specialties or their holders.”
- Owner decisions on line 1 match the read-only, one-page listing of all specialties and their holders, leaving NG-2 intact. docs/prd.md:139 says “No menu or other page links to it.” The weaker text check grep -rnF -e '/specialties.html' src/main returned only SpecialtyController.java:34 @GetMapping("/specialties.html").
- Document checks traced docs/prd.md:137 \<a id="req-vet-003">\</a> from the three new Contracts links in docs/system-design.md, verified the requirement follows the withdrawn 002, and matched docs/ubiquitous-language.md:55 “A read-only list of the clinic’s specialties and the veterinarians who hold each one.” The empty list case specifies what appears for a specialty without holders.
- Architecture Principles § Logic Placement assigns cross-entity grouping to the Domain service. GroupVetsBySpecialty.java:31 “static Map\<Integer, List\<Vet>> fromVets(Collection\<Vet> vets)” groups memberships by stored ID, naturally skipping vets without specialties. Request-local JDK collectors fit docs/system-design.md:131 “Unrecorded, treated as bounded”.
- Architecture Principles § Repository assigns the catalog lookup to SpecialtyRepository.java:26 “List\<Specialty> findAll();”. VetRepository.java:46 “Collection\<Vet> findAll() throws DataAccessException;” supplies the roster. Both dependencies enter through the controller constructor in the vet package.
- The Web controller row assigns response selection to SpecialtyController.java:35 “String showSpecialties(Model model)”. The server-side rendering ADR and Contracts place presentation in specialtyList.html:17 “${vetsBySpecialty[specialty.id]}”, where each catalog row gets its holders with first name followed by last name.
- Read all coverage-map tests for criteria 1–3 and edge 1. Real entities prove exact groups, H2 and MockMvc prove full-name rendering, exclusion and the empty escaped Eye & Ear row. The failure test uses a handwritten repository double. conventions-map walked SpecialtyDirectoryTest 2 constructions (named failure and controller arguments), 1 literal line (storedNames), WhenYouGroupVetsBySpecialtyTest 2 constructions in named defaults, 0 literal lines. Test and check-format passed up to date, lint passed. JaCoCo XML package LINE counters show vet 42/42, model 18/18 and owner 237/245.
- Security review covered the public GET, binding, derived read-only query, errors, escaping and credential sweep. SpecialtyController.java:35 “String showSpecialties(Model model)” takes only the model. specialtyList.html:15 “th:text="${specialty.name}"” and line 17 “th:text="${vet.firstName + ' ' + vet.lastName}"” escape stored output. Credential matches were message-bundle keys, getKey and containsOnlyKeys. Gradle dependencies resolved Spring Boot 4.2.1 and Jackson Databind 3.1.9. NVD scan not run because scan-vulnerabilities is unbound. The demonstration access controls and missing lockfile and checksum checks remain standing gaps.

</details>

## Where the time went

Seconds per agent role, in the order the roles first started. **Model** is the time from the latest input before each response to that response. Roles run beside one another and a parent waits for its agents, so the columns add up to more than the run's elapsed time.

| agent | sessions | requests | model | build and test | handoff | other tools | waiting | output tokens | timed | reasoning | median | 90% | histogram<br>0.35 to 256 s<br>`··1······10····100·`<br>`··│······│······│··` | failed requests | failed tool calls |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---|---:|---:|
| `(parent)` | 1 | 69 | 4m 32s | 4m 51s | 0.2s | 11s | 2m 37s | 9,572 | 100% | 8% | 2.7s | 8.1s | `···▂▇█▆▃▃▂▂▂·······` | — | — |
| `generalist-reviewer` | 2 | 35 | 2m 26s | 0.0s | 0.7s | 4.0s | 13s | 5,372 | 100% | 2% | 3.0s | 7.3s | `···▂█▆▇▆▃▂·▃·······` | — | — |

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

- harness `v0.8.2` (tag) on the copy channel, for Codex CLI; time limit 120 min
- model requested `gpt-6.3-astra`; models used: gpt-6.3-astra
- SUT `woditschka/spring-petclinic` at `b5f05167336b` (branch `agent-team`)
- task fingerprint `c114e52759a0883a` · `codex-cli 0.180.0`

Generated by `evals/summarize.py` from this folder's records — regenerate rather than edit.
