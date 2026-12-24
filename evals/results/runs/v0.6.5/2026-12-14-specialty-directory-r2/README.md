# specialty-directory r2 — v0.6.5

Specialty directory page (feature) · started 2026-12-14T22:56:30+00:00 · exec `claude-dev` · status **complete** · router `feature-complete`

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
| 4 (±0) | 3 (±1.5) | 3.75 (±0.25) | 3.75 (±0.25) | 3.75 (±0.5) |

Median (spread) over 3 sample(s) · rubric `rubric-v2.md` · `claude-opus-5-6` · $0.56. Advisory context, never part of the quality bar; findings below.

<details>
<summary>Per-sample findings, 1 small to 3 severe (judge-authored, untrusted text)</summary>

**Sample 1** — design-fit 4 · test-quality 3 · maintainability 3.75 · doc-fit 3.75 · doc-writing 4

> - **design-fit · boundaries 1** — public static SpecialtyDirectory of(Collection\<Specialty> specialties, Collection\<Vet> vets) — only the package-private controller calls it; no other module needs it
> - **test-quality · gaps 2** — InMemorySpecialtyRepository implements SpecialtyRepository — no test runs the real findAll() against stored data; defensive copies and absent edit links are also unproven
> - **maintainability · test-coupling 1** — FIND_OWNERS_NAV_LINK = "href=\"/owners/find\"" matches exact markup text of the shared navigation
> - **maintainability · test-weight 1** — theSpecialtyDirectoryShouldListEverySpecialtyWithItsHoldersOnOnePage proves grouping, full name and unheld specialty again, already covered in SpecialtyDirectoryTests
> - **doc-fit · contradiction 1** — "by last name, then first name, with identity breaking ties" versus Comparator.comparing(Vet::getLastName).thenComparing(Vet::getFirstName)
> - **doc-fit · noise 1** — "every specialty the clinic knows ... each with the veterinarians holding it" stands in the PRD paragraph, its Done-when list, and the glossary
> - **doc-writing · exact 1** — "presented in a stable order rather than an arbitrary one" names no order; "simplest readable form" is a judgment without a fact

**Sample 2** — design-fit 4 · test-quality 2.5 · maintainability 4 · doc-fit 3.5 · doc-writing 3.5

> - **design-fit · boundaries 1** — public record SpecialtyDirectory(List\<Entry> entries) — public with no caller named outside the vet package
> - **test-quality · proof 2** — theSpecialtyDirectoryShouldEscapeStoredNames scripts only the specialty name; unescaped veterinarian names would pass every test
> - **test-quality · gaps 1** — InMemorySpecialtyRepository implements SpecialtyRepository — no test reads specialties through the real repository
> - **test-quality · readable 1** — radiologyAsHeld.setId(radiology.getId()) — the identity-matching case is not stated in the test name or explained
> - **maintainability · test-coupling 1** — FIND_OWNERS_NAV_LINK = "href=\"/owners/find\"" and FORM_ELEMENT = "\<form" match markup as text
> - **doc-fit · missing 1** — "presented in a stable order rather than an arbitrary one" — the chosen order is not recorded as an open question, as the task asked
> - **doc-fit · contradiction 1** — "the veterinarians under each by last name, then first name, with identity breaking ties" versus comparator ending at thenComparing(Vet::getFirstName)
> - **doc-fit · noise 1** — "Each veterinarian is shown by full name, first name then last name" is repeated in the Done when list and the Entry Javadoc
> - **doc-writing · clear 1** — "by last name, then first name, with identity breaking ties" — unclear whether identity applies to specialties, veterinarians, or both
> - **doc-writing · concise 1** — "are presented in a stable order rather than an arbitrary one"
> - **doc-writing · exact 1** — "simplest readable form" — a judgment with nothing behind it

**Sample 3** — design-fit 4 · test-quality 4 · maintainability 3.75 · doc-fit 3.75 · doc-writing 3.75

> - **design-fit · boundaries 1** — public record SpecialtyDirectory(List\<Entry> entries) — public, with no caller outside the vet package named
> - **test-quality · gaps 1** — InMemorySpecialtyRepository implements SpecialtyRepository — no test runs the real SpecialtyRepository.findAll() against stored specialties
> - **maintainability · test-coupling 1** — FIND_OWNERS_NAV_LINK = "href=\"/owners/find\"" — navigation markup matched as raw text
> - **maintainability · test-weight 1** — new Entry(SURGERY, List.of()) in the controller test re-proves the unheld-specialty and full-name rules covered in SpecialtyDirectoryTests
> - **doc-fit · contradiction 1** — "the veterinarians under each by last name, then first name, with identity breaking ties" versus Comparator.comparing(Vet::getLastName).thenComparing(Vet::getFirstName)
> - **doc-fit · noise 1** — "It lists every specialty the clinic knows by its stored name, each with the veterinarians holding it" is restated in the first criterion, glossary and Javadoc
> - **doc-writing · concise 1** — "are presented in a stable order rather than an arbitrary one"
> - **doc-writing · exact 1** — "simplest readable form"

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
| $4.79 | 16m | 4 | 91% | 9 file(s) +662/−6 |

The change grader — optional support for the human merge decision, transcript-accounted like the Agents table:

| spend | wall | cache hit |
|---|---|---|
| $0.41 | 41s | 84% |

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
- ◇ **prd-entry** Staff can see which veterinarians hold each specialty · (prd-expert) · ***◷ 1m***
- • route-decision (route-engine)
- ◈ **design-block** **minor** · (design) · ***◷ 1m***
- • route-decision (route-engine)
- ◆ **implement** (implementer) · ***◷ 9m***
  - ▲ **build ✓ clean** · conventions-map · build · test · check · format · handoff-log · autofix-audit · contracts-sync
- • review-plan (review-plan-engine)
- • route-decision (route-engine)
- ✔ **review code-quality** · **approved** · ***◷ 18s***
  - ▹ rec: Optional: Vet.getFirstName() + " " + vet.getLastName() in SpecialtyDirectory.fullNamesOf is a name-composition rule beside the record; if a second page ever needs a full name, move it onto Vet. Not needed now.
- ✔ **review doc** · **approved** · ***◷ 22s***
- ✔ **review security** · **approved** · ***◷ 26s***
- ✔ **review test** · **approved** · ***◷ 59s***
  - ▹ rec: aSpecialty()/aVet() and their ANY_* constants are duplicated verbatim in SpecialtyControllerTests and SpecialtyDirectoryTests; a shared test fixture would remove the copy the next time either is touched. Not a defect today.
- • route-decision (route-engine)
- ◆ **grade SKIM** · add read-only specialty directory page
  - blast_radius — **skim** — Purely additive: three new classes, one new template and two new test files in the vet package, plus doc edits; no existing production file is modified and nothing sensitive is touched, so no existing behavior can change.
  - semantic_surprise — **skim** — Read every hunk: the GET handler binds no input, the template escapes everything through th:text, grouping matches by specialty id so an unheld specialty still renders, specialties sort by name then id and holders by last then first name, and the existing @Cacheable VetRepository.findAll and eager specialty fetch are reused as they were. Nothing inverted, removed or weakened.
  - test_adequacy — **skim** — The tests check real outcomes with whole-record equality: identity matching with a separate instance, multi-specialty holders, unheld specialties, both tie-break orderings, the empty case, escaping, nav presence, no form, and a template walk for inbound links. The paged findAll double throws, so the unpaged criterion can fail. Only gap: no test renders the page against the real JPA repository, which matters little for a derived findAll.
  - reviewer_hedging — **skim** — All four dispatched reviewers approved in the first round with no findings. The two recommendations (move full-name composition onto Vet later; share test fixtures) are optional polish, not unresolved worries. Aspects cite greps and file:line; spot-checked messages.properties:21-23, VetRepository @Cacheable at 45/55 and system-design.md:129, and all resolve.
  - scope_deviation — **skim** — Zero retries, consultations and design revisions. The change delivers the stated page: URL-only reach, full names, no pagination, read-only. It uses new classes instead of the PRD's VetController file targets, which the design-block planned for. No message keys were added because the existing keys already covered the page.
  - why — A contained, additive read-only page with no edits to existing production code. The diff matches the request, the tests check the grouping and ordering rules directly, and the reviewers approved in the first round with evidence. A quick look at SpecialtyDirectory.of and the template is enough before merging.
- • route-decision (route-engine)

<details>
<summary>What the reviewers approved (from <code>handoff.jsonl</code>)</summary>

**code-quality-reviewer**

- Placement walk, rule 1 (grouping holders under specialties by identity, ordering by name then identity, holders by last then first name, full-name composition): lands in the SpecialtyDirectory value (SpecialtyDirectory.java), the row system-design.md Contracts assigns ('Immutable value grouping every specialty with the full names of the veterinarians holding it, in a stable order'); SpecialtyController only calls SpecialtyDirectory.of and returns the view name.
- Placement walk: no rule added elsewhere. The repository is a plain read-only findAll() (SpecialtyRepository.java) and the template only iterates entries; no helper is widened for test access.
- Scope: the change delivers the six REQ-VET-003 bullets and edge cases 1-3 and adds nothing else. The route /specialties.html binds no request parameter, and no existing template or navigation links to it (the layout.html grep for 'specialties' returned no match).
- Vocabulary: SpecialtyDirectory and SpecialtyDirectory.Entry match the new ubiquitous-language entries (Specialty Directory, Specialty Directory Entry); no avoided term (Specialty list, Specialty search, Row, Group) is used in a name.
- Workload Fit: two unpaged reads then one in-memory groupBy keyed by specialty id is the form the Scale and Load row records ('simplest readable form'); no List.contains in a loop, no N+1 in the new code, and no hand-written structure where the JDK provides one.
- Format: ./gradlew checkJavaFormat does not exist in this project (task not found); ./gradlew checkFormat, the project's own format gate, printed BUILD SUCCESSFUL.
- Comments: the 6 Javadoc blocks that conventions-map lists on production code each state a purpose or a why (identity matching because the entities define no equality; unordered because the directory owns presentation order); none restates the code and none carries a requirement id.
- Records: the SpecialtyDirectory and Entry compact constructors defensively copy their lists (List.copyOf); the record is immutable and compares by value, and the static creator is the entry point beside the canonical constructor.
- Template and i18n keys: messages.properties:21-23 defines vets=Veterinarians, name=Name and specialties=Specialties, so specialtyList.html uses #{...} for all user-facing text.

**doc-reviewer**

- PRD boundary: the REQ-VET-003 group in docs/prd.md carries no class names, routes, code blocks or rationale prose. It points to system-design.md#contracts through a Design link.
- Coherence: every REQ-VET-003 mention in docs/system-design.md resolves to the anchor req-vet-003 in docs/prd.md. The Contracts rows for Vet, Specialty, VetRepository, SpecialtyRepository, SpecialtyDirectory and SpecialtyController carry REQ-VET-003. The three new types exist under vet/ (listing of the changeset name-only output).
- Design claims match source: SpecialtyController.java maps GET /specialties.html and takes only a Model (no request parameter). VetRepository.java has @Cacheable("vets") on lines 45 and 55, and SpecialtyRepository.findAll is uncached. SpecialtyDirectory.java line 33-34 orders by name then Specialty::getId, and groups holders by held.getId() on line 49 (identity, not object equality).
- Abstraction level: the new system-design.md text states invariants and purposes with source pointers, with no field tables or constant literals. The Scale and Load row names its form and records the unrecorded size as bounded.
- Vocabulary: Specialty Directory, Specialty Directory Entry and Veterinarian Directory are defined in docs/ubiquitous-language.md with Avoid lists. The Avoid words (Specialty list, Specialty search, Row, Group) do not appear as names of those concepts in the PRD text or in system-design.md Contracts.

**security-reviewer**

- Exposed surface (security-principles.md row 'Widening the exposed surface'): the change adds one GET route, SpecialtyController.java  @GetMapping("/specialties.html") , read-only, exposing specialty names and veterinarian full names already public on /vets.html; no mutating route and no management-exposure change (application.properties not in  changeset.py --name-only ).
- Input handling and mass assignment:  grep -n -E '@ModelAttribute @RequestParam @PathVariable @RequestBody'  over the three new Java files returned no match (exit 1), so the handler binds no request input and needs no InitBinder disallow-list; no trust boundary is crossed by caller data.
- Injection into data access: SpecialtyRepository.java declares only the derived  List\<Specialty> findAll();  under  @Transactional(readOnly = true) ; the same grep for  @Query  returned nothing, so no query text is composed.
- XSS: specialtyList.html renders every value through escaping  th:text  ( th:text="${entry.specialtyName}" ,  th:text="${vetFullName}" ); grep for  utext __\$ \<script th:href  returned nothing, and the escaping matches the neighbor vetList.html:18  th:text="${vet.firstName + ' ' + vet.lastName}" .
- Shell, file, deserialization, logging, secrets: grep for  Runtime ProcessBuilder Files\. JsonTypeInfo System\.out password secret token  over the four new production files returned no match; SpecialtyDirectory is an immutable record (List.copyOf) holding no shared mutable state in a singleton.
- Error path: the only input-free failure (a null name in the comparators) needs seeded DB data an attacker cannot write, since no route mutates specialties or vets; no new exception message reaches the error page.
- Supply chain: build.gradle and pom.xml are not in the change set (git status empty for both); Spring Boot plugin 4.1.2 per build.gradle:5, Jackson managed by its BOM. No NVD match ran: the dependency scan is the listed standing gap in security-principles.md § Standing Gaps; ./gradlew dependencies not run since no dependency changed.

**test-reviewer**

- ./gradlew test ran BUILD SUCCESSFUL; no @Disabled/@Ignore on the traced tests (grep -F -e Disabled -e @Ignore over Specialty*Tests.java matched only the class-level @DisabledInNativeImage/@DisabledInAotMode at SpecialtyControllerTests.java:49-50, the host convention).
- Placement: the grouping/ordering rule lives in SpecialtyDirectory.of (docs/system-design.md:129 row, in-memory grouping keyed by specialty identity) and its decision table is tested at unit level in SpecialtyDirectoryTests; SpecialtyControllerTests keeps one representative composition path (whole-model equality) plus empty, nav, no-form, escaping, and no-inbound-link, so the client does not repeat the collaborator's case table.
- Coverage trace read against the tests via coverage-map: all 6 Done-when bullets and 9 criteria and 3 edge cases map to tests that prove them. Identity matching is genuinely exercised (radiologyAsHeld is a distinct instance with the same id), the tie-break on same-named specialties and the last-then-first holder order each have their own test, and the repository double throwing on findAll(Pageable) makes the unpaged criterion falsifiable.
- Mocking: no Mockito and no verify(...) in the slice (grep -F -e 'verify(' -e 'should(' returned no hits); hand-written InMemorySpecialtyRepository/InMemoryVetRepository doubles with MockMvc as the sanctioned harness, matching the brief.
- Assertions are AssertJ and whole-object (record equality); names follow the the{Subject}Should{Outcome} school; no loops or branches in test bodies.
- conventions-map rows walked: SpecialtyControllerTests has 4 construction rows (113, 125, 174, 193) and SpecialtyDirectoryTests 8 (71, 88, 106, 117, 131, 150, 173, 178). The record constructions are expected-value comparisons, and the only raw entity construction is behind the aSpecialty()/aVet() named defaults, which carry the ANY_ constants. Specialty and Vet expose only setters (no constructor), so no named-default bypass exists.

</details>

## Agents

Totals per agent type, spend-heaviest first. Spend is the accounted (transcript-derived) figure. Wall sums compute time across transcripts; parallel agents make it exceed elapsed time. Cache hit re-derives from summed tokens, never averaged percentages.

| agent | runs | models | spend | wall | cache hit |
|---|---|---|---|---|---|
| `agent-team:feature-implementer` | 1 | opus-5-5 | $1.76 | 9m 58s | 95% |
| `agent-team:system-design-expert` | 1 | opus-5-5 | $0.88 | 2m 12s | 92% |
| `(parent)` | 1 | opus-5-5 | $0.66 | 16m 6s | 96% |
| `agent-team:product-requirements-expert` | 1 | opus-5-5 | $0.54 | 1m 22s | 88% |
| `agent-team:security-reviewer` | 1 | opus-5-5 | $0.41 | 36s | 86% |
| `agent-team:change-grader` | 1 | opus-5-5 | $0.41 | 41s | 84% |
| `agent-team:test-reviewer` | 1 | sonnet-5-5 | $0.20 | 1m 3s | 80% |
| `agent-team:doc-reviewer` | 1 | sonnet-5-5 | $0.17 | 27s | 83% |
| `agent-team:code-quality-reviewer` | 1 | sonnet-5-5 | $0.16 | 21s | 81% |

<details>
<summary>Per-transcript breakdown</summary>

One row per agent transcript, spend-heaviest first. Full token and per-stage figures: `agent-costs.json`.

| agent | models | spend | wall | cache hit |
|---|---|---|---|---|
| `agent-team:feature-implementer` | opus-5-5 | $1.76 | 9m 58s | 95% |
| `agent-team:system-design-expert` | opus-5-5 | $0.88 | 2m 12s | 92% |
| `(parent)` | opus-5-5 | $0.66 | 16m 6s | 96% |
| `agent-team:product-requirements-expert` | opus-5-5 | $0.54 | 1m 22s | 88% |
| `agent-team:security-reviewer` | opus-5-5 | $0.41 | 36s | 86% |
| `agent-team:change-grader` | opus-5-5 | $0.41 | 41s | 84% |
| `agent-team:test-reviewer` | sonnet-5-5 | $0.20 | 1m 3s | 80% |
| `agent-team:doc-reviewer` | sonnet-5-5 | $0.17 | 27s | 83% |
| `agent-team:code-quality-reviewer` | sonnet-5-5 | $0.16 | 21s | 81% |

</details>

## Where the time went

Seconds per agent role, in the order the roles first started. **Model** is the time from each request to its response. Roles run beside one another and a parent waits for its agents, so the columns add up to more than the run's elapsed time.

| agent | sessions | requests | model | build and test | handoff | other tools | waiting | output tokens | timed | reasoning | median | 90% | histogram<br>0.35 to 256 s<br>`··1······10····100·`<br>`··│······│······│··` | failed requests | failed tool calls |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---|---:|---:|
| `(parent)` | 1 | 21 | 48s | 0.0s | 2.6s | 0.1s | 14m 30s | 5,255 | 100% | 8% | 1.6s | 3.9s | `·▂▃▄█▃▂▂··▂········` | 0 | 0 |
| `product-requirements-expert` | 1 | 10 | 1m 27s | 0.0s | 0.8s | 0.4s | 0.0s | 9,819 | 100% | 43% | 5.7s | 16s | `·····▃▃█▃▆▃·▃······` | 0 | 0 |
| `system-design-expert` | 1 | 16 | 2m 12s | 0.0s | 0.8s | 1.2s | 0.0s | 14,707 | 100% | 41% | 4.0s | 27s | `···▆█▃▆█·▃·▃█······` | 0 | 0 |
| `feature-implementer` | 1 | 27 | 4m 36s | 5m 26s | 1.6s | 1.2s | 0.0s | 33,928 | 100% | 36% | 5.4s | 24s | `···▂▄█▄▇▄▄▇▄▄·▂····` | 0 | 1 |
| `code-quality-reviewer` | 1 | 6 | 20s | 2.7s | 0.4s | 0.1s | 0.0s | 2,073 | 100% | 18% | — | — | `··▅·█▅·▅·▅·········` | 0 | 0 |
| `test-reviewer` | 1 | 6 | 29s | 35s | 0.5s | 0.6s | 0.0s | 3,446 | 100% | 35% | — | — | `····██···▅▅········` | 0 | 0 |
| `security-reviewer` | 1 | 9 | 39s | 0.2s | 1.2s | 0.8s | 0.0s | 4,106 | 100% | 25% | — | — | `··▃·▃▃▃█▃▃·········` | 0 | 0 |
| `doc-reviewer` | 1 | 7 | 28s | 0.0s | 1.6s | 0.5s | 0.0s | 3,419 | 100% | 47% | — | — | `····▃█··█··········` | 0 | 0 |
| `change-grader` | 1 | 8 | 42s | 0.0s | 0.3s | 0.7s | 0.0s | 4,644 | 100% | 22% | — | — | `····▅█·█▅█·········` | 0 | 0 |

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

- plugin `agent-team-spring-boot` at `v0.6.5` (tag)
- model requested `claude-opus-5-5`; models used: opus-5-5 · sonnet-5-5
- SUT `woditschka/spring-petclinic` at `783043a025ce` (branch `agent-team`)
- task fingerprint `dfad163fa162236e` · `2.1.346 (Claude Code)`

Generated by `evals/summarize.py` from this folder's records — regenerate rather than edit.
