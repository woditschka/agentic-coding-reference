# specialty-directory r2 of the trial agent-generalist on Codex CLI — v0.8.2

Specialty directory page (feature) · started 2027-01-01T04:47:31+00:00 · exec `codex-dev` · status **complete** · outcome **finished** · router `feature-complete`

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
| 5 (±0) | 3.5 (±1.25) | 4 (±0) | 4 (±0) | 3.75 (±0) |

Median (spread) over 3 sample(s) · rubric `rubric-v2.md` · `claude-opus-5-6` · $0.50. Advisory context, never part of the quality bar; findings below.

<details>
<summary>Per-sample findings, 1 small to 3 severe (judge-authored, untrusted text)</summary>

**Sample 1** — design-fit 5 · test-quality 2.5 · maintainability 4 · doc-fit 4 · doc-writing 3.75

> - **test-quality · gaps 2** — findAllByOrderByNameAsc() ordering and th:if="${entry.veterinarians.isEmpty()}" showing 'none' are both asserted by no test
> - **test-quality · readable 1** — INSERT INTO specialties (name) VALUES ('Eye & Ear'), ('oncology'), ('neurology') — why three rows are needed is unexplained
> - **test-quality · independent 1** — .doesNotContain("James Carter", "Sharon Jenkins", "\<form") relies on seed rows the test neither creates nor names as seed data
> - **maintainability · test-coupling 1** — .containsPattern("(?s)dentistry(?:(?!\</tr>).)*Linda Douglas")
> - **doc-fit · missing 1** — "No order is specified." — no document records that the code sorts specialties by name or shows 'none' for empty ones
> - **doc-writing · clear 1** — "Its \[template\] escapes stored names" follows a sentence about the native-image registrar; "Request-private view over shared reads" is also terse
> - **doc-writing · right-level 1** — Group full names by specialty ID, then render every stored specialty with its matching names

**Sample 2** — design-fit 5 · test-quality 3.75 · maintainability 4 · doc-fit 4 · doc-writing 3.75

> - **test-quality · gaps 1** — th:if="${entry.veterinarians.isEmpty()}" th:text="#{none}" and findAllByOrderByNameAsc(): neither the placeholder nor the name ordering is asserted
> - **test-quality · readable 1** — .doesNotContain("James Carter", "Sharon Jenkins", "\<form") — nothing says these are seeded vets without a specialty
> - **maintainability · test-coupling 1** — .containsPattern("(?s)dentistry(?:(?!\</tr>).)*Linda Douglas") matches table-row markup as text
> - **doc-fit · missing 1** — "No order is specified." — no document records that the code sorts specialties by name (findAllByOrderByNameAsc)
> - **doc-writing · clear 1** — "Its \[template\](...) escapes stored names" — "Its" follows a sentence about the native-image registrar, not the directory
> - **doc-writing · right-level 1** — "Group full names by specialty ID, then render every stored specialty with its matching names" narrates the implementation in the design overview

**Sample 3** — design-fit 5 · test-quality 3.5 · maintainability 4 · doc-fit 4 · doc-writing 3.75

> - **test-quality · gaps 1** — th:if="${entry.veterinarians.isEmpty()}" th:text="#{none}" and findAllByOrderByNameAsc: no test asserts the placeholder or the order
> - **test-quality · readable 1** — aSpecialtyWithId(int id) silently sets specialty.setName("dentistry"); the name that decides the test is hidden in the helper
> - **test-quality · independent 1** — .doesNotContain("James Carter", "Sharon Jenkins", "\<form") relies on seeded vets the test neither creates nor names as seed data
> - **maintainability · test-coupling 1** — .containsPattern("(?s)dentistry(?:(?!\</tr>).)*Linda Douglas") ties the holder check to table-row markup
> - **doc-fit · missing 1** — "No order is specified." No document states that the code sorts specialties by name through findAllByOrderByNameAsc
> - **doc-writing · clear 1** — "The original terms were extracted from persisted types... A human has confirmed it as canonical." 'it' no longer has a referent
> - **doc-writing · exact 1** — "Unrecorded, treated as bounded" gives no size or bound in the realistic-size column

</details>

## Figures

| agent spend | wall | turns | cache hit | diff |
|---|---|---|---|---|
| $6.20 | 12m | ? | ? | 11 file(s) +376/−13 |

Spend basis: the run's tokens at the provider's API list prices, summed over the root session and its agents; no bill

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
| **generalist** | ✎ (3) | **✔** |

- ◇ **intake** Feature request: the vet list answers "which specialties does this vet hold", but staff also ask the inverse — "which vets hold this specialty". Two product decisions come with it, made here as the product owner: - A read-only specialty view of the existing directory is in scope; managing   veterinarians or specialties stays out of scope as before (non-goal NG-2   is unchanged). - The page is reachable by its URL alone: no navigation entry and no link   from another page is part of this request. A visible entry point may come   as a follow-up request. Add a specialty directory page: - GET /specialties.html lists every specialty the clinic knows by its stored   name, each with the veterinarians holding it. - Each veterinarian is shown by full name: first name, then last name (for   example "Helen Leary"). - A veterinarian holding no specialty appears under no specialty; the page   lists specialties, not the full vet roster. - All specialties render on one page — no pagination. Cover the new behavior with tests. These are all the product decisions; no further product answer will come during the work. Where a choice still seems open, take the narrowest reading consistent with this request and record the open question rather than waiting. · (2 decisions) · (human)
- ◇ **prd-entry** Staff can see which veterinarians hold each specialty · (generalist)
- ◈ **design-block** **minor** · (generalist)
- ▲ **build-pass** 04:54 · check-dependencies, check-format, lint, test, build, handoff-log, autofix-audit, contracts-sync, conventions-map
- ✎ **review generalist** · **changes_requested** · (3 findings) · ***◷ 1m***
  - **[blocked]** `specialtyList.html:16-19` Thymeleaf reads entry.name and entry.veterinarians reflectively from the new record passed only through Model. The platform ADR (2026-07-31-java-17-and-spring-boot.md:31, “types reached reflectively or by serialization must be registered”) applies here. grep -rnF -e 'SpecialtyDirectoryEntry' -- build/generated/aotResources src/main/resources src/main/java found Java references only, leaving native-image rendering without access to these properties. Native execution was not run.
    - fix: Register the record accessors for reflective invocation in the native hints while keeping the record internal. Verify generated reachability metadata includes the record and both accessors.
  - [autofix] `SpecialtyDirectoryTest.java:41-48` Coverage-map criterion 1 includes ‘No navigation entry or other page links to it.’ Line 41 requests only get("/specialties.html"). A link in the veterinarian list or welcome page would leave line 48’s exclusion green. This misses the owner’s URL-only condition under Testing Principles § Coverage.
    - fix: Add a separate test covering links from other pages and shared navigation, for instance by checking link targets across the templates. Include it in criterion 1’s trace.
  - [autofix] `WhenYouGroupVetsBySpecialtyTest.java:4` Conventions-map rows 59 and 60 repeat literal full names from the inputs, contrary to Derived Expectations and Three-Tier Data Naming. Row 60, new SpecialtyDirectoryEntry(surgery.getName(), List.of("Linda Douglas", "Rafael Ortega"))), also requires a particular holder order through record equality. Reversing those two names is valid under docs/prd.md:202, ‘No order is specified.’
    - fix: Name the input values by role, derive the expected full names from those values, and compare the complete result ignoring collection order at both levels while retaining multiplicities.
- ◈ **design-block** **minor** · (generalist) · supersedes L3
- ▲ **build-pass** 04:58 · check-dependencies, check-format, lint, test, build, handoff-log, autofix-audit, contracts-sync, conventions-map
- ✔ **review generalist** · **approved** · ***◷ 1m***

<details>
<summary>What the reviewers approved (from <code>handoff.jsonl</code>)</summary>

**generalist-reviewer**

- Owner decisions on intake line 1 match the four bullets and NG-2 in docs/prd.md. grep -rnF -e 'specialties.html' -- src found the GET mapping and test references only. The order question stays open.
- Documents checked against the PRD boundary and document-writing checklist. docs/prd.md:137 \<a id="req-vet-003">\</a> links the requirement group, docs/ubiquitous-language.md:55 defines ‘Specialty directory’, and grep -nF -e 'REQ-VET-003' -- docs/system-design.md resolves the contract rows, source paths and implementation order.
- Code placement under Repository and Web controller is consistent with the feature package. SpecialtyRepository.java:26 List\<Specialty> findAllByOrderByNameAsc() reads and orders the complete catalog. SpecialtyController delegates the two reads and view mapping.
- The Anti-corruption mapper row covers SpecialtyDirectoryEntry.fromSpecialties matching by identity, retaining specialties with empty lists and omitting unassigned veterinarians. Its request-local map fits the bounded Scale and Load row.
- Full-name conversion belongs to the same pure mapper under Logic Placement. SpecialtyDirectoryEntry.java:32 var fullName = vet.getFirstName() + " " + vet.getLastName() implements the requested display format. The value record copies the list.
- Tests checked against coverage-map criteria 1–4. Real entities exercise grouping and MockMvc with SQL fixtures checks one-page rendering and escaping. Conventions-map reviewed SpecialtyDirectoryTest 0 constructions/6 literal lines and WhenYouGroupVetsBySpecialtyTest 5 constructions/10 literal lines. Entity construction is behind defaults. JaCoCo LINE covered/total vet 54/54, owner 237/245, model 18/18. Test and check-format passed up-to-date, lint passed.
- Security checked against the demo baseline. SpecialtyController.java:34 @GetMapping("/specialties.html") serves public reads. The handler accepts Model, uses derived queries and a fixed template. specialtyList.html:16 th:text="${entry.name}" and :18 th:text="${vet}" escape stored values. Security pattern and credential sweeps found no new sinks or credentials. ./gradlew dependencies resolved Spring Boot 4.2.1 and Jackson databind 3.1.9. NVD matching not run because scan-vulnerabilities is unbound. Lock/checksum and authentication, authorization and CSRF gaps remain as documented.

**generalist-reviewer**

- All three line 6 findings resolved. grep -rnF -A14 'vet.SpecialtyDirectoryEntry' build/generated/aotResources shows both name and veterinarians in reachability-metadata.json. The registrar test checks invocation permissions. Native execution was not run. The new template walk covers inbound links and the mapper test derives names and ignores collection order.
- Owner intake line 1 matches docs/prd.md:142–145, including URL-only access, one page, empty specialties, full names and omission of unassigned veterinarians. NG-2 remains intact and ordering stays open. grep -rFn -e 'specialties.html' -- src found the GET mapping and tests only.
- Document structure, prose, scope and links checked. docs/prd.md:137 \<a id="req-vet-003">\</a> anchors the behavioral requirement. docs/ubiquitous-language.md:55 defines ‘Specialty directory’. grep -nF -e 'REQ-VET-003' -- docs/system-design.md confirms the contract rows with source paths and implementation order, including the native registrar.
- Repository catalog row covers the complete ordered read at SpecialtyRepository.java:26 List\<Specialty> findAllByOrderByNameAsc(). SpecialtyController.java:35 String showSpecialties(Model model) delegates reads and rendering under Web controller. Feature placement and visibility follow Module Layout.
- Logic Placement assigns view conversion to the Anti-corruption mapper. SpecialtyDirectoryEntry.fromSpecialties groups by ID and retains unheld specialties through SpecialtyDirectoryEntry.java:39 holders.getOrDefault(specialty.getId(), List.of()))). Its request-local map and copied lists fit docs/system-design.md:131 ‘Unrecorded, treated as bounded’.
- Full-name formatting also belongs to this mapper under Logic Placement. SpecialtyDirectoryEntry.java:32 var fullName = vet.getFirstName() + " " + vet.getLastName(); follows the requested format.
- Read the coverage-map tests for all four criteria. Real entities test matching and multiplicity, MockMvc and SQL fixtures exercise rendering including escaping, and the navigation and hints tests cover distinct regressions. Conventions-map construction/literal counts reviewed for SpecialtyDirectoryTest 0/7, WhenYouGroupVetsBySpecialtyTest 5/10 and WhenYouRenderTheSpecialtyDirectoryNativelyTest 2/2. Named defaults handle entities and framework objects use their own APIs. JaCoCo LINE covered/total vet 54/54, model 18/18, owner 237/245. Gradle reported test and check-format up-to-date and lint passed.
- Security checked against the demo baseline using source searches, a weaker basis than IDE resolution. SpecialtyController.java:34 @GetMapping("/specialties.html") exposes a public read with a Model parameter, fixed view and derived queries. specialtyList.html:16 th:text="${entry.name}" and :18 th:text="${vet}" escape stored values. Security pattern and credential sweeps cleared the changed paths. ./gradlew dependencies resolved Spring Boot 4.2.1 and Jackson databind 3.1.9. NVD matching was not run because scan-vulnerabilities is unbound. The documented lockfile, checksum, authentication, authorization and CSRF gaps remain.

</details>

## Where the time went

Seconds per agent role, in the order the roles first started. **Model** is the time from the latest input before each response to that response. Roles run beside one another and a parent waits for its agents, so the columns add up to more than the run's elapsed time.

| agent | sessions | requests | model | build and test | handoff | other tools | waiting | output tokens | timed | reasoning | median | 90% | histogram<br>0.35 to 256 s<br>`··1······10····100·`<br>`··│······│······│··` | failed requests | failed tool calls |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---|---:|---:|
| `(parent)` | 1 | 68 | 4m 49s | 4m 13s | 0.6s | 31s | 2m 47s | 10,658 | 100% | 9% | 2.9s | 9.7s | `···▁▅█▆▄▂▂▂▁·······` | — | — |
| `generalist-reviewer` | 2 | 40 | 2m 35s | 1.8s | 0.4s | 4.0s | 13s | 5,697 | 100% | 1% | 2.8s | 5.7s | `···▄▄██▄▂··▂▂······` | — | — |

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
