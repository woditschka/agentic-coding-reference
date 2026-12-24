# specialty-directory r2 on Codex CLI — v0.6.5

Specialty directory page (feature) · started 2026-12-15T03:13:06+00:00 · exec `codex-dev` · status **complete** · outcome **finished** · router `feature-complete` · last decision `feature-complete`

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
| 5 (±0) | 2.75 (±1) | 3.75 (±0) | 4 (±0) | 4 (±0.25) |

Median (spread) over 3 sample(s) · rubric `rubric-v2.md` · `claude-opus-5-6` · $0.44. Advisory context, never part of the quality bar; findings below.

<details>
<summary>Per-sample findings, 1 small to 3 severe (judge-authored, untrusted text)</summary>

**Sample 1** — design-fit 5 · test-quality 2.75 · maintainability 3.75 · doc-fit 4 · doc-writing 4

> - **test-quality · gaps 2** — \<span th:if="${entry.vetNames.isEmpty()}" th:text="#{none}">\</span> : no test checks either side; inverting it passes
> - **test-quality · readable 1** — var surgery = aSpecialty(); the helper silently returns radiology, which the test then overwrites
> - **maintainability · surprise 1** — static List\<Entry> fromSpecialties(Collection\<Specialty> specialties, Collection\<Vet> vets): name omits the vets, and SpecialtyDirectory is a mapper, not the directory
> - **maintainability · test-coupling 1** — Pattern.compile("\<tr>\\s*\<th scope=\"row\">(?\<specialty>\[^\<\]*)\</th>") and html.split(endOfRow)
> - **doc-fit · missing 1** — "one page lists every specialty by its stored name": the order of specialties and names is neither stated nor recorded as an open question
> - **doc-writing · concise 1** — The table describes how data volume affects the work each request performs.

**Sample 2** — design-fit 5 · test-quality 3.75 · maintainability 3.75 · doc-fit 4 · doc-writing 3.75

> - **test-quality · gaps 1** — \<span th:if="${entry.vetNames.isEmpty()}" th:text="#{none}">\</span> — no test asserts the label for unheld or held specialties
> - **test-quality · readable 1** — var unheld = aSpecialty(); the expected RADIOLOGY name and id are hidden in a helper whose name does not say radiology
> - **maintainability · surprise 1** — final class SpecialtyDirectory { private SpecialtyDirectory() — named as the directory, but only a static mapper returning List\<Entry>; fromSpecialties also takes vets
> - **maintainability · test-coupling 1** — Pattern.compile("\<tr>\\s*\<th scope=\"row\">(?\<specialty>\[^\<\]*)\</th>") and html.split(endOfRow)
> - **doc-fit · missing 1** — "one page lists every specialty by its stored name" — the unspecified order of specialties and holders is neither stated nor recorded as an open question
> - **doc-writing · clear 1** — "Unrecorded, treated as bounded" under the undefined column headings "Size" and "Form"
> - **doc-writing · concise 1** — "The table describes how data volume affects the work each request performs."

**Sample 3** — design-fit 5 · test-quality 2.75 · maintainability 3.75 · doc-fit 4 · doc-writing 4

> - **test-quality · gaps 2** — th:if="${entry.vetNames.isEmpty()}" th:text="#{none}" has no assertion on either side; inverting it passes every test
> - **test-quality · readable 1** — unheldSpecialties = List.of("cardiology", "neurology", "Skin & Coat"): nothing explains that the count must exceed a page or that '&' tests escaping
> - **maintainability · surprise 1** — final class SpecialtyDirectory is a non-instantiable mapper, not a directory; fromSpecialties also takes the vets
> - **maintainability · test-coupling 1** — Pattern.compile("\<tr>\\s*\<th scope=\"row\">(?\<specialty>\[^\<\]*)\</th>") and html.split("\</tr>") match exact markup as text
> - **doc-fit · missing 1** — "still appears with no names under it" omits the displayed 'none' marker; the unspecified listing order is not recorded as an open question
> - **doc-writing · concise 1** — The table describes how data volume affects the work each request performs.

</details>

Replaced scores, on another scale (samples: `result.json`):

- `rubric-v1.md` · `claude-opus-5-5`: design-fit 4 · test-quality 4 · maintainability 4 · doc-fit 5

## Scope coverage

Tier B context, never part of the bar: this run's recorded diff against the triage in its ledger (README § Scope coverage).

- files outside `docs/`: 6; outside the triage: 0
- required test names carried whole: 0/0
- consultation requests recorded: 0

## Figures

| agent spend | wall | turns | cache hit | diff |
|---|---|---|---|---|
| $7.85 | 17m | ? | ? | 9 file(s) +382/−5 |

Spend basis: the run's tokens at the provider's API list prices, summed over the root session and its agents; no bill

## Change

Patch over 400 lines — too large to embed; see [`change.patch`](change.patch).

## Pipeline

### REQ-VET-003 — Staff can find veterinarians by specialty

2 review rounds · 2 build-passes · grade **SKIM**

| reviewer | R1 | R2 |
| --- | --- | --- |
| **code-quality** | **✔** | **✔** |
| **test** | ✎ (2) | **✔** |
| **security** | **✔** | · |
| **doc** | ✎ (1) | **✔** |

- ◇ **intake** Feature request: the vet list answers "which specialties does this vet hold", but staff also ask the inverse — "which vets hold this specialty". Two product decisions come with it, made here as the product owner: - A read-only specialty view of the existing directory is in scope; managing   veterinarians or specialties stays out of scope as before (non-goal NG-2   is unchanged). - The page is reachable by its URL alone: no navigation entry and no link   from another page is part of this request. A visible entry point may come   as a follow-up request. Add a specialty directory page: - GET /specialties.html lists every specialty the clinic knows by its stored   name, each with the veterinarians holding it. - Each veterinarian is shown by full name: first name, then last name (for   example "Helen Leary"). - A veterinarian holding no specialty appears under no specialty; the page   lists specialties, not the full vet roster. - All specialties render on one page — no pagination. Cover the new behavior with tests. These are all the product decisions; no further product answer will come during the work. Where a choice still seems open, take the narrowest reading consistent with this request and record the open question rather than waiting. · (2 decisions) · (human)
- • route-decision (route-engine)
- ◇ **prd-entry** Staff can find veterinarians by specialty · (prd-expert) · ***◷ 30s***
- • route-decision (route-engine)
- ◈ **design-block** **minor** · (design) · ***◷ 42s***
- • route-decision (route-engine)
- ◆ **implement** (implementer) · ***◷ 8m***
  - ▲ **build ✓ clean** · conventions-map · build · test · format · check · handoff-log · autofix-audit · contracts-sync
- • review-plan (review-plan-engine)
- • route-decision (route-engine)
- ✔ **review code-quality** · **approved** · ***◷ 36s***
- ✔ **review security** · **approved** · ***◷ 30s***
- ✎ **review doc** · **changes_requested** · (1 finding) · ***◷ 46s***
  - **[blocked]** `system-design.md:123` The new ‘## Scale and Load’ section opens immediately with the ‘| Path | Dominant operations | Size | Access pattern | Form |’ table. Add a short opening paragraph that explains the scope of the section and makes clear that bounded load is a design assumption rather than an enforced limit, per the document structure checklist.
- ✎ **review test** · **changes_requested** · (2 findings) · ***◷ 59s***
  - [autofix] `SpecialtyDirectoryTests.java:78` The expected Entry uses List.of(FULL_NAME, secondFullName). The surrounding containsExactlyInAnyOrder only ignores the order of directory entries. Reversing the holder order would fail this test even though docs/prd.md:143 specifies which veterinarians to show and the order of first and last names within each name. This is the only multi-element expected holder list in the unit suite.
    - fix: Compare holder names without regard to order, while keeping exact membership and cardinality for each specialty.
  - [autofix] `SpecialtyControllerTests.java:58` The page test checks specialty names anywhere in the response with assertThat(html).contains(seededSpecialties). Only radiology is required to be in a row at lines 61–64. A template that puts the other names outside directory rows could pass this test while breaking the directory's single-page listing. This is the only changed HTTP test that verifies directory rendering.
    - fix: Assert that the directory's row headings contain exactly the expected specialty names, independent of order. Keep the representative radiology holder assertion and verify the escaped specialty text in its row.
- • route-decision (route-engine)
- ↻ **fix design** ← doc · (1 finding)
- ◈ **design-block** **minor** · (design) · ***◷ 15s***
- • route-decision (route-engine)
- ↻ **implement** (implementer) ← test · (2 findings) · ***◷ 2m***
  - ▲ **build ✓ clean** · conventions-map · build · test · format · check · handoff-log · autofix-audit · contracts-sync
- • review-plan (review-plan-engine)
- • route-decision (route-engine)
- ✔ **review doc** · **approved** · ***◷ 22s***
- ✔ **review code-quality** · **approved** · ***◷ 46s***
- ✔ **review test** · **approved** · ***◷ 1m***
- • route-decision (route-engine)
- ◆ **grade SKIM** · add a read-only specialty directory
  - blast_radius — **skim** — Production changes are confined to the vet package and one new template. Existing routes, navigation and database schema stay unchanged.
  - semantic_surprise — **skim** — Every stored specialty gets a row. Matching by ID preserves groups across cached name differences and leaves vets without specialties out.
  - test_adequacy — **skim** — Four unit tests cover group membership and empty groups. The HTTP test checks all six row headings, escaped text and Helen Leary’s placement under radiology.
  - reviewer_hedging — **skim** — All four reviewers approved. The follow-up reviews verified the stronger assertions and the documented memory assumption, with no remaining findings.
  - scope_deviation — **skim** — The fix round changed only tests and design prose. The page remains URL-only, read-only and unpaginated.
  - why — A quick read of the grouping logic and template should suffice. The page reuses the existing vet roster and reads every specialty separately from that roster. The documented assumption is that the full directory fits in memory.
- • route-decision (route-engine)

<details>
<summary>What the reviewers approved (from <code>handoff.jsonl</code>)</summary>

**code-quality-reviewer**

- The rule to group all holders by stored specialty ID lives in the pure SpecialtyDirectory mapper as assigned by docs/system-design.md:106, 'Maps the specialty list and veterinarian roster to groups by specialty identity', and docs/architecture-principles.md:144, 'A change of representation: a view model, a filename composition'.
- The mapper owns the rule to format each holder as first name followed by last name, consistent with the 'A change of representation: a view model, a filename composition' row at docs/architecture-principles.md:144.
- The mapper retains every stored specialty, including those with no holders, by projecting each repository specialty and using an empty list for missing holders. This is the representation rule assigned to the mapper by docs/architecture-principles.md:144, 'A change of representation: a view model, a filename composition'.
- The one-page HTTP surface delegates data access and representation mapping, consistent with docs/architecture-principles.md:86, 'Adapts one HTTP surface to the domain'. The literal search for /specialties.html under src/main found only SpecialtyController.java:34, '@GetMapping("/specialties.html")'.
- The request-local ID index and per-specialty rendering match the bounded full-directory path at docs/system-design.md:127, 'Index holders by specialty identity in memory and render one group per stored specialty'.
- SpecialtyDirectory.Entry snapshots holder names with List.copyOf at construction, consistent with the Value object row in docs/architecture-principles.md, 'Immutable data defined by its attributes'.
- The review role's checkJavaFormat command reports that its task name is unavailable. AGENTS.md lists checkFormat, and the gating build-pass at ledger line 10 records 'format' among the passed checks. No formatting defect was identified in the diff.

**security-reviewer**

- The directory GET exposes only stored specialty names and holder names under the documented public demo baseline. Source grep of SpecialtyController shows a fixed view and no request binding. The repository exposes only a read-only query.
- The specialty and veterinarian names use escaped th:text expressions consistent with vetList.html. The HTTP test checks an escaped ampersand. Grouping uses request-local collections sized by the clinic roster with no request-controlled size input.
- The diff adds no secrets or dependencies. Gradle dependencies resolved Spring Boot 4.1.2 and Jackson Databind 3.1.7. No NVD match ran because Dependency-Check is unconfigured.

**doc-reviewer**

- The PRD adds the behavioral contract at docs/prd.md:137 ‘\<a id="req-vet-003">\</a>’ and links to the Contracts heading at docs/system-design.md:72 ‘## Contracts’.
- The Contracts rows for SpecialtyRepository, SpecialtyDirectory, and SpecialtyController name REQ-VET-003 at docs/system-design.md:105–107 and match the source, including SpecialtyController.java:37 ‘SpecialtyDirectory.fromSpecialties(this.specialties.findAll(), this.vets.findAll()));’.
- The stored-name requirement in docs/prd.md:142 ‘one page lists every specialty by its stored name’ matches SpecialtyDirectory.java:32 ‘.map(specialty -> new Entry(specialty.getName(), holders.getOrDefault(specialty.getId(), List.of())))’.

**test-reviewer**

- The conventions map reported 0 construction rows and 8 literal-bearing lines in SpecialtyControllerTests, and 2 construction rows and 8 literal-bearing lines in SpecialtyDirectoryTests. The two constructions are new Specialty() and new Vet() inside aSpecialty() and aVet(). The mapped literals have named roles.
- The coverage map points to SpecialtyDirectoryTests.java:83 (theDirectoryShouldKeepAnUnheldSpecialtyWithNoNames), :37 (theDirectoryShouldListAVetUnderEachSpecialtyTheyHold), and :92 (theDirectoryShouldExcludeVetsWithoutASpecialty). These tests assert complete entry values at the mapper seam assigned by docs/system-design.md:106. The MVC test uses the real repositories and rolled-back JDBC fixture inserts.
- ./gradlew test --info completed successfully. The JaCoCo XML package LINE counters show model 18/18, vet 54/54, and owner 237/245. The page test exercises HTML escaping with the stored value Skin & Coat.

**doc-reviewer**

- docs/system-design.md:125 opens Scale and Load with a short paragraph describing the section and distinguishing the in-memory design assumption from the absence of an enforced directory limit. This resolves the round 1 finding.
- docs/system-design.md:129 describes a complete directory read and an in-memory index by specialty identity, consistent with SpecialtyController.java:37 and SpecialtyDirectory.java:41. The paragraph and table leave type details to the source.
- The documentation fix leaves the acceptance criteria and Contracts link at docs/prd.md:137–150 intact. The test changes preserve the coverage names in the build-pass record.

**code-quality-reviewer**

- The fix delta between 095a332917f83b9ab82a88d86930d2f7d37a22df and 270fccd26b1b657870f84a0afcfee1c011b086fc changes docs/system-design.md and two vet test classes, so it adds or moves no production rule.
- SpecialtyControllerTests.java:65, '.containsExactlyInAnyOrderElementsOf(expectedHeadings)', checks the heading set against docs/prd.md:142, 'one page lists every specialty by its stored name'. SpecialtyDirectoryTests.java:78, '.ignoringCollectionOrder()', keeps holder membership independent of display order.
- docs/system-design.md:125, 'The design assumes the specialty directory fits in memory. The application enforces no limit on directory size.', clarifies the assumption for the bounded directory workload described at docs/system-design.md:129, 'Full directory per request'.
- The checkJavaFormat task did not resolve. The build-pass at ledger line 26 records the format check among the passing gate checks.

**test-reviewer**

- SpecialtyDirectoryTests.java:78 '.ignoringCollectionOrder()' applies to the whole directory and nested holder lists. The expected entries on lines 79–80 contain two radiology holders and one dentistry holder, so missing or extra names or incorrect group membership still fail while holder ordering is free.
- SpecialtyControllerTests.java:64–65 'assertThat(rowHeading.matcher(html).results().map(heading -> heading.group("specialty")).toList()).containsExactlyInAnyOrderElementsOf(expectedHeadings)' checks every specialty as a row heading. Lines 51–53 derive expected heading text with HtmlUtils::htmlEscape, including the ampersand in the stored name from line 45. The radiology row must occur once and contain Helen Leary on lines 67–73.
- The coverage map for build-pass line 26 lists three acceptance criteria and two edge cases. SpecialtyDirectoryTests exercises grouping, full names, unheld specialties, and exclusion of vets who hold no specialty at the mapper seam. SpecialtyControllerTests uses MockMvc and JdbcTemplate on lines 42–43 for the real MVC and persistence composition.
- The conventions map reported 0 constructions and 11 literal-bearing lines in SpecialtyControllerTests, plus 2 constructions and 8 literal-bearing lines in SpecialtyDirectoryTests. The two constructions remain behind aSpecialty() and aVet(). The changed HTML selectors identify the row and its named specialty group.
- Gradle test and jacocoTestReport succeeded. The JUnit result XML records 77 passing tests, 4 skipped, and zero failures or errors. JaCoCo reports 100.0% line coverage in vet and model, and 96.7% in owner. The MySQL and PostgreSQL test suites account for the four skips.

</details>

## Where the time went

Seconds per agent role, in the order the roles first started. **Model** is the time from the latest input before each response to that response. Roles run beside one another and a parent waits for its agents, so the columns add up to more than the run's elapsed time.

| agent | sessions | requests | model | build and test | handoff | other tools | waiting | output tokens | timed | reasoning | median | 90% | histogram<br>0.35 to 256 s<br>`··1······10····100·`<br>`··│······│······│··` | failed requests | failed tool calls |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---|---:|---:|
| `(parent)` | 1 | 61 | 3m 2s | 0.0s | 0.7s | 5.0s | 14m 14s | 3,831 | 100% | 0% | 2.7s | 3.9s | `····▄██▂·▁▁········` | — | — |
| `pipeline-coordinator` | 1 | 5 | 11s | 0.0s | 0.2s | 0.2s | 0.0s | 276 | 100% | 0% | — | — | `····██▅············` | — | — |
| `product-requirements-expert` | 1 | 7 | 37s | 0.0s | 0.4s | 0.3s | 0.0s | 1,170 | 100% | 2% | — | — | `······▃█▅··········` | — | — |
| `system-design-expert` | 2 | 13 | 1m 13s | 0.0s | 0.9s | 0.7s | 0.0s | 2,360 | 100% | 3% | 5.3s | 10s | `·····▅▅▆█▃▃········` | — | — |
| `feature-implementer` | 1 | 34 | 3m 0s | 2m 5s | 1.1s | 3m 9s | 0.0s | 5,752 | 100% | 10% | 4.0s | 11s | `····▂▅█▆▄▃▃········` | — | — |
| `code-quality-reviewer` | 2 | 15 | 1m 33s | 1.4s | 2.0s | 2.5s | 0.0s | 3,074 | 100% | 10% | 5.4s | 10s | `···▂·▂▄▇▄█·········` | — | — |
| `test-reviewer` | 2 | 23 | 2m 0s | 26s | 1.3s | 3.4s | 0.0s | 4,609 | 100% | 12% | 4.5s | 11s | `···▂▃▃▅█▃▃▃········` | — | — |
| `security-reviewer` | 1 | 6 | 26s | 8.7s | 0.4s | 1.2s | 0.0s | 884 | 100% | 3% | — | — | `····▃·▃█▃··········` | — | — |
| `doc-reviewer` | 2 | 16 | 1m 17s | 0.0s | 1.6s | 1.8s | 0.0s | 2,712 | 100% | 15% | 4.4s | 8.6s | `·····▆██▆▅·········` | — | — |
| `feature-implementer-routine` | 1 | 28 | 1m 31s | 1m 6s | 1.8s | 1.0s | 0.0s | 3,077 | 100% | 16% | 2.2s | 6.1s | `····█▆▃▂▂▂▂········` | — | — |
| `change-grader` | 1 | 5 | 26s | 0.0s | 0.2s | 1.0s | 0.0s | 849 | 100% | 2% | — | — | `······█·▃▃·········` | — | — |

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

- harness `v0.6.5` (tag) on the copy channel, for Codex CLI; time limit 60 min
- model requested `gpt-6.3-astra`; models used: gpt-6.2-sol · gpt-6.3-astra
- SUT `woditschka/spring-petclinic` at `783043a025ce` (branch `agent-team`)
- task fingerprint `dfad163fa162236e` · `codex-cli 0.177.4`

Generated by `evals/summarize.py` from this folder's records — regenerate rather than edit.
