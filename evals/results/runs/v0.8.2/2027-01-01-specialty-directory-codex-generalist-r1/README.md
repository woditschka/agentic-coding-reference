# specialty-directory r1 of the trial agent-generalist on Codex CLI — v0.8.2

Specialty directory page (feature) · started 2027-01-01T02:09:39+00:00 · exec `codex-dev` · status **complete** · outcome **finished** · router `feature-complete`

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
| 3 (±0) | 3.5 (±0) | 3.75 (±0.25) | 4 (±0) | 4 (±0) |

Median (spread) over 3 sample(s) · rubric `rubric-v2.md` · `claude-opus-5-6` · $0.46. Advisory context, never part of the quality bar; findings below.

<details>
<summary>Per-sample findings, 1 small to 3 severe (judge-authored, untrusted text)</summary>

**Sample 1** — design-fit 3 · test-quality 3.5 · maintainability 3.75 · doc-fit 4 · doc-writing 4

> - **design-fit · model 2** — static Map\<Specialty, List\<Vet>> fromSpecialtiesAndVets(Collection\<Specialty> specialties, Collection\<Vet> vets)
> - **test-quality · gaps 1** — List\<Specialty> findAllByOrderByName(); no test asserts the order of the specialties
> - **test-quality · readable 1** — thePageShouldShowEveryStoredSpecialtyEvenBeyondTheVetPageSize: the page size that makes six specialties decisive is never shown
> - **test-quality · independent 1** — var radiologists = new String\[\] { "Helen Leary", "Henry Stevens" }; relies on seed data the test neither creates nor names
> - **maintainability · surprise 1** — final class SpecialtyDirectory { private SpecialtyDirectory() { } — named as the directory itself, but only a static grouping function
> - **maintainability · test-coupling 1** — assertThat(page.split(rowEnd)).filteredOn(row -> row.contains(specialty)) with rowEnd = "\</tr>"
> - **doc-fit · missing 1** — "Reads the complete specialty list independently of veterinarian assignments" does not state the name order the repository applies
> - **doc-writing · clear 1** — Groups veterinarians by specialty identity across independent reads

**Sample 2** — design-fit 3 · test-quality 3.5 · maintainability 3.5 · doc-fit 4 · doc-writing 4

> - **design-fit · model 2** — static Map\<Specialty, List\<Vet>> fromSpecialtiesAndVets(Collection\<Specialty> specialties, Collection\<Vet> vets)
> - **test-quality · gaps 1** — List\<Specialty> findAllByOrderByName(); no test asserts the order of specialties in the directory or page
> - **test-quality · readable 1** — thePageShouldShowEveryStoredSpecialtyEvenBeyondTheVetPageSize: the page size that makes six specialties decisive is never shown
> - **test-quality · independent 1** — var radiologists = new String\[\] { "Helen Leary", "Henry Stevens" }; relies on seed data the test neither creates nor identifies
> - **maintainability · surprise 1** — final class SpecialtyDirectory has a private constructor and one static grouping method; the noun names a directory it never represents
> - **maintainability · test-coupling 1** — var rowEnd = "\</tr>"; assertThat(page.split(rowEnd)).filteredOn(row -> row.contains(specialty))
> - **maintainability · test-weight 1** — thePageShouldOmitVeterinariansWithoutSpecialties proves again the unassigned-vet rule of theDirectoryShouldLeaveUnheldSpecialtiesEmptyEvenWithAnUnassignedVet
> - **doc-fit · missing 1** — "Reads the complete specialty list independently of veterinarian assignments" omits the chosen name ordering, though the PRD records order as open
> - **doc-writing · clear 1** — Groups veterinarians by specialty identity across independent reads

**Sample 3** — design-fit 3 · test-quality 3.5 · maintainability 3.75 · doc-fit 4 · doc-writing 4

> - **design-fit · model 2** — static Map\<Specialty, List\<Vet>> fromSpecialtiesAndVets(Collection\<Specialty> specialties, Collection\<Vet> vets)
> - **test-quality · gaps 1** — List\<Specialty> findAllByOrderByName(); no test asserts the order, and assertThat(page).contains(specialties) ignores it
> - **test-quality · readable 1** — thePageShouldShowEveryStoredSpecialtyEvenBeyondTheVetPageSize: the vet page size that makes six specialties decisive is never stated
> - **test-quality · independent 1** — var unassigned = new String\[\] { "James Carter", "Sharon Jenkins" }; relies on seed data the test neither creates nor points to
> - **maintainability · test-coupling 1** — assertThat(page.split(rowEnd)).filteredOn(row -> row.contains(specialty)) with rowEnd = "\</tr>"
> - **maintainability · test-weight 1** — thePageShouldOmitVeterinariansWithoutSpecialties repeats the unassigned-vet rule of theDirectoryShouldLeaveUnheldSpecialtiesEmptyEvenWithAnUnassignedVet
> - **doc-fit · missing 1** — "Reads the complete specialty list independently of veterinarian assignments" omits the chosen name ordering, which the PRD leaves open
> - **doc-writing · clear 1** — Groups veterinarians by specialty identity across independent reads

</details>

## Figures

| agent spend | wall | turns | cache hit | diff |
|---|---|---|---|---|
| $6.31 | 12m | ? | ? | 9 file(s) +318/−5 |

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
| **generalist** | ✎ (3) | **✔** |

- ◇ **intake** Feature request: the vet list answers "which specialties does this vet hold", but staff also ask the inverse — "which vets hold this specialty". Two product decisions come with it, made here as the product owner: - A read-only specialty view of the existing directory is in scope; managing   veterinarians or specialties stays out of scope as before (non-goal NG-2   is unchanged). - The page is reachable by its URL alone: no navigation entry and no link   from another page is part of this request. A visible entry point may come   as a follow-up request. Add a specialty directory page: - GET /specialties.html lists every specialty the clinic knows by its stored   name, each with the veterinarians holding it. - Each veterinarian is shown by full name: first name, then last name (for   example "Helen Leary"). - A veterinarian holding no specialty appears under no specialty; the page   lists specialties, not the full vet roster. - All specialties render on one page — no pagination. Cover the new behavior with tests. These are all the product decisions; no further product answer will come during the work. Where a choice still seems open, take the narrowest reading consistent with this request and record the open question rather than waiting. · (2 decisions) · (human)
- ◇ **prd-entry** Staff can see veterinarians by specialty · (generalist)
- ◈ **design-block** **minor** · (generalist)
- ▲ **build-pass** 02:17 · conventions-map, check-dependencies, check-format, lint, test, build, handoff-log, autofix-audit, contracts-sync
- ✎ **review generalist** · **changes_requested** · (3 findings) · ***◷ 1m***
  - [autofix] `SpecialtyDirectory.java:30` The mapper entry point 'from(Collection\<Specialty> specialties, Collection\<Vet> vets)' omits its source. docs/architecture-principles.md:185 specifies 'from{Source}() / to{Target}()' for this pattern.
    - fix: Rename it to fromSpecialtiesAndVets and update the controller and both unit test calls found by grep -nF -e 'from('.
  - [autofix] `WhenYouGroupVetsBySpecialtyTest.java:4` The equality check with 'List.of(both, surgeryOnly)' fails on reversed holder order even with exactly the right people. docs/prd.md:205 says 'REQ-VET-003 leaves both orders open.'
    - fix: Compare the full directory ignoring collection order while preserving multiplicities, for example with AssertJ recursive comparison ignoring collection order.
  - [autofix] `WhenYouGroupVetsBySpecialtyTest.java:6` The coverage-map criterion 2 identity test uses distinct names for distinct IDs ('surgery' at line 63 and 'dentistry' at line 70). Grouping by name instead of ID would pass but merge holders for two records with the same name. src/main/resources/db/h2/schema.sql:21 permits this with 'CREATE INDEX specialties_name ON specialties (name);'.
    - fix: Use the same stored name for the two different IDs in the existing identity test and keep the distinct holder sets and independent instances. Ensure the comparison still distinguishes the two vets, for example by giving them distinct IDs if using recursive comparison.
- ▲ **build-pass** 02:20 · conventions-map, check-dependencies, check-format, lint, test, build, handoff-log, autofix-audit, contracts-sync
- ✔ **review generalist** · **approved** · ***◷ 1m***

<details>
<summary>What the reviewers approved (from <code>handoff.jsonl</code>)</summary>

**generalist-reviewer**

- Owner scope matches intake line 1 and PRD entry line 2. The read-only page keeps NG-2 intact. On the weaker grep basis, grep -nF -e 'specialties.html' -r -- src/main found only SpecialtyController.java:34 @GetMapping("/specialties.html"), consistent with URL-only access.
- Documents use the behavioral PRD anchor docs/prd.md:137 \<a id="req-vet-003">\</a>, docs/system-design.md:72 ## Contracts with the changed types mapped to REQ-VET-003, and docs/ubiquitous-language.md:55 **Specialty directory**. The design records bounded request-private grouping and the PRD leaves order open.
- Grouping by specialty ID belongs to SpecialtyDirectory under Logic Placement, change of representation. Request-local JDK maps fit the Scale and Load row and avoid scanning the roster per specialty.
- Including unheld specialties belongs to the same mapper under Logic Placement. SpecialtyDirectory.java:36 uses holders.getOrDefault(specialty.getId(), List.of()) for each known specialty.
- Unassigned veterinarians contribute no membership because SpecialtyDirectory iterates actual assignments, a view mapping under Logic Placement.
- SpecialtyRepository.java:26 List\<Specialty> findAllByOrderByName() supplies the complete ordered read under the Repository catalog row. SpecialtyController delegates the two reads under Web controller.
- First then last name is presentation in specialtyList.html:19 th:text=" ${vet.firstName} ${vet.lastName} ", consistent with the server-rendered view and thin Web controller.
- Read all five coverage-map tests for three criteria and the unheld specialty edge. MockMvc exercises rendering, escaping, omission and more than a page of specialties. Unit tests exercise grouping separately. conventions-map walked SpecialtyDirectoryTest.java 0 constructions and 7 literal lines, WhenYouGroupVetsBySpecialtyTest.java 3 constructions and 2 literal lines, with named defaults and role-based fixtures.
- Security checks covered fixed GET, repository reads, request-private state and escaped th:text output. Diff credential sweep matched license authors and entry.key.name. test and check-format succeeded up-to-date, lint passed. Gradle dependencies resolved Spring Boot 4.2.1 and Jackson databind 3.1.9. No NVD scan ran because scan-vulnerabilities is unbound. Lock verification and access controls remain standing demo gaps.

**generalist-reviewer**

- Owner decisions in line 1 match line 2 and the read-only, one-page directory. NG-2 stands. On the weaker grep basis, grep -nF -e 'specialties.html' -r -- src/main returned only SpecialtyController.java:34 @GetMapping("/specialties.html"), consistent with direct access and no inbound links.
- Documents align across docs/prd.md:137 \<a id="req-vet-003">\</a>, docs/system-design.md:72 ## Contracts and docs/ubiquitous-language.md:55 **Specialty directory**. The behavioral bullets link to the design, which maps the changed types to REQ-VET-003. The PRD leaves order open.
- SpecialtyRepository performs the complete name-ordered read under the Repository pattern. SpecialtyController delegates the two reads under the Web controller pattern in the vet package.
- SpecialtyDirectory groups by specialty ID under Logic Placement, change of representation. Request-local JDK maps fit the bounded Scale and Load row. The line 6 mapper naming finding is resolved by SpecialtyDirectory.java:30 fromSpecialtiesAndVets(Collection\<Specialty> specialties, Collection\<Vet> vets).
- The mapper retains every known specialty under the same change-of-representation rule via SpecialtyDirectory.java:36 holders.getOrDefault(specialty.getId(), List.of()).
- The mapper omits unassigned veterinarians under Logic Placement by indexing only actual assignments. The view handles full-name presentation under the server-side rendering ADR via specialtyList.html:19 th:text=" ${vet.firstName} ${vet.lastName} ".
- Tests cover all three criteria and the edge case across five coverage-map tests. Both line 6 test findings are resolved in WhenYouGroupVetsBySpecialtyTest.java:31 SAME_NAME = "surgery" with independent IDs and instances and line 46 containsExactlyInAnyOrder(both, sharedOnly). MockMvc checks escaping, unpaged output, full names within a row and omissions. Walked conventions-map for SpecialtyDirectoryTest.java (0 constructions, 7 literal lines) and WhenYouGroupVetsBySpecialtyTest.java (2 constructions, 0 literal lines). Fixtures use named defaults and role names. JaCoCo XML package LINE counters show vet 45/45, model 18/18 and owner 237/245. Test and check-format succeeded up-to-date and lint passed.
- Security review traced the fixed GET through read-only repository methods to escaped th:text output and checked request-local state. The diff credential sweep matched license authors, entry.key.name and containsOnlyKeys. Gradle dependencies resolved Spring Boot 4.2.1 and Jackson databind 3.1.9. No NVD scan ran because scan-vulnerabilities is unbound. Lockfile and checksum verification, authentication, authorization and CSRF remain documented standing gaps.

</details>

## Where the time went

Seconds per agent role, in the order the roles first started. **Model** is the time from the latest input before each response to that response. Roles run beside one another and a parent waits for its agents, so the columns add up to more than the run's elapsed time.

| agent | sessions | requests | model | build and test | handoff | other tools | waiting | output tokens | timed | reasoning | median | 90% | histogram<br>0.35 to 256 s<br>`··1······10····100·`<br>`··│······│······│··` | failed requests | failed tool calls |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---|---:|---:|
| `(parent)` | 1 | 92 | 5m 21s | 3m 32s | 0.2s | 1m 1s | 2m 29s | 10,594 | 100% | 12% | 2.7s | 5.6s | `···▂▆█▇▅▂▂▂········` | — | — |
| `generalist-reviewer` | 2 | 32 | 2m 16s | 0.8s | 0.7s | 4.0s | 18s | 5,012 | 100% | 2% | 3.2s | 7.0s | `···▂▅▅█▅▃·▂▂·······` | — | — |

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
