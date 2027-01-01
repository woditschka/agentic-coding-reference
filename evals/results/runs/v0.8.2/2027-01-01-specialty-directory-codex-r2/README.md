# specialty-directory r2 on Codex CLI — v0.8.2

Specialty directory page (feature) · started 2027-01-01T04:25:43+00:00 · exec `codex-dev` · status **complete** · outcome **finished** · router `feature-complete` · last decision `feature-complete`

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
| reading depth (pipeline grade) | skim |

The pipeline grade estimates how much human review the change deserves before merge — advisory context from the harness's change grader (read from the ledger's `grader-verdict` record), never part of the bar.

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
| 3 (±1) | 3.5 (±1) | 3.75 (±1.25) | 4 (±0) | 3.75 (±0.25) |

Median (spread) over 3 sample(s) · rubric `rubric-v2.md` · `claude-opus-5-6` · $0.49. Advisory context, never part of the quality bar; findings below.

<details>
<summary>Per-sample findings, 1 small to 3 severe (judge-authored, untrusted text)</summary>

**Sample 1** — design-fit 3 · test-quality 2.75 · maintainability 3.75 · doc-fit 4 · doc-writing 4

> - **design-fit · model 2** — static Map\<Integer, List\<Vet>> fromVets(Collection\<Vet> vets); the template joins by id and treats a missing key (null) as no vets
> - **test-quality · gaps 2** — \<span th:if="${#lists.isEmpty(vets)}" th:text="#{none}">none\</span>: no test asserts what an unstaffed specialty shows
> - **test-quality · independent 1** — var vetWithoutSpecialty = "James Carter"; relies on seed data the test neither creates nor identifies as its source
> - **maintainability · test-coupling 1** — page.getContentAsString().split("\</tr>") and row.split("\<\[^>\]+>") tie the test to table markup
> - **maintainability · test-weight 1** — theDirectoryShouldOmitVetsWithoutASpecialty proves again at page level what theGroupsShouldOmitVetsWithoutASpecialty proves
> - **doc-fit · missing 1** — "This includes specialties no veterinarian holds." The "none" display is not stated, and the unspecified specialty order is not recorded as an open question
> - **doc-writing · concise 1** — The \[specialty directory\](prd.md#req-vet-003) has an explicit requirement.

**Sample 2** — design-fit 3 · test-quality 3.5 · maintainability 2.5 · doc-fit 4 · doc-writing 3.75

> - **design-fit · model 2** — static Map\<Integer, List\<Vet>> fromVets(Collection\<Vet> vets); template reads vetsBySpecialty\[specialty.id\] and treats null as no holders
> - **test-quality · proof 1** — assertThat(page.getContentAsString()).doesNotContain(vetWithoutSpecialty); also passes if the name format changes or the seed vet is missing
> - **test-quality · gaps 1** — \<span th:if="${#lists.isEmpty(vets)}" th:text="#{none}">none\</span> has no test asserting it for an unstaffed specialty
> - **test-quality · readable 1** — INSERT INTO specialties (name) VALUES ('Cardiology'), ('Skin & Coat'), ('Oncology'): why three extra rows prove one page is unexplained
> - **maintainability · surprise 1** — SpecialtyDirectoryMapper.fromVets returns groups keyed by specialty id; neither class nor method name says it groups
> - **maintainability · test-coupling 2** — page.getContentAsString().split("\</tr>"); htmlTag = "\<\[^>\]+>"; "Skin &amp; Coat"; doesNotContain(pageLink, form)
> - **maintainability · test-weight 1** — theDirectoryShouldOmitVetsWithoutASpecialty proves again what theGroupsShouldOmitVetsWithoutASpecialty proves
> - **doc-fit · missing 1** — "This includes specialties no veterinarian holds." does not state the 'none' label shown, nor record the open display order
> - **doc-writing · clear 1** — The \[specialty directory\](prd.md#req-vet-003) has an explicit requirement.
> - **doc-writing · exact 1** — Unrecorded, treated as bounded

**Sample 3** — design-fit 4 · test-quality 3.75 · maintainability 3.75 · doc-fit 4 · doc-writing 3.75

> - **design-fit · model 1** — static Map\<Integer, List\<Vet>> fromVets(Collection\<Vet> vets); the template joins it by id, and a missing key means no holders
> - **test-quality · gaps 1** — \<span th:if="${#lists.isEmpty(vets)}" th:text="#{none}">none\</span> is never asserted for an unstaffed specialty
> - **test-quality · independent 1** — new String\[\] { RADIOLOGY, "Helen Leary", "Henry Stevens" } relies on seed data the test neither creates nor names
> - **maintainability · test-coupling 1** — page.getContentAsString().split("\</tr>") and var htmlTag = "\<\[^>\]+>" parse markup as text
> - **maintainability · test-weight 1** — theGroupsShouldOmitVetsWithoutASpecialty and theDirectoryShouldOmitVetsWithoutASpecialty prove the same rule at two levels
> - **doc-fit · missing 1** — "This includes specialties no veterinarian holds." The 'none' label and the undecided specialty order are not recorded
> - **doc-writing · concise 1** — The \[specialty directory\](prd.md#req-vet-003) has an explicit requirement.
> - **doc-writing · right-level 1** — The view reads the map for each specialty in the complete list.

</details>

## Scope coverage

Tier B context, never part of the bar: this run's recorded diff against the triage in its ledger (README § Scope coverage).

- files outside `docs/`: 6; outside the triage: 0
- required test names carried whole: 0/0
- consultation requests recorded: 0

## Figures

| agent spend | wall | turns | cache hit | diff |
|---|---|---|---|---|
| $9.07 | 20m | ? | ? | 8 file(s) +320/−11 |

Spend basis: the run's tokens at the provider's API list prices, summed over the root session and its agents; no bill

## Change

Patch over 400 lines — too large to embed; see [`change.patch`](change.patch).

## Pipeline

### REQ-VET-003 — Staff can see which veterinarians hold each specialty

2 review rounds · 2 build-passes · grade **SKIM**  
*ladder round 2 of 4*

| reviewer | R1 | R2 |
| --- | --- | --- |
| **code-quality** | **✔** | **✔** |
| **test** | ✎ (2) | **✔** |
| **security** | **✔** | · |
| **doc** | ✎ (2) | **✔** |

- ◇ **intake** Feature request: the vet list answers "which specialties does this vet hold", but staff also ask the inverse — "which vets hold this specialty". Two product decisions come with it, made here as the product owner: - A read-only specialty view of the existing directory is in scope; managing   veterinarians or specialties stays out of scope as before (non-goal NG-2   is unchanged). - The page is reachable by its URL alone: no navigation entry and no link   from another page is part of this request. A visible entry point may come   as a follow-up request. Add a specialty directory page: - GET /specialties.html lists every specialty the clinic knows by its stored   name, each with the veterinarians holding it. - Each veterinarian is shown by full name: first name, then last name (for   example "Helen Leary"). - A veterinarian holding no specialty appears under no specialty; the page   lists specialties, not the full vet roster. - All specialties render on one page — no pagination. Cover the new behavior with tests. These are all the product decisions; no further product answer will come during the work. Where a choice still seems open, take the narrowest reading consistent with this request and record the open question rather than waiting. · (2 decisions) · (human)
- ◇ **prd-entry** Staff can see which veterinarians hold each specialty · (prd-expert) · ***◷ 31s***
- ◈ **design-block** **minor** · (design) · ***◷ 48s***
- ◆ **implement** (implementer) · ***◷ 9m***
  - ▲ **build ✓ clean** · check-dependencies · check-format · lint · test · build · handoff-log · autofix-audit · contracts-sync · conventions-map
- • review-plan (review-plan-engine)
- ✔ **review code-quality** · **approved** · ***◷ 30s***
- ✔ **review security** · **approved** · ***◷ 25s***
- ✎ **review doc** · **changes_requested** · (2 findings) · ***◷ 36s***
  - [clarify] `system-design.md:8` The provenance block attributes every contract to the bootstrap survey and calls all referenced requirements provisional. The new specialty directory implements REQ-VET-003, which the PRD identifies as owner-confirmed. Scope those claims to survey-derived material while preserving the original provenance marks.
  - [clarify] `architecture-principles.md:188` The Naming footnote says the codebase contains no mappers of the kind described in the table. The Logic Placement section assigns view representation to that mapper category, and this slice introduces SpecialtyDirectoryMapper. Record proposed footnote wording as an open point for the absent owner, per the brief stewardship rule.
- ✎ **review test** · **changes_requested** · (2 findings) · ***◷ 46s***
  - **[blocked]** `SpecialtyDirectoryTest.java:57` Coverage-map criterion 2 requires every holder to appear under each matching specialty. The rendered check at lines 67–68 only asserts `.contains(radiologist)` and `.doesNotContain(otherSpecialist)`, so a view that truncates the radiology row to Helen Leary still passes despite dropping Henry Stevens.
    - fix: Strengthen the rendered test with a row containing multiple vets, asserting the full set of displayed names independent of order. Exercise the rendered row mapping while keeping the detailed grouping cases in the mapper unit test.
  - **[blocked]** `WhenYouGroupVetsBySpecialtyTest.java:4` Coverage-map criterion 3 relies on `assertThat(groups).isEmpty()` at line 51. A view that works with the mapped rows and also renders the full vet roster elsewhere still passes all the listed checks, including this mapper test.
    - fix: Add a rendered response assertion that a seeded vet with no specialty, such as James Carter, is absent. Include it in the criterion 3 coverage trace.
- ↻ **fix design** ← doc · (2 findings)
- ◈ **design-block** **minor** · (design) · ***◷ 21s***
- ↻ **implement** (implementer) ← test · (2 findings) · ***◷ 4m***
  - ▲ **build ✓ clean** · check-dependencies · check-format · lint · test · build · handoff-log · autofix-audit · contracts-sync · conventions-map
- • review-plan (review-plan-engine)
- ✔ **review code-quality** · **approved** · ***◷ 17s***
- ✔ **review doc** · **approved** · ***◷ 18s***
- ✔ **review test** · **approved** · ***◷ 31s***
- ◆ **grade SKIM** · add a read-only specialty directory
  - blast_radius — **skim** — The new controller, repository, mapper and template leave existing routes, shared navigation and database schema unchanged.
  - semantic_surprise — **skim** — The template iterates every stored specialty and looks up vets by specialty ID, preserving empty groups and omitting vets without memberships.
  - test_adequacy — **skim** — Rendered-page tests verify both radiologists, exclude James Carter and include unstaffed specialties. Mapper tests cover a vet with two specialties.
  - reviewer_hedging — **skim** — All four reviewers approved without outstanding findings. The cited assertions at SpecialtyDirectoryTest.java lines 66 and 75 confirm both requested coverage fixes.
  - scope_deviation — **skim** — The change adds one URL-only page. The review fixes strengthened tests and clarified documentation without expanding the feature.
  - why — A quick read of the controller and template should confirm the key choice. The complete specialty list drives the page, so specialties remain visible even when no vet holds them.
- • route blocked `feature-complete` · (route-engine)

<details>
<summary>What the reviewers approved (from <code>handoff.jsonl</code>)</summary>

**code-quality-reviewer**

- The inversion of veterinarian membership by persisted specialty ID lives in SpecialtyDirectoryMapper.fromVets, as assigned by the SpecialtyDirectoryMapper component row in docs/system-design.md and the view-representation row in docs/architecture-principles.md § Logic Placement.
- The specialty list and its request-local map fit the bounded, shared read-mostly directory in docs/system-design.md § Scale and Load. The mapper iterates membership once and the template does a lookup per specialty. The existing veterinarian read batches membership on a cache miss, as the SQL trace at build/test-results/test/TEST-org.springframework.samples.petclinic.PetClinicIntegrationTests.xml:8 shows with 'where s1_0.vet_id in (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)'.
- SpecialtyController sequences the two read calls and selects the view, as assigned by its component row in docs/system-design.md. The changed production surface matches the URL-only, read-only acceptance bullets for REQ-VET-003 and the management boundary in NG-2.
- Naming uses Vet and Specialty as defined in docs/ubiquitous-language.md. Consistency with existing controller and read-only repository style was checked by text search, a weaker basis without IDE resolution: VetController.java:36 'class VetController {' and VetRepository.java:44 '@Transactional(readOnly = true)'.
- scripts/agent-team/build-tool.sh check-format passed and the conventions map listed no added comments.

**security-reviewer**

- The public read-only directory documented in docs/system-design.md:107 ('Serves the public, read-only specialty directory') uses SpecialtyController.java:35 'String showSpecialties(Model model) {' with no request-bound entity and SpecialtyRepository.java:25 '@Transactional(readOnly = true)'.
- Thymeleaf escapes stored text at specialtyList.html:17 'th:text="${specialty.name}"' and specialtyList.html:19 'th:text=" ${vet.firstName} ${vet.lastName} "'.
- SpecialtyDirectoryMapper.java:30 'Map\<Integer, List\<Vet>> groups = new HashMap\<>();' keeps the grouping request-local.
- ./gradlew dependencies resolved Spring Boot 4.2.1 and Jackson Databind 3.1.9. No NVD match ran because scan-vulnerabilities has no stack binding.

**test-reviewer**

- The permitted test command succeeded with the Gradle test task up-to-date. The Gradle results show 77 passed, four skipped and no failures. The JaCoCo index totals show zero missed lines out of 43 in vet, eight out of 245 in owner, and zero out of 18 in model. All three clear the 80% line coverage tripwire.
- Walked conventions-map for SpecialtyDirectoryTest.java (zero constructions and eight literal-bearing lines) and WhenYouGroupVetsBySpecialtyTest.java (two constructions and two literal-bearing lines). Domain construction is confined to named defaults. Fixture values are grouped by their role or kept at their annotation binding.
- Unit tests drive the mapper with real entities. Integration tests drive Spring MVC and the Thymeleaf view through MockMvc against seeded H2 data. The view output check at SpecialtyDirectoryTest.java:76 includes the escaped value in  var unstaffed = new String[] { "Cardiology", "Skin &amp; Coat", "Oncology" }; .

**code-quality-reviewer**

- The fix delta changes the provenance in docs/system-design.md and the rendered assertions in SpecialtyDirectoryTest.java. It adds or moves no application rule, so the placement of specialty grouping remains covered by the SpecialtyDirectoryMapper row in docs/system-design.md § Contracts and the representation rule in architecture-principles.md § Logic Placement.
- SpecialtyDirectoryTest.java:66 uses containsExactlyInAnyOrder(radiologyRow) to verify the complete displayed group. The adjacent omission test asserts doesNotContain(vetWithoutSpecialty) against the full rendered page. Both checks exercise the existing read-only endpoint in the scope of REQ-VET-003.
- scripts/agent-team/build-tool.sh check-format passed. The conventions map reports no added comments.

**doc-reviewer**

- The provenance block at docs/system-design.md:8 retains the survey provenance and its original exceptions. The new statement at line 10 distinguishes survey-derived requirements from the owner-confirmed specialty directory and links to the requirement anchor at docs/prd.md:123.
- The design steward recorded proposed wording for the Naming footnote at docs/architecture-principles.md:188 as an open point for the brief owner in design-block line 23, satisfying the brief stewardship rule.

**test-reviewer**

- Coverage-map criterion 2 now checks the full rendered radiology row through containsExactlyInAnyOrder(radiologyRow) at SpecialtyDirectoryTest.java:66. The H2 fixture links Helen Leary and Henry Stevens to radiology. The mapper unit test keeps the shared-specialty and multiple-membership cases at the grouping seam.
- Coverage-map criterion 3 now links to SpecialtyDirectoryTest.java:70–75, which excludes James Carter from the entire HTTP response. The H2 seed has no membership for that veterinarian. The unit test separately checks that the mapper produces no group for a veterinarian with no specialty.
- The fix delta changes the tests for the existing route and the design provenance. The accepted coverage of unstaffed specialties, escaped specialty text, pagination and URL-only access still holds. The numbered veterinarian-directory edge cases concern the existing veterinarian view and machine-readable route.
- The MVC tests use MockMvc and persisted H2 data. The mapper tests use real entities. Conventions-map lists zero constructions and nine literal-bearing lines in SpecialtyDirectoryTest.java, and two constructions inside named defaults and two role-named literal-bearing lines in WhenYouGroupVetsBySpecialtyTest.java.
- The permitted test command succeeded with the Gradle test task up-to-date. Test results recorded 78 passes, four skips and zero failures or errors. JaCoCo reports 43 of 43 lines in vet, 237 of 245 in owner and 18 of 18 in model, above the 80 percent tripwire.

</details>

## Where the time went

Seconds per agent role, in the order the roles first started. **Model** is the time from the latest input before each response to that response. Roles run beside one another and a parent waits for its agents, so the columns add up to more than the run's elapsed time.

| agent | sessions | requests | model | build and test | handoff | other tools | waiting | output tokens | timed | reasoning | median | 90% | histogram<br>0.35 to 256 s<br>`··1······10····100·`<br>`··│······│······│··` | failed requests | failed tool calls |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---|---:|---:|
| `(parent)` | 1 | 74 | 2m 47s | 0.0s | 0.5s | 4.9s | 17m 32s | 4,658 | 100% | 1% | 2.0s | 2.9s | `···▃▇█▂··▁·········` | — | — |
| `pipeline-coordinator` | 1 | 5 | 10s | 0.0s | 0.2s | 0.4s | 0.0s | 275 | 100% | 0% | — | — | `···█·█▅············` | — | — |
| `product-requirements-expert` | 1 | 8 | 37s | 0.0s | 0.3s | 0.4s | 0.0s | 1,431 | 100% | 3% | — | — | `·····██·▃·▃········` | — | — |
| `system-design-expert` | 2 | 17 | 1m 21s | 0.0s | 0.8s | 0.9s | 0.0s | 2,999 | 100% | 4% | 3.6s | 12s | `·····▄█▃▃·▃········` | — | — |
| `feature-implementer` | 2 | 59 | 4m 10s | 5m 9s | 1.8s | 5m 33s | 21s | 8,980 | 100% | 10% | 3.3s | 7.7s | `····▅██▄▅▂▁▁·······` | — | — |
| `code-quality-reviewer` | 2 | 13 | 55s | 1.3s | 0.3s | 0.7s | 0.0s | 2,153 | 100% | 7% | 4.2s | 7.6s | `···▅·▅▅█▅▃·········` | — | — |
| `test-reviewer` | 2 | 17 | 1m 22s | 1.8s | 0.7s | 1.5s | 0.0s | 3,426 | 100% | 16% | 3.5s | 10s | `···▃·▃█·▄▃▂········` | — | — |
| `security-reviewer` | 1 | 8 | 30s | 0.9s | 0.2s | 1.3s | 0.0s | 931 | 100% | 2% | — | — | `····▃▃█·▅··········` | — | — |
| `doc-reviewer` | 2 | 17 | 1m 2s | 0.0s | 1.2s | 1.0s | 0.0s | 2,375 | 100% | 10% | 3.8s | 5.5s | `···▂▂▅▄█▂··········` | — | — |
| `change-grader` | 1 | 5 | 22s | 0.0s | 0.2s | 0.7s | 0.0s | 843 | 100% | 5% | — | — | `·····█··▆··········` | — | — |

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
- model requested `gpt-6.3-astra`; models used: gpt-6.2-sol · gpt-6.3-astra
- SUT `woditschka/spring-petclinic` at `b5f05167336b` (branch `agent-team`)
- task fingerprint `c114e52759a0883a` · `codex-cli 0.180.0`

Generated by `evals/summarize.py` from this folder's records — regenerate rather than edit.
