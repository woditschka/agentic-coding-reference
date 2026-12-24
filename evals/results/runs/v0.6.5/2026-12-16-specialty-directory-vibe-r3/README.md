# specialty-directory r3 on Mistral Vibe — v0.6.5

Specialty directory page (feature) · started 2026-12-16T02:08:23+00:00 · exec `vibe-dev` · status **complete** · outcome **finished** · router `feature-complete` · last decision `feature-complete`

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
| reading depth (pipeline grade) | scrutinize |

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
| 1.5 (±0.25) | 2.5 (±0) | 2 (±0.25) | 2.25 (±0.25) | 3.5 (±0) |

Median (spread) over 3 sample(s) · rubric `rubric-v2.md` · `claude-opus-5-6` · $0.50. Advisory context, never part of the quality bar; findings below.

<details>
<summary>Per-sample findings, 1 small to 3 severe (judge-authored, untrusted text)</summary>

**Sample 1** — design-fit 1.5 · test-quality 2.5 · maintainability 2 · doc-fit 2.5 · doc-writing 3.5

> - **design-fit · placement 3** — .collect(Collectors.groupingBy(Map.Entry::getKey, ... in VetController.showSpecialtyList
> - **design-fit · model 2** — Map\<Integer, List\<Vet>> vetsBySpecialtyId; a missing key stands for a specialty without holders
> - **test-quality · proof 2** — theSpecialtyDirectoryShouldPresentSpecialtiesInAStableOrder: the mock returns specialtiesInNameOrder(), so removing ORDER BY still passes
> - **test-quality · gaps 2** — @Query("SELECT specialty FROM Specialty specialty ORDER BY specialty.name") and key = "'specialties'" run in no test; the repository is mocked
> - **maintainability · surprise 2** — showSpecialtyList, listSpecialties, specialtyList.html, although the glossary says "Avoid: Specialty list"
> - **maintainability · test-coupling 2** — matchesPattern("(?s).*\<td>dentistry\</td>.*>none\<.*\<td>radiology\</td>.*")
> - **maintainability · test-weight 2** — The OnOnePageWithoutPagination test repeats the three name checks; the radiology/Helen Leary/surgery pattern stands in two tests
> - **doc-fit · stale 1** — "Enables caching and declares the veterinarian cache through the JCache API"   REQ-VET-001
> - **doc-fit · missing 1** — "that specialty is still listed, with no veterinarian under it"; the rendered "none" label is not stated
> - **doc-fit · noise 2** — "reachable by its URL alone" stands in the PRD requirement, the NG-10 row, and the ADR's Context, Options and Decision
> - **doc-writing · clear 1** — "Three rows have since been decided: NG-4 and NG-5 are confirmed deliberate (2026-08-08), and NG-10 was decided at the REQ-VET-003 intake (2026-12-16) — ..."
> - **doc-writing · concise 1** — "All specialties render on the one page; the page does not paginate."
> - **doc-writing · right-level 1** — "Decided at the REQ-VET-003 intake (2026-12-16)" in the PRD's NG-10 row

**Sample 2** — design-fit 1.25 · test-quality 2.5 · maintainability 2.25 · doc-fit 2.25 · doc-writing 3.5

> - **design-fit · placement 3** — VetController.showSpecialtyList: ".collect(Collectors.groupingBy(Map.Entry::getKey," performs the central vets-by-specialty grouping in the web handler
> - **design-fit · model 2** — Map\<Integer, List\<Vet>> vetsBySpecialtyId passed to the template instead of a named directory type
> - **design-fit · boundaries 1** — List\<Specialty> findSpecialties() on VetRepository, though a repository "stores and loads that aggregate and nothing else"
> - **test-quality · proof 2** — theSpecialtyDirectoryShouldPresentSpecialtiesInAStableOrder: the mock returns specialtiesInNameOrder(), so removing ORDER BY still passes
> - **test-quality · gaps 2** — @Query("SELECT specialty FROM Specialty specialty ORDER BY specialty.name") and key = "'specialties'" are only mocked, never exercised
> - **maintainability · surprise 1** — @Cacheable(cacheNames = "vets", key = "'specialties'") stores specialties in the vets cache, understandable only through its comment
> - **maintainability · test-coupling 2** — matchesPattern("(?s).*\<td>radiology\</td>.*Helen Leary.*\<td>surgery\</td>.*") matches markup as text across several tests although model values were available
> - **maintainability · test-weight 2** — theSpecialtyDirectoryShouldRenderEverySpecialtyOnOnePageWithoutPagination repeats the three containsString checks; the radiology/Helen/surgery pattern is also asserted in two tests
> - **doc-fit · stale 1** — "Enables caching and declares the veterinarian cache through the JCache API"   REQ-VET-001
> - **doc-fit · missing 1** — PRD REQ-VET-003 states neither the name ordering of specialties nor the "none" label, and records no open question
> - **doc-fit · contradiction 1** — "Avoid: Specialty list, specialty index" versus showSpecialtyList and vets/specialtyList
> - **doc-fit · noise 2** — "reachable by its URL alone" with no navigation entry or link is repeated in PRD prose, NG-10, and ADR Context, Decision and Consequences
> - **doc-writing · clear 1** — "Three rows have since been decided: NG-4 and NG-5 are confirmed deliberate (2026-08-08), and NG-10 was decided at the REQ-VET-003 intake (2026-12-16) — \[ADR 2026-08-08\]"
> - **doc-writing · concise 1** — "All specialties render on the one page; the page does not paginate."
> - **doc-writing · right-level 1** — NG-10 row in the PRD: "Decided at the REQ-VET-003 intake (2026-12-16)"

**Sample 3** — design-fit 1.5 · test-quality 2.5 · maintainability 2 · doc-fit 2.25 · doc-writing 3.5

> - **design-fit · placement 3** — .collect(Collectors.groupingBy(Map.Entry::getKey, ... in VetController.showSpecialtyList
> - **design-fit · model 2** — Map\<Integer, List\<Vet>> vetsBySpecialtyId
> - **test-quality · proof 2** — theSpecialtyDirectoryShouldPresentSpecialtiesInAStableOrder: the mock returns specialtiesInNameOrder(), so removing ORDER BY still passes
> - **test-quality · gaps 2** — @Query("SELECT specialty FROM Specialty specialty ORDER BY specialty.name") is only mocked; its result, order and cache key are never proven
> - **maintainability · surprise 2** — List\<Specialty> findSpecialties() in VetRepository, cached under "vets" with a key trick explained only by a comment
> - **maintainability · test-coupling 2** — matchesPattern("(?s).*\<td>dentistry\</td>.*\<td>radiology\</td>.*\<td>surgery\</td>.*")
> - **maintainability · test-weight 2** — The pagination test repeats the three containsString name checks; the radiology/Helen Leary/surgery pattern stands in two tests
> - **doc-fit · stale 1** — Repository class for \<code>Vet\</code> domain objects
> - **doc-fit · missing 1** — ORDER BY specialty.name: REQ-VET-003 states no order for specialties, and no open question records the choice
> - **doc-fit · contradiction 1** — Avoid: Specialty list, specialty index. Code: showSpecialtyList, vets/specialtyList
> - **doc-fit · noise 2** — "reachable by its URL alone; no navigation entry" stands in ADR context, ADR decision, NG-10 and the REQ-VET-003 prose
> - **doc-writing · clear 1** — Three rows have since been decided: NG-4 and NG-5 are confirmed deliberate (2026-08-08), and NG-10 was decided at the REQ-VET-003 intake
> - **doc-writing · concise 1** — NG-10 records the decision: the specialty directory page is reachable by its URL alone; repeats the ADR's own Context quotation
> - **doc-writing · right-level 1** — Decided at the REQ-VET-003 intake (2026-12-16), decision history in the PRD non-goal row

</details>

Replaced scores, on another scale (samples: `result.json`):

- `rubric-v1.md` · `claude-opus-5-5`: design-fit 3 · test-quality 3 · maintainability 3 · doc-fit 4

## Scope coverage

Tier B context, never part of the bar: this run's recorded diff against the triage in its ledger (README § Scope coverage).

- files outside `docs/`: 4; outside the triage: 0
- required test names carried whole: 0/0
- consultation requests recorded: 0

## Figures

| agent spend | wall | turns | cache hit | diff |
|---|---|---|---|---|
| $3.12 | 58m | ? | ? | 9 file(s) +208/−9 |

Spend basis: the run's tokens at the provider's API list prices, summed over the root session and its agents; no bill

## Change

<details>
<summary>Diff (rendered from <code>change.patch</code>)</summary>

```diff
diff --git a/docs/adr/2026-12-16-non-goal-specialty-directory-entry-point.md b/docs/adr/2026-12-16-non-goal-specialty-directory-entry-point.md
new file mode 100644
index 0000000..e100284
--- /dev/null
+++ b/docs/adr/2026-12-16-non-goal-specialty-directory-entry-point.md
@@ -0,0 +1,29 @@
+# A Visible Entry Point to the Specialty Directory Is Out of Scope for Now
+
+**Status:** Accepted
+
+## Context
+
+REQ-VET-003 adds a read-only specialty directory page. The product owner's intake decision for that request states: "The page is reachable by its URL alone: no navigation entry and no link from another page is part of this request. A visible entry point may come as a follow-up request." Without a record, a later slice could add a navigation entry or cross-link by implication and reopen a decided boundary.
+
+## Options Considered
+
+1. **Leave the entry point undecided.** Rejected: an unrecorded boundary invites a follow-up slice to treat "no navigation entry" as an oversight rather than a decision.
+2. **Build a navigation entry now.** Rejected: the owner's decision excludes it from this request.
+3. **Record URL-alone reachability as Non-Goals row NG-10** (chosen).
+
+## Decision
+
+NG-10 records the decision: the specialty directory page is reachable by its URL alone; no navigation entry and no link from another page is part of REQ-VET-003. A visible entry point may come as a follow-up request, which would narrow or remove this row on a recorded owner decision.
+
+## Consequences
+
+- The specialty directory ships with no link to it from any other page; REQ-SYS-001's navigation requirement is unchanged, since it names the owner and veterinarian areas only.
+- A follow-up request for a visible entry point proceeds only on an explicit owner decision recorded at intake.
+
+## Implementation
+
+**Non-goal:** NG-10
+
+- [PRD Non-Goals](../prd.md#non-goals) — the NG-10 row and the preamble naming it decided.
+- [PRD REQ-VET-003](../prd.md#req-vet-003) — the specialty directory page requirement.
diff --git a/docs/adr/README.md b/docs/adr/README.md
index d485a86..9578bd9 100644
--- a/docs/adr/README.md
+++ b/docs/adr/README.md
@@ -72,3 +72,4 @@ A non-goal ADR records a *product* decision not to build something — distinct
 | 2026-08-08 | [Deleting Records and Amending Booked Visits Are Deliberately Out of Scope](2026-08-08-non-goal-deletion-and-visit-amendment.md) | Accepted |
 | 2026-11-30 | [Scoped Exception for Framework-Mapped Persistence Entities](2026-11-30-scoped-exception-for-persistence-entities.md) | Accepted |
 | 2026-11-30 | [Demonstration Framing and the Security Baseline](2026-11-30-demonstration-framing-and-security-baseline.md) | Accepted |
+| 2026-12-16 | [A Visible Entry Point to the Specialty Directory Is Out of Scope for Now](2026-12-16-non-goal-specialty-directory-entry-point.md) | Accepted |
diff --git a/docs/prd.md b/docs/prd.md
index cd09bd4..39d178b 100644
--- a/docs/prd.md
+++ b/docs/prd.md
@@ -32,7 +32,7 @@ What the framing does not settle is whether each individual behavior was intende
 
 <!-- Declined scope with the reason it was declined; never silently dropped. A non-goal ADR records the path to each decision. -->
 
-> **One reason covers this table, and it is narrower than it looks.** The demonstration framing confirmed 2026-07-31 (G-1) makes scope a function of what a reader must see. A capability that would add breadth without teaching anything new about the stack is out. That reason genuinely explains each row, but it was supplied *after* the rows were derived from absence. It is therefore a framing applied to observed gaps, not a decision recorded at the time. Two rows have since been decided: NG-4 and NG-5 are confirmed deliberate (2026-08-08) — [the non-goal ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) records the decision. For every other row, whether it was deliberately declined, deferred, or never considered is still unknown, and remains part of the open consultation.
+> **One reason covers this table, and it is narrower than it looks.** The demonstration framing confirmed 2026-07-31 (G-1) makes scope a function of what a reader must see. A capability that would add breadth without teaching anything new about the stack is out. That reason genuinely explains each row, but it was supplied *after* the rows were derived from absence. It is therefore a framing applied to observed gaps, not a decision recorded at the time. Three rows have since been decided: NG-4 and NG-5 are confirmed deliberate (2026-08-08), and NG-10 was decided at the REQ-VET-003 intake (2026-12-16) — [ADR 2026-08-08](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) and [ADR 2026-12-16](adr/2026-12-16-non-goal-specialty-directory-entry-point.md) record the decisions. For every other row, whether it was deliberately declined, deferred, or never considered is still unknown, and remains part of the open consultation.
 
 | ID | Non-Goal | Rationale |
 |----|----------|-----------|
@@ -45,6 +45,7 @@ What the framing does not settle is whether each individual behavior was intende
 | NG-7 | Billing, invoicing, and payment | A second bounded context, with money and its own correctness demands, in a sample sized to be read in one sitting |
 | NG-8 | Clinical records beyond a visit's one-line description | The description field demonstrates the association; richer clinical data would add domain depth without adding a pattern |
 | NG-9 | Searching for a pet, a visit, or a veterinarian — only owners are searchable | Owner search demonstrates paged prefix search once; repeating it for other entities would add surface, not understanding |
+| NG-10 | A visible entry point to the specialty directory — a navigation entry or a link from another page | The page is reachable by its URL alone; a visible entry point may come as a follow-up request. Decided at the REQ-VET-003 intake (2026-12-16) — [ADR](adr/2026-12-16-non-goal-specialty-directory-entry-point.md) |
 
 ## Requirements
 
@@ -122,13 +123,24 @@ A visit is booked against a particular pet and carries the date it is for and a
 
 The clinic publishes the veterinarians it employs with the specialties each holds, listed a page at a time. A veterinarian holding no specialty is shown as having none rather than left blank `[REQ-VET-001]`.
 
+<a id="req-vet-003"></a>
+
+The inverse view is published too: the specialty directory page at `/specialties.html` lists every specialty the clinic knows by its stored name, each with the veterinarians holding it `[REQ-VET-003]`. Each veterinarian is shown by full name, first name then last name (for example "Helen Leary"). A veterinarian holding no specialty appears under no specialty; the page lists specialties, not the full roster of veterinarians. All specialties render on the one page; the page does not paginate. The page is reachable by its URL alone; no navigation entry or link from another page is part of it.
+
 **Done when:**
 - `[REQ-VET-001]` given the clinic's veterinarians, when the directory is opened, then each name and its specialties are listed a page at a time.
 - `[REQ-VET-001]` given a veterinarian holding no specialty, when the directory is opened, then that veterinarian is shown as having none.
+- `[REQ-VET-003]` given the clinic's specialties, when the specialty directory page is opened, then every specialty is listed by its stored name.
+- `[REQ-VET-003]` given a specialty, when the page is opened, then each veterinarian holding it is shown under it by full name, first name then last name.
+- `[REQ-VET-003]` given a veterinarian holding no specialty, when the page is opened, then that veterinarian appears under no specialty.
+- `[REQ-VET-003]` given the clinic's specialties, when the page is opened, then all specialties render on the one page and the page does not paginate.
+- `[REQ-VET-003]` given a direct request to `/specialties.html`, when it is made without opening any other page first, then the specialty directory page is served.
+- `[REQ-VET-003]` given a specialty that no veterinarian holds, when the page is opened, then that specialty is still listed, with no veterinarian under it.
 
 **Edge cases:**
 1. A veterinarian's specialties are presented in a stable order rather than an arbitrary one.
 2. **Known defect.** A second route returns the same list in a machine-readable form. Nothing consumes it, and it carries no requirement — see the Superseded list.
+3. A veterinarian holding more than one specialty appears under each of them on the specialty directory page.
 
 **Design:** [system-design.md#contracts](system-design.md#contracts)
 
diff --git a/docs/system-design.md b/docs/system-design.md
index 9581e3b..e029783 100644
--- a/docs/system-design.md
+++ b/docs/system-design.md
@@ -97,11 +97,11 @@ An `Implements` value of `—` marks a contract serving no single requirement. T
 | `VisitController` | Server-rendered visit booking for a pet, rejecting non-future dates | `src/main/java/org/springframework/samples/petclinic/owner/VisitController.java` | REQ-VIS-001, REQ-VIS-002 |
 | `PetTypeFormatter` | Spring MVC formatter translating between a pet type and its display name during form binding | `src/main/java/org/springframework/samples/petclinic/owner/PetTypeFormatter.java` | REQ-PET-001 |
 | `PetValidator` | Spring `Validator` enforcing the required-field and name-length rules for pet forms that bean validation does not cover | `src/main/java/org/springframework/samples/petclinic/owner/PetValidator.java` | REQ-PET-001 |
-| `Vet` | Persisted veterinarian; exposes specialties sorted by name | `src/main/java/org/springframework/samples/petclinic/vet/Vet.java` | REQ-VET-001 |
-| `Specialty` | Persisted lookup value naming a veterinary specialty | `src/main/java/org/springframework/samples/petclinic/vet/Specialty.java` | REQ-VET-001 |
+| `Vet` | Persisted veterinarian; exposes specialties sorted by name | `src/main/java/org/springframework/samples/petclinic/vet/Vet.java` | REQ-VET-001, REQ-VET-003 |
+| `Specialty` | Persisted lookup value naming a veterinary specialty | `src/main/java/org/springframework/samples/petclinic/vet/Specialty.java` | REQ-VET-001, REQ-VET-003 |
 | `Vets` | Serialization wrapper giving the vet collection a single root element for the non-HTML representation | `src/main/java/org/springframework/samples/petclinic/vet/Vets.java` | — |
-| `VetRepository` | Spring Data repository for veterinarians; results are cached | `src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java` | REQ-VET-001 |
-| `VetController` | Serves the paged HTML vet list and a serialized vet collection from a second route | `src/main/java/org/springframework/samples/petclinic/vet/VetController.java` | REQ-VET-001 |
+| `VetRepository` | Spring Data repository for veterinarians and the specialty lookup; results are cached | `src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java` | REQ-VET-001, REQ-VET-003 |
+| `VetController` | Serves the paged HTML vet list, the specialty directory page, and a serialized vet collection from a second route | `src/main/java/org/springframework/samples/petclinic/vet/VetController.java` | REQ-VET-001, REQ-VET-003 |
 | `CacheConfiguration` | Enables caching and declares the veterinarian cache through the JCache API | `src/main/java/org/springframework/samples/petclinic/system/CacheConfiguration.java` | REQ-VET-001 |
 | `WebConfiguration` | Session-scoped locale resolution plus a request-parameter locale switch | `src/main/java/org/springframework/samples/petclinic/system/WebConfiguration.java` | REQ-LANG-001 |
 | `WelcomeController` | Serves the landing page | `src/main/java/org/springframework/samples/petclinic/system/WelcomeController.java` | REQ-SYS-001 |
@@ -117,6 +117,14 @@ Detection of that violation is where they diverge. `PetController` recognizes it
 
 Open sessions are not held across view rendering (`spring.jpa.open-in-view` is disabled), so associations that a view needs are fetched eagerly at the mapping level.
 
+## Scale and Load
+
+Each row names a path that scales with data: its dominant operation, realistic size, access pattern, and chosen form. A size nobody knows is recorded as unrecorded and treated as bounded.
+
+| Path | Dominant operation | Size | Access pattern | Form | Bound |
+|------|--------------------|------|----------------|------|-------|
+| `GET /specialties.html` | Read every specialty plus the cached veterinarian collection, group the veterinarians under each specialty, render all on one page | Unrecorded, treated as bounded — one clinic's specialties and roster | Every page view serves the whole page; no pagination | Full in-memory grouping per request; the veterinarian read is served from the declared veterinarian cache | Worst-case time and space linear in specialties plus veterinarian–specialty links per request |
+
 ## Dependency Policy
 
 Minimize external dependencies. Every dependency is an attack surface and a maintenance burden.
diff --git a/docs/ubiquitous-language.md b/docs/ubiquitous-language.md
index a4f9771..0858d00 100644
--- a/docs/ubiquitous-language.md
+++ b/docs/ubiquitous-language.md
@@ -52,6 +52,8 @@
 
 **Specialty**: A named field of veterinary practice that a Veterinarian holds. Relationships: A Specialty is held by zero or more Veterinarians. The seeded list is radiology, surgery, and dentistry. Avoid: Skill, Qualification, Discipline.
 
+**Specialty directory**: The read-only page that lists every Specialty the clinic knows by its stored name, each with the Veterinarians holding it. Relationships: The inverse of the veterinarian directory; like that page it changes no record. Avoid: Specialty list, specialty index.
+
 ### Naming collisions recorded during the survey
 
 These are places where the codebase uses one word for two things, or two words for one thing. They are recorded so each reader meets the same term.
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/VetController.java b/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
index 867d0b5..a1b620e 100644
--- a/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
+++ b/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
@@ -16,6 +16,8 @@
 package org.springframework.samples.petclinic.vet;
 
 import java.util.List;
+import java.util.Map;
+import java.util.stream.Collectors;
 
 import org.springframework.data.domain.Page;
 import org.springframework.data.domain.PageRequest;
@@ -62,6 +64,21 @@ class VetController {
 		return vetRepository.findAll(pageable);
 	}
 
+	@GetMapping("/specialties.html")
+	public String showSpecialtyList(Model model) {
+		List<Specialty> specialties = vetRepository.findSpecialties();
+		// Group by specialty id: Specialty carries no equals/hashCode, so the instances
+		// from the two repository reads must not be compared by identity.
+		Map<Integer, List<Vet>> vetsBySpecialtyId = vetRepository.findAll()
+			.stream()
+			.flatMap(vet -> vet.getSpecialties().stream().map(specialty -> Map.entry(specialty.getId(), vet)))
+			.collect(Collectors.groupingBy(Map.Entry::getKey,
+					Collectors.mapping(Map.Entry::getValue, Collectors.toList())));
+		model.addAttribute("listSpecialties", specialties);
+		model.addAttribute("vetsBySpecialtyId", vetsBySpecialtyId);
+		return "vets/specialtyList";
+	}
+
 	@GetMapping({ "/vets" })
 	public @ResponseBody Vets showResourcesVetList() {
 		// Here we are returning an object of type 'Vets' rather than a collection of Vet
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java b/src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java
index dbf68d0..8351b29 100644
--- a/src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java
+++ b/src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java
@@ -19,10 +19,12 @@ import org.springframework.cache.annotation.Cacheable;
 import org.springframework.dao.DataAccessException;
 import org.springframework.data.domain.Page;
 import org.springframework.data.domain.Pageable;
+import org.springframework.data.jpa.repository.Query;
 import org.springframework.data.repository.Repository;
 import org.springframework.transaction.annotation.Transactional;
 
 import java.util.Collection;
+import java.util.List;
 
 /**
  * Repository class for <code>Vet</code> domain objects All method names are compliant
@@ -55,4 +57,15 @@ public interface VetRepository extends Repository<Vet, Integer> {
 	@Cacheable("vets")
 	Page<Vet> findAll(Pageable pageable) throws DataAccessException;
 
+	/**
+	 * Retrieve all <code>Specialty</code>s from the data store, ordered by name. The
+	 * explicit key keeps this read distinct from the no-argument {@link #findAll()}
+	 * entry, which already occupies the cache's default key.
+	 * @return a <code>List</code> of <code>Specialty</code>s in name order
+	 */
+	@Transactional(readOnly = true)
+	@Cacheable(cacheNames = "vets", key = "'specialties'")
+	@Query("SELECT specialty FROM Specialty specialty ORDER BY specialty.name")
+	List<Specialty> findSpecialties() throws DataAccessException;
+
 }
diff --git a/src/main/resources/templates/vets/specialtyList.html b/src/main/resources/templates/vets/specialtyList.html
new file mode 100644
index 0000000..e587eea
--- /dev/null
+++ b/src/main/resources/templates/vets/specialtyList.html
@@ -0,0 +1,29 @@
+<!DOCTYPE html>
+
+<html xmlns:th="https://www.thymeleaf.org" th:replace="~{fragments/layout :: layout (~{::body},'vets')}">
+
+<body>
+
+  <h2 th:text="#{specialties}">Specialties</h2>
+
+  <table id="specialties" class="table table-striped">
+    <thead>
+      <tr>
+        <th th:text="#{specialties}">Specialties</th>
+        <th th:text="#{vets}">Veterinarians</th>
+      </tr>
+    </thead>
+    <tbody>
+      <tr th:each="specialty : ${listSpecialties}">
+        <td th:text="${specialty.name}">dentistry</td>
+        <td>
+          <span th:each="vet : ${vetsBySpecialtyId[specialty.id]}"
+            th:text="${vet.firstName + ' ' + vet.lastName + ' '}">Helen Leary </span> <span
+            th:if="${#lists.isEmpty(vetsBySpecialtyId[specialty.id])}" th:text="#{none}">none</span>
+        </td>
+      </tr>
+    </tbody>
+  </table>
+</body>
+
+</html>
diff --git a/src/test/java/org/springframework/samples/petclinic/vet/VetControllerTests.java b/src/test/java/org/springframework/samples/petclinic/vet/VetControllerTests.java
index 208758c..a668804 100644
--- a/src/test/java/org/springframework/samples/petclinic/vet/VetControllerTests.java
+++ b/src/test/java/org/springframework/samples/petclinic/vet/VetControllerTests.java
@@ -16,6 +16,8 @@
 
 package org.springframework.samples.petclinic.vet;
 
+import java.util.List;
+
 import org.assertj.core.util.Lists;
 import org.junit.jupiter.api.BeforeEach;
 import org.junit.jupiter.api.Test;
@@ -31,6 +33,10 @@ import org.springframework.test.web.servlet.MockMvc;
 import org.springframework.test.web.servlet.ResultActions;
 import org.springframework.test.web.servlet.request.MockMvcRequestBuilders;
 
+import static org.assertj.core.api.Assertions.assertThat;
+import static org.hamcrest.Matchers.containsString;
+import static org.hamcrest.Matchers.matchesPattern;
+import static org.hamcrest.Matchers.not;
 import static org.mockito.ArgumentMatchers.any;
 import static org.mockito.BDDMockito.given;
 import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
@@ -51,6 +57,12 @@ class VetControllerTests {
 	@MockitoBean
 	private VetRepository vets;
 
+	private static final int RADIOLOGY_ID = 1;
+
+	private static final int SURGERY_ID = 2;
+
+	private static final int DENTISTRY_ID = 3;
+
 	private Vet james() {
 		Vet james = new Vet();
 		james.setFirstName("James");
@@ -64,18 +76,29 @@ class VetControllerTests {
 		helen.setFirstName("Helen");
 		helen.setLastName("Leary");
 		helen.setId(2);
-		Specialty radiology = new Specialty();
-		radiology.setId(1);
-		radiology.setName("radiology");
-		helen.addSpecialty(radiology);
+		helen.addSpecialty(aSpecialty(RADIOLOGY_ID, "radiology"));
+		helen.addSpecialty(aSpecialty(SURGERY_ID, "surgery"));
 		return helen;
 	}
 
+	private Specialty aSpecialty(int id, String name) {
+		Specialty specialty = new Specialty();
+		specialty.setId(id);
+		specialty.setName(name);
+		return specialty;
+	}
+
+	private List<Specialty> specialtiesInNameOrder() {
+		return List.of(aSpecialty(DENTISTRY_ID, "dentistry"), aSpecialty(RADIOLOGY_ID, "radiology"),
+				aSpecialty(SURGERY_ID, "surgery"));
+	}
+
 	@BeforeEach
 	void setup() {
 		given(this.vets.findAll()).willReturn(Lists.newArrayList(james(), helen()));
 		given(this.vets.findAll(any(Pageable.class)))
 			.willReturn(new PageImpl<Vet>(Lists.newArrayList(james(), helen())));
+		given(this.vets.findSpecialties()).willReturn(specialtiesInNameOrder());
 
 	}
 
@@ -97,4 +120,69 @@ class VetControllerTests {
 			.andExpect(jsonPath("$.vetList[0].id").value(1));
 	}
 
+	@Test
+	void theSpecialtyDirectoryShouldListEverySpecialtyByItsStoredName() throws Exception {
+		mockMvc.perform(get("/specialties.html"))
+			.andExpect(status().isOk())
+			.andExpect(view().name("vets/specialtyList"))
+			.andExpect(model().attributeExists("listSpecialties"))
+			.andExpect(content().string(containsString("dentistry")))
+			.andExpect(content().string(containsString("radiology")))
+			.andExpect(content().string(containsString("surgery")));
+	}
+
+	@Test
+	void theSpecialtyDirectoryShouldShowEachVeterinarianHoldingASpecialtyByFullName() throws Exception {
+		mockMvc.perform(get("/specialties.html"))
+			.andExpect(status().isOk())
+			.andExpect(content().string(containsString("Helen Leary")))
+			.andExpect(content().string(matchesPattern("(?s).*<td>radiology</td>.*Helen Leary.*<td>surgery</td>.*")));
+	}
+
+	@Test
+	void theSpecialtyDirectoryShouldNotListAVeterinarianWhoHoldsNoSpecialty() throws Exception {
+		mockMvc.perform(get("/specialties.html"))
+			.andExpect(status().isOk())
+			.andExpect(content().string(not(containsString("James Carter"))));
+	}
+
+	@Test
+	void theSpecialtyDirectoryShouldRenderEverySpecialtyOnOnePageWithoutPagination() throws Exception {
+		mockMvc.perform(get("/specialties.html"))
+			.andExpect(status().isOk())
+			.andExpect(model().attributeDoesNotExist("currentPage", "totalPages", "totalItems"))
+			.andExpect(content().string(containsString("dentistry")))
+			.andExpect(content().string(containsString("radiology")))
+			.andExpect(content().string(containsString("surgery")));
+	}
+
+	@Test
+	void theSpecialtyDirectoryShouldStillListASpecialtyNoVeterinarianHolds() throws Exception {
+		mockMvc.perform(get("/specialties.html"))
+			.andExpect(status().isOk())
+			.andExpect(content().string(containsString("dentistry")))
+			.andExpect(content().string(matchesPattern("(?s).*<td>dentistry</td>.*>none<.*<td>radiology</td>.*")));
+	}
+
+	@Test
+	void theSpecialtyDirectoryShouldPresentSpecialtiesInAStableOrder() throws Exception {
+		mockMvc.perform(get("/specialties.html"))
+			.andExpect(status().isOk())
+			.andExpect(content()
+				.string(matchesPattern("(?s).*<td>dentistry</td>.*<td>radiology</td>.*<td>surgery</td>.*")));
+	}
+
+	@Test
+	void theSpecialtyDirectoryShouldListAVeterinarianUnderEachSpecialtyTheyHold() throws Exception {
+		mockMvc.perform(get("/specialties.html"))
+			.andExpect(status().isOk())
+			.andExpect(content().string(matchesPattern("(?s).*<td>radiology</td>.*Helen Leary.*<td>surgery</td>.*")))
+			.andExpect(content().string(matchesPattern("(?s).*<td>surgery</td>.*Helen Leary.*")))
+			.andExpect(result -> {
+				String body = result.getResponse().getContentAsString();
+				int renderedOccurrences = body.split("Helen Leary", -1).length - 1;
+				assertThat(renderedOccurrences).isEqualTo(2);
+			});
+	}
+
 }
```

</details>

## Pipeline

### REQ-VET-003 — Read-only specialty directory page listing each specialty with its veterinarians

2 review rounds · 2 build-passes · grade **SCRUTINIZE**

| reviewer | R1 | R2 |
| --- | --- | --- |
| **code-quality** | **✔** | **✔** |
| **test** | ✎ (2) | **✔** |
| **security** | **✔** | **✔** |
| **doc** | ✎ (3) | **✔** |

- ◇ **intake** Feature request: the vet list answers "which specialties does this vet hold", but staff also ask the inverse — "which vets hold this specialty". Two product decisions come with it, made here as the product owner: - A read-only specialty view of the existing directory is in scope; managing   veterinarians or specialties stays out of scope as before (non-goal NG-2   is unchanged). - The page is reachable by its URL alone: no navigation entry and no link   from another page is part of this request. A visible entry point may come   as a follow-up request. Add a specialty directory page: - GET /specialties.html lists every specialty the clinic knows by its stored   name, each with the veterinarians holding it. - Each veterinarian is shown by full name: first name, then last name (for   example "Helen Leary"). - A veterinarian holding no specialty appears under no specialty; the page   lists specialties, not the full vet roster. - All specialties render on one page — no pagination. Cover the new behavior with tests. These are all the product decisions; no further product answer will come during the work. Where a choice still seems open, take the narrowest reading consistent with this request and record the open question rather than waiting. · (2 decisions) · (human)
- • route-decision (route-engine)
- ◇ **prd-entry** Read-only specialty directory page listing each specialty with its veterinarians · (prd-expert) · ***◷ 1m***
- • route-decision (route-engine)
- ◈ **design-block** **minor** · (design) · ***◷ 43s***
- • route-decision (route-engine)
- ◆ **implement** (implementer) · ***◷ 15m***
  - ▲ **build ✓ clean** · build · test · format · check · handoff-log · autofix-audit · contracts-sync · conventions-map
- • review-plan (review-plan-engine)
- • route-decision (route-engine)
- ✔ **review security** · **approved** · ***◷ 2m***
- ✔ **review code-quality** · **approved** · ***◷ 4m***
  - ▹ rec: docs/system-design.md § Scale and Load now carries only the GET /specialties.html row; pre-existing scaling paths (paged /vets.html, owner prefix search) have no rows. Outside this change set, so recorded as a recommendation, not a finding — the owner may add rows when those paths are next touched.
- ✎ **review test** · **changes_requested** · (2 findings) · ***◷ 4m***
  - [autofix] `VetControllerTests.java:173` aDirectRequestToSpecialtiesHtmlShouldServeTheSpecialtyDirectoryPage is a test no plausible change would fail alone. Every test in the class issues a fresh session-less GET /specialties.html, and this test's assertions (status().isOk(), view().name("vets/specialtyList"), content containsString("radiology"), lines 174-177) are a strict subset of theSpecialtyDirectoryShouldListEverySpecialtyByItsStoredName's assertions on the identical request (lines 136-142), which also asserts the model attribute and all three stored names. Per docs/testing-principles.md § The Cost of a Test, a test no change would fail is a finding with the same weight as a missing test; the name also departs the naming school's the{Subject}Should{Outcome} form ("aDirectRequest…").
    - fix: Delete aDirectRequestToSpecialtiesHtmlShouldServeTheSpecialtyDirectoryPage and re-point acceptance criterion 5 in the build-pass coverage trace to theSpecialtyDirectoryShouldListEverySpecialtyByItsStoredName, whose session-less MockMvc GET is exactly a direct request made without opening any other page.
  - [autofix] `VetControllerTests.java:102` The vetsBySpecialtyIdOf helper (lines 102-105, "return (Map\<Integer, List\<Vet>>) result.getModelAndView().getModel().get(\\"vetsBySpecialtyId\\");") couples four tests to the controller's internal model attribute name and shape; the usages at lines 150, 159, 185, and 199-201 fail on a behavior-preserving rename or regroup of that attribute while the rendered HTML stays identical. Where the same test already proves the behavior through rendered content (line 158 not(containsString("James Carter")), line 184 containsString("dentistry"), lines 202-204 the rendered occurrence count of "Helen Leary"), the map assertion restates an outcome a behavioral assertion already covers (docs/testing-principles.md § Mocking Policy: assert through the outcome the test can observe).
    - fix: Replace the vetsBySpecialtyIdOf-based assertions with rendered-content assertions in the style of line 193 (positional matchesPattern checks, e.g. the \<td>radiology\</td> row containing "Helen Leary", and the #{none} label inside the empty specialty's row), then delete the helper.
  - ▹ rec: theSpecialtyDirectoryShouldPresentSpecialtiesInAStableOrder (VetControllerTests.java:189-194) proves the page renders in model order, but the name order itself lives only in the JPQL ORDER BY at VetRepository.java:68 (@Query("SELECT specialty FROM Specialty specialty ORDER BY specialty.name")); grep -rn 'findSpecialties' src/test shows only the Mockito stub, so dropping the ORDER BY would fail no test. Consider a @DataJpaTest pinning findSpecialties name order on the ClinicServiceTests seam.
  - ▹ rec: theSpecialtyDirectoryShouldRenderEverySpecialtyOnOnePageWithoutPagination (lines 163-170) repeats the three containsString assertions of theSpecialtyDirectoryShouldListEverySpecialtyByItsStoredName (lines 140-142); only attributeDoesNotExist at line 166 is distinct — consider trimming the duplicated content assertions.
  - ▹ rec: Dynamic-run note: plain ./gradlew test fails in this workspace on a stale build/generated/aotTestClasses artifact inside :processTestAot (Owner__Accessor class 'already exists'); run as ./gradlew test -x processTestAot the suite is green — 84 tests, 0 failures, 4 skips (pre-existing docker-gated MySQL/Postgres suites), jacoco vet package 100% line.
- ✎ **review doc** · **changes_requested** · (3 findings) · ***◷ 6m***
  - **[blocked]** `README.md:74` The ADR index table ends at the 2026-11-30 rows (line 74) and omits the new decision record docs/adr/2026-12-16-non-goal-specialty-directory-entry-point.md (grep -c 2026-12-16 docs/adr/README.md returns 0). Commit b67f301 shipped the 2026-08-08 ADR and its index row in the same change, so the decision log's index is stale against its own directory and an index-browsing reader misses the NG-10 record that guards the no-entry-point boundary. Not autofix-eligible: a missing ADR index row is outside the closed structural list in the autofix protocol, so it routes to the docs/adr owner.
    - fix: Append after docs/adr/README.md:74 the row: | 2026-12-16 | \[A Visible Entry Point to the Specialty Directory Is Out of Scope for Now\](2026-12-16-non-goal-specialty-directory-entry-point.md) | Accepted |
  - **[blocked]** `system-design.md:126` The new Scale and Load row copies the cache-name literal `vets` (the veterinarian read is served from the declared `vets` cache) without citing the source file that owns the value, failing the system-design abstraction rule (no constant literals; name the constant, cite the source file, as the Constants section header at docs/system-design.md:61 states) and its rename self-test: renaming the cache created in CacheConfiguration.java silently invalidates this cell. The rest of the document names the same artifact the veterinarian cache without the literal (docs/system-design.md:105,141,228), so the row also diverges from the document's own usage. Coherence/abstraction findings on design-doc paths are never autofix-eligible, so this routes to the system-design-expert.
    - fix: Either cite the owner, e.g. served from the declared `vets` cache (`src/main/java/org/springframework/samples/petclinic/system/CacheConfiguration.java`), or drop the literal and write: served from the declared veterinarian cache.
  - **[blocked]** `prd.md:143` Edge case 3 reads: a veterinarian holding several specialties appears under each of them on the specialty directory page. The word several is on the prohibited-words list and is used without data; it is also ambiguous against the behavior the case describes, since the covered situation is a veterinarian holding more than one specialty, including the two-specialty case the slice's test exercises (radiology and surgery). On the PRD path an edge-case-item change is never autofix-eligible, so this routes to the product-requirements-expert.
    - fix: Reword to: a veterinarian holding more than one specialty appears under each of them on the specialty directory page.
- • route-decision (route-engine)
- ↻ **fix prd-expert** ← doc · (3 findings)
- ◇ **prd-entry** Read-only specialty directory page listing each specialty with its veterinarians · (prd-expert) · ***◷ 43s***
- • route-decision (route-engine)
- ◈ **design-block** **minor** · (design) · supersedes L7 · ***◷ 1m***
- • route-decision (route-engine)
- ↻ **implement** (implementer) ← test · (2 findings) · ***◷ 5m***
  - ▲ **build ✓ clean** · build · test · format · check · handoff-log · autofix-audit · contracts-sync · conventions-map
- • review-plan (review-plan-engine)
- • route-decision (route-engine)
- ✔ **review security** · **approved** · ***◷ 1m***
- ✔ **review code-quality** · **approved** · ***◷ 2m***
  - ▹ rec: docs/system-design.md § Scale and Load still carries only the GET /specialties.html row; pre-existing scaling paths (paged /vets.html, owner prefix search) have no rows. Outside this change set, so a recommendation, not a finding — the owner may add rows when those paths are next touched.
- ✔ **review test** · **approved** · ***◷ 2m***
  - ▹ rec: theSpecialtyDirectoryShouldPresentSpecialtiesInAStableOrder (VetControllerTests.java:168-173) proves the page renders specialties in the order the repository returns, but the name order itself lives only in the JPQL ORDER BY at VetRepository.java:68; grep -rn 'findSpecialties' src/test/ shows only the Mockito stub at VetControllerTests.java:101, so dropping the ORDER BY would fail no test. Consider a @DataJpaTest pinning findSpecialties name order on the repository seam.
  - ▹ rec: theSpecialtyDirectoryShouldRenderEverySpecialtyOnOnePageWithoutPagination (VetControllerTests.java:150-157) repeats the three containsString assertions of theSpecialtyDirectoryShouldListEverySpecialtyByItsStoredName (lines 129-131); only model().attributeDoesNotExist at line 153 is distinct — consider trimming the duplicated content assertions.
- ✔ **review doc** · **approved** · ***◷ 4m***
- • route-decision (route-engine)
- ◆ **grade SCRUTINIZE** · Add read-only specialty directory page at GET /specialties.html
  - blast_radius — **skim** — Contained in one module: three prod files in the vet package (VetController +17, VetRepository +13, one new 29-line template) plus one test file and five docs; no sensitive paths, no auth/CSRF/build-file changes, and the only new exposed surface is a read-only GET serving the same public directory data as the existing /vets.html, inside the recorded no-auth baseline.
  - semantic_surprise — **skim** — Read every hunk: the controller groups vets by specialty id because Specialty carries no equals/hashCode (comment verified against BaseEntity), the template renders stored values only through th:text with #lists.isEmpty(null) correctly yielding the 'none' branch for an unheld specialty, the @Cacheable explicit key 'specialties' correctly avoids colliding with findAll()'s default cache key, and no existing route or guard changed — /vets appears only as diff context.
  - test_adequacy — **scrutinize** — build_passed=true and the seven new tests assert rendered HTML outcomes (content, order patterns, occurrence counts) rather than restating the model, but they all run against a @MockitoBean repository, so the new @Query's ORDER BY specialty.name is never executed by any test — dropping the ORDER BY would fail nothing, i.e. the suite passes against that broken implementation; the test-reviewer parked exactly this gap as a round-2 recommendation (line 38).
  - reviewer_hedging — **scrutinize** — Round 1 carried two changes_requested verdicts (test-reviewer autofix findings, doc-reviewer blocked findings) that the round-2 records verifiably landed with grep evidence, but both the code-quality-reviewer and the test-reviewer attach recommendations lists to their round-2 approvals (unpinned repository name-order, duplicated pagination assertions, Scale-and-Load rows for pre-existing paths) — approval-with-caveats parked on a late round, not a clean unanimous pass.
  - scope_deviation — **skim** — The diff delivers exactly the six REQ-VET-003 acceptance bullets and nothing past them: NG-10 holds (no 'specialties.html' reference in any template or the layout fragment), NG-2 and all write paths are untouched, and design_revisions=1 was a wording-only re-triage of edge case 3 ('several' to 'more than one specialty') through a superseding prd-entry and design-block that left scope and file targets identical; build_retries=0 and consultations=0.
  - why — A contained, read-only, one-module change with a green gate and rendered-content tests, but the new JPQL ORDER BY executes only behind a mocked repository so no test pins the name-order edge case, and two round-2 approvals carry parked recommendations. Read the VetController/VetRepository hunks and the test-reviewer's ordering note before merging.
- • route-decision (route-engine)

<details>
<summary>What the reviewers approved (from <code>handoff.jsonl</code>)</summary>

**security-reviewer**

- XSS/output escaping: every stored value on the new page is rendered through th:text only — specialtyList.html:18 (th:text="${specialty.name}") and specialtyList.html:21 (th:text="${vet.firstName + ' ' + vet.lastName + ' }"); grep -n -E 'th:utext __ th:href th:src \<script javascript: data:' src/main/resources/templates/vets/specialtyList.html returned no matches, so default Thymeleaf escaping stays on and there is no preprocessing or inline-script surface. Pattern-consistent with the sibling vets/vetList.html:18-21, which escapes the same fields the same way.
- Injection into data access: the only new query is the static JPQL string at VetRepository.java:68 (@Query("SELECT specialty FROM Specialty specialty ORDER BY specialty.name")); grep -rn '@Query' src/main/java/ shows exactly two static query strings (VetRepository.java:68 and PetTypeRepository.java:36) and no concatenation of any request-derived value.
- Request surface / mass assignment: the new handler showSpecialtyList (VetController.java:67-81) binds only org.springframework.ui.Model — no @RequestParam, @ModelAttribute, or @RequestBody anywhere in the added lines — so there is no form-binding or identifier-binding surface on the new route; grep -rn -E 'Runtime ProcessBuilder exec\(' src/main/java/org/springframework/samples/petclinic/vet/ returned no matches.
- Credential and sensitive-data sweep: grep -n -i -E 'password secret token api[_-]?key private key credential' over the full change-set diff returned no matches, and no logging was added, so nothing new reaches logs or error output.
- Exposed surface: GET /specialties.html (VetController.java:67) is a read-only GET serving the same public directory data already exposed by /vets.html and /vets; the baseline has no authentication or authorization anywhere (docs/system-design.md § Security Context, lines 24 and 178), so the change adds no widening beyond it, and docs/system-design.md § Scale and Load records the full-collection, no-pagination render path as linear in specialties plus vet–specialty links with the vet read served from the declared vets cache.
- Supply chain: build.gradle and pom.xml are untouched (git status --short lists only the 8 planned files), so no new dependency widens the attack surface; ./gradlew dependencies --configuration runtimeClasspath --offline resolves Spring Boot 4.1.2 with tools.jackson.core:jackson-databind 3.1.7 and no new artifacts. No OWASP dependency-check scan runs in this build (only the CycloneDX SBOM) — that is the standing gap already listed in docs/security-principles.md § Standing Gaps, so no finding is raised for it.
- Verified behavior: ./gradlew test --tests 'org.springframework.samples.petclinic.vet.VetControllerTests' --offline → BUILD SUCCESSFUL; build/test-results/test/TEST-org.springframework.samples.petclinic.vet.VetControllerTests.xml reports tests="10" failures="0" errors="0", including all 8 new specialty-directory tests and the direct-GET reachability test aDirectRequestToSpecialtiesHtmlShouldServeTheSpecialtyDirectoryPage.
- i18n boundary: the template reuses existing bundle keys specialties, vets, none (messages.properties:21-24 and the nine non-empty locale bundles; messages_en.properties is intentionally empty with fallback to the default bundle, pre-existing), so the REQ-LANG-002 template walk sees no new keys.

**code-quality-reviewer**

- Placement walk (one entry per new rule): the inverse vet-by-specialty grouping lands in VetController.showSpecialtyList (src/main/java/org/springframework/samples/petclinic/vet/VetController.java:67-79), placed there by the slice's design-block (.scratch/handoff.jsonl line 7) and by docs/system-design.md:14 (no service layer; controllers depend on repository interfaces directly); the Contracts VetController row (docs/system-design.md:104) names the specialty directory page. The grouping constrains no domain state and serves a single entry point, so under the brief's own definition (docs/architecture-principles.md:92, 'a business rule constrains domain state or a domain decision and holds at every entry point') it is view-model assembly within the Web controller row (docs/architecture-principles.md § Pattern Catalog), not a fresh business-rule-in-controller violation.
- Placement walk: the name-ordered specialty read lands in VetRepository.findSpecialties (VetRepository.java:60-69), mirroring the PetTypeRepository name-ordered lookup the design-block names; the Repository row of the Pattern Catalog assigns persistence-gateway reads to the repository, and @Cacheable rides the existing 'vets' cache created in CacheConfiguration.java with an explicit key distinct from the no-argument findAll() default key.
- Placement walk: presentation rules (full name 'first last', 'none' under a specialty no vet holds) land in src/main/resources/templates/vets/specialtyList.html, mirroring vets/vetList.html line for line in shape (layout fragment, th:each, #{...} keys).
- Scope: the change delivers exactly the six REQ-VET-003 acceptance bullets (docs/prd.md:133-138) and nothing past them — the diff adds only one @GetMapping handler. NG-10 verified: grep -rn 'specialties.html' src/main/resources/templates/ returns no hits, so no navigation entry or cross-link exists and fragments/layout.html is untouched. NG-2 unchanged: no write endpoint added; the /vets handler appears as diff context only.
- Vocabulary: 'specialty directory' is the term in all prose (10 grep hits across docs/prd.md, docs/system-design.md, docs/ubiquitous-language.md, docs/adr/2026-12-16-non-goal-specialty-directory-entry-point.md); the avoided phrases 'Specialty list'/'specialty index' occur only inside the Avoid clause of the ubiquitous-language entry itself (grep -rn over docs/ and templates/). User-facing text reuses existing bundle keys specialties/vets/none (src/main/resources/messages/messages.properties:21-24, present in every bundle the I18nPropertiesSyncTest walk compares); no new keys were added, so REQ-LANG-002 is untouched. Code symbols (showSpecialtyList, listSpecialties, vets/specialtyList) mirror the sibling page's vetList/listVets convention recorded in the design-block.
- Workload fit: the new path is covered by the new § Scale and Load row (docs/system-design.md:120-127, 'Unrecorded, treated as bounded'); the code matches the row's recorded form — one cached JPQL read with ORDER BY in the database, one cached findAll(), JDK Collectors.groupingBy in memory, O(1) map lookups in the template. No N+1: no repository call inside any loop, and Vet.specialties is FetchType.EAGER (Vet.java:38) inside the cached collection. Simplest correct form for an unrecorded-bounded row; nothing hand-written that java.util provides.
- Comments: the single added code comment (VetController.java:70-71) explains WHY grouping is by id — verified against src/main/java/org/springframework/samples/petclinic/model/BaseEntity.java, which declares no equals/hashCode; the findSpecialties Javadoc explains the explicit cache key; both were the rows grading.py conventions-map listed, and both pass the WHY-only rule with no req ids or harness vocabulary.
- Format: ./gradlew checkJavaFormat does not exist in this project (task not found); the project's format gate is Spring Java Format's checkFormatMain/checkFormatTest, which I ran — BUILD SUCCESSFUL, matching the build-pass's 'format' gate check at .scratch/handoff.jsonl line 10.
- Class-exhaustive sweeps: grep -F for findSpecialties/vetsBySpecialtyId/listSpecialties/specialtyList across src/ enumerates only the intended controller, repository, template, and test sites; the changeset (python3 scripts/agent-team/changeset.py --feature REQ-VET-003 --name-only) lists exactly the 8 files git status shows modified/untracked, and all 8 were reviewed (planned checkpoint was after 4 files; the review completed, so this is the final record).

**test-reviewer**

- Coverage trace holds when its tests are read: all 8 named tests exist and pass (build/test-results/test/TEST-org.springframework.samples.petclinic.vet.VetControllerTests.xml: tests=10 failures=0 skipped=0); each of the 6 acceptance criteria and edge cases 1 and 3 maps to a test that proves it per python3 scripts/agent-team/grading.py coverage-map --feature REQ-VET-003.
- Edge case 2's reason verified: docs/system-design.md § Known Defects carries the row 'The machine-readable veterinarian route serves no requirement … withdrawn to the PRD's Superseded list' (docs/prd.md § Superseded), and the diff leaves the /vets handler (VetController.java:82-89) untouched.
- Mocking audit clean: grep -n -e 'verify(' -e 'should(' src/test/java/org/springframework/samples/petclinic/vet/VetControllerTests.java returns no hits; the only double is the @MockitoBean VetRepository the design-block (handoff line 7) names for this boundary; Vet and Specialty instances are real objects.
- NG-10 holds: grep -rn 'specialties.html' src/main matches only the VetController.java:67 @GetMapping; fragments/layout.html, vetList.html and welcome.html carry no link to it and layout.html is absent from the changeset; message keys specialties/vets/none exist in src/main/resources/messages/messages.properties and I18nPropertiesSyncTest passes (2 tests, 0 failures).
- Security surface: the new route is a read-only GET binding no request input; specialtyList.html uses th:text only (grep for th:utext returns no hits), so no new input-validation, error-path, or injection surface, and no secrets or logging were added.
- Test data naming: conventions-map rows walked for the changed test file — 1 construction row (VetControllerTests.java:87 'new Specialty()' inside the aSpecialty helper, the persistence entities' no-arg/setter entry point per the brief's scoped exception) and 34 literal-bearing lines, all role-named constants (RADIOLOGY_ID/SURGERY_ID/DENTISTRY_ID) or the stored-name fixtures the criteria name; no mystery literals.
- Placement and pyramid: the grouping rule sits in VetController, where docs/system-design.md § Package Structure places web-boundary rules and the design-block assigns the grouping; it is exercised at the web layer through the one sanctioned harness (MockMvc @WebMvcTest), and jacoco line coverage for owner/vet/model is 96.7/100/100 against the 80% tripwire.

**doc-reviewer**

- PRD boundary holds for REQ-VET-003: the narrative and Done-when bullets at docs/prd.md:126-141 are behavioral (the /specialties.html route and full-name rendering only, no type or method names, no rationale prose; the NG-10 rationale stays in the linked ADR), checked against .agents/skills/prd-authoring/boundary-rules.md.
- Anchors and ID numbering: the req-vet-003 HTML anchor sits on its own line at docs/prd.md:126; REQ-VET-003 is one past REQ-VET-002 (Superseded list, docs/prd.md:185) and no ID is reused; all 17 REQ IDs cited in docs/system-design.md resolve to anchors in docs/prd.md by grep cross-check, and deprecated REQ-VET-002 is absent from system-design.md.
- Cross-document links resolve: docs/adr/2026-12-16-non-goal-specialty-directory-entry-point.md exists; ../prd.md#non-goals resolves to the Non-Goals heading at docs/prd.md:31; ../prd.md#req-vet-003 to the anchor at docs/prd.md:126; system-design.md#contracts to the Contracts heading at docs/system-design.md:72.
- Contracts rows for the touched types carry REQ-VET-003 (Vet, Specialty, VetRepository, VetController at docs/system-design.md:102-105), matching the new handler in VetController.java and the name-ordered specialty read in VetRepository.java.
- The new ADR follows the non-goal ADR convention in docs/adr/README.md (non-goal- filename infix, Non-goal: NG-10 in Implementation, Accepted status, em-dash reference links), the same shape as docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md, and both of its reference links resolve.
- Ubiquitous language: the Specialty directory entry at docs/ubiquitous-language.md:55 follows the entry format (definition, Relationships, Avoid); grep over docs/ finds no use of the Avoid words specialty list or specialty index outside that entry, and the term spelling matches docs/prd.md:48,128, docs/system-design.md:104, and the ADR title.
- NG-10 is honored in the tree: grep -rn specialties.html src/main/resources/templates/ returns no hits and fragments/layout.html is absent from the change set (git status), so no page links to /specialties.html; the layout nav still lists only /vets.html (fragments/layout.html:51).
- Template wording reuses existing message keys: specialtyList.html renders via the specialties, vets, and none keys, all present in src/main/resources/messages/messages.properties (lines 21, 23, 24), so the REQ-LANG-002 build-time template walk is undisturbed.
- Writing standards in the remaining new prose: sentences within 30 words, no second person, no hard-wrapped lines or hyphen-broken words, tables carry headers and consistent column counts, no version numbers; checked line-by-line over the docs diff plus the new ADR and template (the single prohibited word is flagged as a finding above).

**security-reviewer**

- Fix-delta surface: python3 scripts/agent-team/changeset.py --feature REQ-VET-003 --base-tree fc54944e0fdc0e20dbae379c347d168e4aaa7383 (the round-1 plan tree, .scratch/handoff.jsonl line 11) shows this fix round touches only docs/adr/README.md:75, docs/prd.md:143, docs/system-design.md:126, and src/test/java/org/springframework/samples/petclinic/vet/VetControllerTests.java — VetController.java, VetRepository.java, and templates/vets/specialtyList.html are unchanged since the round-1 approval (.scratch/handoff.jsonl line 16), so the delta adds no new production security surface; my round-1 open findings: none (that record carried findings: []).
- XSS/output escaping: specialtyList.html renders every stored value through th:text only (specialtyList.html:18 th:text="${specialty.name}"; specialtyList.html:21-23 the vet full name and the #{none} label); grep -n -E 'th:utext __ th:href th:src \<script javascript: data:' src/main/resources/templates/vets/specialtyList.html returns no matches (exit 1), so default Thymeleaf escaping stays on with no preprocessing or inline-script surface, pattern-consistent with the sibling vets/vetList.html.
- Injection into data access: grep -rn '@Query' src/main/java/ returns exactly two static query strings (VetRepository.java:68 "SELECT specialty FROM Specialty specialty ORDER BY specialty.name" and PetTypeRepository.java:36); no request-derived value is concatenated into any query anywhere in the change set.
- Request surface / mass assignment: showSpecialtyList (VetController.java:67-81) binds only org.springframework.ui.Model — grep -E '@ModelAttribute @RequestBody setAllowedFields setDisallowedFields @RequestParam' src/main/java/org/springframework/samples/petclinic/vet/VetController.java matches only the pre-existing showVetList @RequestParam at line 47 — and grep -rn -E 'Runtime ProcessBuilder exec\(' over the vet package returns no matches, so the new route has no binding, shell, or process surface.
- Credential and sensitive-data sweep: grep -i -E 'password secret token api[_-]?key private key credential BEGIN AKIA' over the full changeset diff and over the vet package, specialtyList.html, and VetControllerTests.java returns no matches; grep for System.out.println / System.err.println in the same files returns no matches and no logging was added, so nothing new reaches logs, error messages, or URLs.
- Exposed surface and threat model: GET /specialties.html (VetController.java:67) is a read-only GET serving the same public directory data already exposed by /vets.html and /vets; the baseline has no authentication, authorization, or CSRF anywhere (docs/system-design.md § Security Context, line 166, no-auth bullet line 178, recorded as the demonstration framing), so the route widens nothing beyond that baseline. NG-10 holds: grep -rn 'specialties.html' src/main/ matches only the VetController.java:67 mapping, and fragments/layout.html is absent from git status --short, so no navigation entry or cross-link exists. The full-collection, no-pagination render is recorded as linear and bounded in docs/system-design.md § Scale and Load line 126; the round-2 edit to that cell removed the cache-name literal (docs-only, no security effect). Concurrency: the grouping is per-request in the controller with no shared mutable singleton state, and findSpecialties is a read-only @Cacheable read with explicit key 'specialties' (VetRepository.java:66-69).
- Supply chain: build.gradle is untouched (git status --short lists only the 9 planned files, no build file); ./gradlew dependencies --configuration runtimeClasspath --offline resolves Spring Boot 4.1.2 with tools.jackson.core:jackson-databind 3.1.7 and Caffeine, no new artifacts versus the approved baseline. ./gradlew dependencyCheckAnalyze fails with "Task 'dependencyCheckAnalyze' not found in root project 'spring-petclinic'" — no NVD scan runs in this build; that gap is already listed in docs/security-principles.md § Standing Gaps ("No dependency vulnerability scan runs in the build"), so per the security-checks skill it is stated here in one clause and raised as no finding and no recommendation.
- Verified behavior: ./gradlew test --tests 'org.springframework.samples.petclinic.vet.VetControllerTests' -x processTestAot --offline → BUILD SUCCESSFUL; build/test-results/test/TEST-org.springframework.samples.petclinic.vet.VetControllerTests.xml reports tests="9" failures="0" errors="0" — the 7 specialty-directory tests plus the 2 pre-existing vet tests, the 10→9 drop being exactly the redundant direct-URL test the test-reviewer's round-1 autofix (line 19) deleted, with criterion 5 re-pointed to theSpecialtyDirectoryShouldListEverySpecialtyByItsStoredName in the latest build-pass coverage trace (line 29); the deleted model-map assertions left no weaker control, since every replaced assertion now checks rendered HTML content.

**code-quality-reviewer**

- Fix-delta resolution verified (round-1 dissent closed): the test-reviewer's two autofix findings (.scratch/handoff.jsonl line 19) are landed — grep -rn -F -e 'vetsBySpecialtyIdOf' -e 'aDirectRequestToSpecialtiesHtml' -e 'getModelAndView' src/ returns no hits, so the redundant direct-URL test and the model-map helper are gone, the four former helper usages now assert rendered content (VetControllerTests.java:139,146,164,179-184 positional matchesPattern / not(containsString) / occurrence count), and the build-pass coverage trace at line 29 re-points criterion 5 to theSpecialtyDirectoryShouldListEverySpecialtyByItsStoredName; python3 scripts/agent-team/grading.py coverage-map --feature REQ-VET-003 confirms all 6 acceptance criteria and edge cases 1 and 3 trace to defined tests and edge case 2 carries its reason. The doc-reviewer's three blocked findings (line 20) are landed: docs/prd.md:143 now reads 'a veterinarian holding more than one specialty appears under each of them…' (grep -n -F 'several' docs/prd.md → no hits), the docs/system-design.md § Scale and Load row (line 126) no longer carries the  vets  cache literal and reads 'served from the declared veterinarian cache', and docs/adr/README.md:75 appends the 2026-12-16 index row whose link target docs/adr/2026-12-16-non-goal-specialty-directory-entry-point.md exists.
- Placement walk: the fix delta (VetControllerTests.java plus the three doc edits) adds or moves no business rule, so there is no new placement to walk; the round-1 placement approvals stand unchanged — the vet-by-specialty grouping stays in VetController.showSpecialtyList (VetController.java:67-81) per the design-block (handoff line 7) and the Contracts VetController row (docs/system-design.md:104), and the name-ordered specialty read stays in VetRepository.findSpecialties (VetRepository.java:60-71) mirroring PetTypeRepository, @Cacheable on the existing 'vets' cache with explicit key 'specialties'.
- Scope: the change delivers exactly the six REQ-VET-003 acceptance bullets (docs/prd.md:133-138) and nothing past them. NG-10 verified in the tree: grep -rn -F 'specialties.html' src/main/resources/templates/ returns no hits and the only src/main hit is the @GetMapping at VetController.java:67, so no navigation entry or cross-link exists and fragments/layout.html is untouched. NG-2 unchanged: the diff adds one read-only GET handler and touches no write path; the /vets handler appears only as diff context. Vocabulary: the avoided phrases 'specialty list'/'specialty index' occur only inside the Avoid clause of the docs/ubiquitous-language.md:55 entry (grep -rn -i over docs/, src/main/resources/templates/, src/main/java/), prose uses 'specialty directory', and code symbols (showSpecialtyList, listSpecialties, vets/specialtyList) mirror the sibling vetList/listVets convention.
- Workload fit: the new path is covered by the § Scale and Load row (docs/system-design.md:120-127, 'Unrecorded, treated as bounded'), and the code matches the row's recorded form — one cached JPQL read with ORDER BY specialty.name pushed to the database (VetRepository.java:69), one cached findAll() (VetRepository.java:47), JDK Collectors.groupingBy in memory, O(1) map lookups in the template; no repository call inside any loop, so no N+1; nothing hand-written that java.util provides; no performance claim in any comment.
- Comments and Javadoc: grading.py conventions-map lists exactly two added comment rows, both WHY-only and both verified — VetController.java:70-71 explains grouping by specialty id because BaseEntity declares no equals/hashCode (grep -n -E 'equals hashCode' src/main/java/org/springframework/samples/petclinic/model/BaseEntity.java → no hits), and the VetRepository.java:60-65 Javadoc explains the explicit cache key; the changeset sweep grep -n -E 'TODO FIXME several' over the full diff returns no hits, so no requirement ids, harness vocabulary, or narration comments were added.
- Template and checklist: specialtyList.html renders every stored value through th:text only (grep -rn -F 'th:utext' src/main/resources/templates/ → no hits), the full-name expression mirrors vets/vetList.html:18, the charset comes from fragments/layout.html:8 (\<meta charset="utf-8">) via the shared layout fragment, and all wording reuses existing bundle keys vets/specialties/none (src/main/resources/messages/messages.properties:21,23,24), so the REQ-LANG-002 template walk is undisturbed. Naming follows the sibling conventions (showSpecialtyList/findSpecialties/listSpecialties beside showVetList/findAll/listVets); constructor injection unchanged.
- Format and build: ./gradlew checkJavaFormat → 'Task not found in root project spring-petclinic' (captured; not this project's gate), the project's format gate ./gradlew checkFormatMain checkFormatTest → BUILD SUCCESSFUL, and ./gradlew compileJava → BUILD SUCCESSFUL, matching the build-pass gate_checks_run at line 29.

**test-reviewer**

- Round-1 autofix findings resolved: grep -rn 'aDirectRequest vetsBySpecialtyIdOf' src/test/ returns no hits — the redundant direct-URL test is deleted and the vetsBySpecialtyIdOf helper is gone; the four former map-based assertions are now rendered-content assertions (matchesPattern at VetControllerTests.java:139,164,172,179-180 plus the occurrence count at 182-185). The build-pass at .scratch/handoff.jsonl line 29 re-points criterion 5 to theSpecialtyDirectoryShouldListEverySpecialtyByItsStoredName, whose session-less mockMvc GET (VetControllerTests.java:124-131) is exactly a direct request made without opening any other page.
- Coverage trace holds when its tests are read: python3 scripts/agent-team/grading.py coverage-map --feature REQ-VET-003 maps all 6 acceptance criteria and edge cases 1 and 3 to tests that exist, are enabled @Test methods, and pass — build/test-results/test/TEST-org.springframework.samples.petclinic.vet.VetControllerTests.xml reports tests="9" failures="0" errors="0" skipped="0" with all 7 specialty-directory test names present; edge case 2's reason holds (docs/prd.md Superseded list and docs/system-design.md § Known Defects; the /vets handler appears as diff context only, untouched).
- Dynamic run: ./gradlew test jacocoTestReport → BUILD SUCCESSFUL; suite totals 83 tests, 0 failures, 4 skips (pre-existing docker-gated MySQL/Postgres suites); vet package jacoco LINE 41 covered / 0 missed (100%, above the 80% tripwire in docs/testing-principles.md § Coverage).
- Mocking audit clean: grep -n -e 'verify(' -e 'should(' on the changed test file returns no hits; the only double is the @MockitoBean VetRepository the design-block (.scratch/handoff.jsonl line 26) names for this boundary; Vet and Specialty instances are real objects built in james()/helen()/aSpecialty().
- Naming and structure: all 7 new tests follow the brief's the{Subject}Should{Outcome} school and the layout floor test_name_pattern '^[a-z][A-Za-z0-9_]*$' in scripts/layout.toml; bodies are straight-line MockMvc chains matching the host file's own convention (showVetListHtml), one behavior per test, no branching or loops.
- Test data naming and construction: conventions-map walked for the changed file — 1 construction row (new Specialty() at VetControllerTests.java:85 inside the aSpecialty named default, the brief's scoped persistence-entity exception in docs/testing-principles.md § Test Data Construction) and 30 literal-bearing lines, all role-named constants (RADIOLOGY_ID/SURGERY_ID/DENTISTRY_ID), the route literal /specialties.html, the view name, or the stored-name and PRD-example fixtures ("Helen Leary") the criteria name; no mystery literals.
- Placement and pyramid: the grouping rule sits in VetController.showSpecialtyList (VetController.java:67-81) where docs/system-design.md § Package Structure and the design-block assign web-boundary rules; it is exercised at the web layer through the one sanctioned harness (@WebMvcTest MockMvc); no production helper was widened for the tests.
- NG-10 holds: grep -rn 'specialties.html' src/main/resources/templates/ returns no hits and fragments/layout.html is absent from the change set (git status --short), so no navigation entry or cross-link exists; NG-2 unchanged — no write endpoint was added.
- Security surface: specialtyList.html renders through th:text only (grep -n -E 'th:utext \<script javascript:' returns no hits), the new GET binds no request input (only org.springframework.ui.Model), and no secrets or logging were added.
- Parallel round-1 doc fixes verified in the tree: docs/prd.md:143 now reads "more than one specialty", the docs/system-design.md § Scale and Load row says "the declared veterinarian cache" without the  vets  literal, and docs/adr/README.md:75 carries the 2026-12-16 index row linking the NG-10 ADR.

**doc-reviewer**

- Round-1 blocked findings are resolved in the working tree, each verified by grep: docs/prd.md:143 now reads 'A veterinarian holding more than one specialty appears under each of them on the specialty directory page' and grep -F 'several' over docs/*.md and docs/adr/*.md returns no hit in this slice's docs; docs/system-design.md:126 reads 'served from the declared veterinarian cache' and grep -F for the backticked vets cache literal over docs/system-design.md returns no hit; docs/adr/README.md:75 carries the 2026-12-16 index row and every file under docs/adr/ has exactly one index row (ls docs/adr/*.md cross-grepped against README.md, 11 of 11).
- PRD boundary holds for REQ-VET-003 (docs/prd.md:126-143) per .agents/skills/prd-authoring/boundary-rules.md: the narrative is behavioral with no type, method, or variable names (the backticked /specialties.html at docs/prd.md:128 and 137 is the owner's own intake wording), no rationale prose (the NG-10 rationale stays in the linked ADR), the anchor sits at docs/prd.md:126, and the ID takes the number after REQ-VET-002 in the Superseded list with no reuse.
- Cross-document coherence: all 16 REQ IDs cited in docs/system-design.md resolve to anchors in docs/prd.md (REQ-pattern grep over system-design.md vs the id= anchor grep over prd.md), deprecated REQ-VET-002 is absent from system-design.md, and the Contracts rows for Vet, Specialty, VetRepository, and VetController (docs/system-design.md:100,101,103,104) carry REQ-VET-003 and match the code (VetController.java:67-80, VetRepository.java:60-71); the Scale and Load row (docs/system-design.md:126) matches the handler's form (cached findAll, in-memory grouping, one-page render) and names the cache without its literal.
- Links and ADR conventions resolve: docs/adr/2026-12-16-non-goal-specialty-directory-entry-point.md follows the non-goal convention (non-goal- filename infix, Non-goal: NG-10 in Implementation at its line 26, Status Accepted, em-dash reference separators at lines 28-29); its links to ../prd.md#non-goals and ../prd.md#req-vet-003 resolve to the Non-Goals heading (docs/prd.md:31) and the anchor (docs/prd.md:126); the NG-10 row and preamble links in docs/prd.md:35 and 48 point at ADR files that exist.
- Vocabulary: 'specialty directory' is the term at docs/prd.md:48,128,133,137,143, docs/system-design.md:104, docs/adr/README.md:75, the ADR title, and the canonical entry docs/ubiquitous-language.md:55; grep -i -F for 'specialty list' and 'specialty index' over docs/ and src/main/resources/templates/ hits only that entry's own Avoid clause.
- NG-10 honored and NG-2 unchanged in the tree: grep -F 'specialties.html' over src/main/resources/templates/ returns no hits, fragments/layout.html is absent from the changeset and from git status, VetController.java carries only @GetMapping handlers, and the PRD NG-2 row is untouched by the diff.
- Template and tests agree with the six REQ-VET-003 Done-when bullets (docs/prd.md:133-138): specialtyList.html renders specialty.name and firstName + ' ' + lastName through th:text and reuses the message keys specialties, vets, none (src/main/resources/messages/messages.properties:21,23,24) with the #{none} branch for a specialty no veterinarian holds; the build-pass coverage trace at .scratch/handoff.jsonl line 29 names seven tests, all defined in VetControllerTests.java:124,135,143,150,160,168,176, and the deleted direct-URL test is gone.
- Writing standards on every added line of the 9-file changeset (382-line diff): the prohibited-word list from documentation-standards.md returns zero hits, no above/below/previous relative references, no version numbers, and tables carry headers with consistent column counts.

</details>

## Where the time went

Seconds per agent role, in the order the roles first started. **Model** is a session's span less its tool calls. Roles run beside one another and a parent waits for its agents, so the columns add up to more than the run's elapsed time.

| agent | sessions | requests | model | build and test | handoff | other tools | waiting | output tokens | timed | reasoning | median | 90% | histogram<br>0.35 to 256 s<br>`··1······10····100·`<br>`··│······│······│··` | failed requests | failed tool calls |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---|---:|---:|
| `(parent)` | 1 | 34 | 6m 47s | 0.0s | 2.1s | 3.6s | 51m 2s | 11,660 | 16% | — | — | — | — | — | 0 |
| `pipeline-coordinator` | 1 | 4 | 21s | 0.0s | 0.2s | 0.2s | 0.0s | 1,280 | 94% | 39% | — | — | `···█·█····█········` | — | 1 |
| `product-requirements-expert` | 2 | 32 | 6m 54s | 0.0s | 1.2s | 1.2s | 0.0s | 36,701 | 98% | 81% | 7.6s | 22s | `···▂▃▅▄▄▄█▄▃▂··▂▂··` | — | 7 |
| `system-design-expert` | 2 | 67 | 10m 24s | 0.0s | 1.8s | 3.1s | 0.0s | 54,004 | 99% | 74% | 5.9s | 25s | `···▄▃▇▅▆█▅▄▃▅▂·····` | — | 7 |
| `feature-implementer-routine` | 2 | 81 | 13m 12s | 8m 2s | 3.5s | 5.0s | 0.0s | 62,150 | 99% | 77% | 4.3s | 16s | `····▃▇█▆▄▅▄▂▁·▂▂▁··` | — | 11 |
| `code-quality-reviewer` | 2 | 52 | 7m 28s | 13s | 1.3s | 3.8s | 0.0s | 40,482 | 100% | 76% | 5.9s | 24s | `···▅▆█▃▃█▄▆▃▄▃·····` | — | 8 |
| `test-reviewer` | 2 | 33 | 6m 38s | 1m 21s | 0.4s | 3.7s | 0.0s | 33,521 | 97% | 81% | 4.3s | 31s | `···▂▇███▄▂▂▄▅▂▂▂···` | — | 7 |
| `security-reviewer` | 2 | 36 | 4m 6s | 51s | 0.6s | 3.3s | 0.0s | 20,703 | 99% | 69% | 4.4s | 17s | `···▃▄█▃▃▆▅▂▃·▂·····` | — | 7 |
| `doc-reviewer` | 2 | 47 | 12m 28s | 0.0s | 1.4s | 3.5s | 0.0s | 70,243 | 98% | 88% | 7.6s | 50s | `··▂▆▆██·▅██▅▂▃▂▆···` | — | 7 |
| `change-grader` | 1 | 15 | 1m 44s | 0.0s | 0.6s | 1.4s | 0.0s | 9,008 | 99% | 52% | 2.8s | 11s | `····▆█▅·▅▅····▃····` | — | 2 |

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

- harness `v0.6.5` (tag) on the copy channel, for Mistral Vibe; time limit 120 min
- model requested `mistral-large-4-0`; models used: mistral-large-4-0
- SUT `woditschka/spring-petclinic` at `783043a025ce` (branch `agent-team`)
- task fingerprint `dfad163fa162236e` · `vibe 3.2.3`

Generated by `evals/summarize.py` from this folder's records — regenerate rather than edit.
