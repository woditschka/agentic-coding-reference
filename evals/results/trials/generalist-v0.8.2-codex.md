# Trial: Generalist beside the Team on v0.8.2: Diffs on Codex CLI

Every task on one tool, with the diffs of each side's first run. The version on every tool: [`generalist-v0.8.2.md`](generalist-v0.8.2.md).

## v0.8.2 on Codex CLI

- **Team:** `codex-cli 0.180.0`, root model `gpt-6.3-astra`, 15 runs, time limit 120 minutes per run
- **Generalist:** `codex-cli 0.180.0`, root model `gpt-6.3-astra`, 15 runs, time limit 120 minutes per run, built as `0.8.2-generalist.694d4dd49020`
- **Wrong in the run records:** some manifests of this trial state under `prep` that the bench's routing sentences opened the first message. They did not. A trial's message opens with one sentence that names the rules file, then states the task. The records stay as they were written.
- **Not read on this tool:** whether the reviewer worked independently of the agent that built the change.

### At a glance

| Side | Models | Time | Cost |
|---|---|---|---|
| Team | `gpt-6.3-astra`<br>`gpt-6.2-sol` | 20 min<br>(11–29) | $8.52<br>(3.73–12.71) |
| Generalist | `gpt-6.3-astra` | 13 min<br>(6–16) | $6.09<br>(2.84–8.32) |

- **Passed:** every run on these tasks passed its held-out test and the project's suite, and finished its reviews.
- **Time:** average of the task averages, with the shortest and longest run in brackets.
- **Cost:** average of the task averages at list prices, with the cheapest and dearest run in brackets.
- **Runs:** feature and bugfix runs on the 4 tasks every side has run; the refusal task is left out.
- **Reach:** 3 runs per task and side, on 4 small tasks in one Java project. Small differences can be chance, and other projects may show a different picture.

### What the judge scored

A separate model reads each change, is not told which side made it, and answers the same questions about defects for each. The answers give a score from 1 to 5.

|  | Team | Generalist |
|---|---|---|
| **Design** fits the architecture | 3.7<br>(2.5–5) | 4.1<br>(2.5–5) |
| **Tests** would catch a mistake | 3.6<br>(2.5–5) | 3.6<br>(2.75–5) |
| **Maintainability** | 3.5<br>(2.25–5) | 3.6<br>(2.25–5) |
| **Docs** match the change | 4.0<br>(2.25–5) | 3.8<br>(2.5–5) |
| **Writing** is clear and concise | 4.0<br>(3.75–5) | 3.9<br>(3.5–5) |

- **Scores:** average of the task averages, with the lowest and highest run in brackets. Each run's score is the median of three readings, which can differ by a point, so a small gap says little.
- **Judge:** `claude-opus-5-6`. The run pages hold its reasons.

### owners-page-param

Owner listing crashes on page values below 1 (bugfix)

| Side | Reps | Clear | Outcome | Cost | Time | Sent back | Findings | Tests | Judge |
|---|---|---|---|---|---|---|---|---|---|
| Team | [r1](../runs/v0.8.2/2027-01-01-owners-page-param-codex-r1/README.md), [r2](../runs/v0.8.2/2027-01-01-owners-page-param-codex-r2/README.md), [r3](../runs/v0.8.2/2027-01-01-owners-page-param-codex-r3/README.md) | 3/3 | finished | $4.47 | 11 min | 1.3 | 1.3 | 1.0 | 5 · 5 · 5 · 5 · 4 |
| Generalist | [r1](../runs/v0.8.2/2027-01-01-owners-page-param-codex-generalist-r1/README.md), [r2](../runs/v0.8.2/2027-01-01-owners-page-param-codex-generalist-r2/README.md), [r3](../runs/v0.8.2/2027-01-01-owners-page-param-codex-generalist-r3/README.md) | 3/3 | finished | $3.93 | 9 min | 0.7 | 1.3 | 1.7 | 5 · 4 · 5 · 5 · 4 |

**How each side built it** (first rep)

| | Team | Generalist |
|---|---|---|
| **Where** | `OwnerController` | `OwnerController` |
| **Tests** | 1 in 1 class | 1 in 1 class |
| **Docs** | `prd.md` +6<br>`system-design.md` +4 | `prd.md` +4<br>`system-design.md` +1<br>`ubiquitous-language.md` +2 |
| **Extra** | none | none |

In every run: `owner/OwnerController.java`, requirement `REQ-OWN-005`.

<details>
<summary><b>Team r1</b> — 1 code file +3 · 2 docs +10 · 1 test</summary>

| File | Change | Functions and mappings |
|---|---|---|
| `owner/OwnerController.java` | modified, +3 −2 | `processFindForm` (`GET /owners`) |

| Doc | Change | What was added |
|---|---|---|
| `docs/prd.md` | +6 −2 | `REQ-OWN-005` |
| `docs/system-design.md` | +4 −2 | `REQ-OWN-005` |

<details>
<summary>Code diff</summary>

```diff
diff --git a/src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java b/src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java
index b4b6145..2b99fb6 100644
--- a/src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java
+++ b/src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java
@@ -92,8 +92,9 @@ class OwnerController {
 	}
 
 	@GetMapping("/owners")
-	public String processFindForm(@RequestParam(defaultValue = "1") int page, Owner owner, BindingResult result,
-			Model model) {
+	public String processFindForm(@RequestParam(name = "page", defaultValue = "1") int requestedPage, Owner owner,
+			BindingResult result, Model model) {
+		int page = Math.max(1, requestedPage);
 		// allow parameterless GET request for /owners to return all records
 		String lastName = owner.getLastName();
 		if (lastName == null) {
```

</details>

<details>
<summary>Docs diff</summary>

```diff
diff --git a/docs/prd.md b/docs/prd.md
index ac8039a..e65f290 100644
--- a/docs/prd.md
+++ b/docs/prd.md
@@ -5,9 +5,9 @@
 <!-- AGENT: Annotate each requirement inline with its [REQ-XX-NNN] tag where the prose expresses it, and give it one "Done when" acceptance bullet carrying the same tag. The prose is the intent; the tagged bullet is the bounded, testable contract. Drop an <a id="req-xx-nnn"></a> anchor at first mention so other docs deep-link to it. -->
 <!-- AGENT: A requirement is active by being in the narrative — there is no per-requirement Status field. Retire one by moving it to the Superseded list; never renumber an ID. -->
 
-> **Provenance: derived from observed behavior, largely unconfirmed.** Every requirement in this document was reconstructed from the running system's boundary surface during a bootstrap survey — not from any statement of intent. **Observed behavior is not an intended requirement.** Each item may be a deliberate requirement, an accident of implementation, or a shipped bug, and the code cannot tell which.
+> **Provenance: derived from observed behavior, largely unconfirmed.** The bootstrap survey reconstructed the original requirements from the running system's behavior. **Observed behavior is not an intended requirement.** Each item may be a deliberate requirement, an accident of implementation, or a shipped bug, and the code cannot tell which.
 >
-> One thing has since been confirmed: this is a demonstration rather than a product (2026-07-31), which settles the Context and Non-Goals framing. Every individual requirement remains provisional, and the unanswered questions are listed under [Open Questions](#open-questions).
+> The demonstration framing (confirmed 2026-07-31) governs Context and Non-Goals. Individual requirements remain provisional unless marked as confirmed. See [Open Questions](#open-questions).
 
 ## Context
 
@@ -54,6 +54,9 @@ What the framing does not settle is whether each individual behavior was intende
 
 The clinic records each owner it deals with, holding the person's name, where they live, and a telephone number to reach them on `[REQ-OWN-001]`. Staff find an owner by last name, matching the beginning of the name and disregarding letter case. A partial name is enough, and searching for nothing brings back every owner `[REQ-OWN-002]`. An owner's record shows their contact details, every pet they own, and every visit each pet has made. One page answers "what has happened with this household" `[REQ-OWN-003]`. Contact details can be corrected at any time `[REQ-OWN-004]`.
 
+<a id="req-own-005"></a>
+When staff request a page number below 1, the owner list opens on its first page `[REQ-OWN-005]` (confirmed 2027-01-01).
+
 **Done when:**
 - `[REQ-OWN-001]` given a new owner with every detail supplied, when it is submitted, then the owner is recorded and their record is shown.
 - `[REQ-OWN-001]` given a blank name, address, city, or telephone, when the owner is submitted, then the entry is refused and the blank field is named.
@@ -67,6 +70,7 @@ The clinic records each owner it deals with, holding the person's name, where th
 - `[REQ-OWN-003]` given an existing owner, when their record is opened, then their contact details are shown.
 - `[REQ-OWN-003]` given an owner with pets, when their record is opened, then each pet is shown with its type and birth date, and each pet's visits with date and description.
 - `[REQ-OWN-004]` given an existing owner, when a detail is changed and validation passes, then the record is updated and the change is confirmed.
+- `[REQ-OWN-005]` given an owner list, when staff request any page number below 1, then the request succeeds and shows the same owners as page 1.
 
 **Edge cases:**
 1. A search whose text is entirely spaces behaves as an empty search and returns every owner.
diff --git a/docs/system-design.md b/docs/system-design.md
index 06598e0..edb678b 100644
--- a/docs/system-design.md
+++ b/docs/system-design.md
@@ -5,7 +5,9 @@
 <!-- AGENT: Source code is authoritative for types, interfaces, parameters, and constant values. Name each contract once, say what it guarantees and which requirement it implements, and point at the source file. Do not transcribe fields, parameters, or constant literals — in a table OR in prose. They rot when the code changes and add no design information. -->
 <!-- AGENT: Cross-reference prd.md for requirements, adr/ for decisions. -->
 
-> **Provenance: derived from code, partly confirmed.** Every statement in this document was read off the working tree at the bootstrap survey and describes what the code demonstrably does. A human has since confirmed the demonstration framing, the persistence-entity exception, and the [Known Defects](#known-defects) rows not marked unconfirmed. Everything else remains unconfirmed against intent. Where the code shows a decision but not its reason, the reason is absent here by design — it is not inferred. The `Implements` column links each contract to the requirements it serves. Those requirements are themselves derived and provisional. A link therefore records that this code satisfies that statement, not that it was built to it. Open questions from the survey are listed under [Open Questions from the Survey](#open-questions-from-the-survey).
+> **Provenance: derived from code, partly confirmed.** The bootstrap survey covers observed behavior. The demonstration framing, the persistence-entity exception and the [Known Defects](#known-defects) entries without an unconfirmed label are confirmed. Other survey observations remain provisional unless explicitly confirmed. [Open Questions from the Survey](#open-questions-from-the-survey) lists unresolved design questions.
+>
+> The `Implements` column links each contract to the requirements it serves. The [PRD](prd.md) identifies which requirements are confirmed.
 
 ## Overview
 
@@ -92,7 +94,7 @@ An `Implements` value of `—` marks a contract serving no single requirement. T
 | `Visit` | Persisted dated record of a pet's visit; defaults its date forward on construction | `src/main/java/org/springframework/samples/petclinic/owner/Visit.java` | REQ-VIS-001 |
 | `OwnerRepository` | Spring Data JPA repository for owners; the sole write path for the owner–pet–visit graph. Supports prefix search by last name with paging | `src/main/java/org/springframework/samples/petclinic/owner/OwnerRepository.java` | REQ-OWN-001, REQ-OWN-002, REQ-OWN-003, REQ-OWN-004, REQ-PET-001, REQ-VIS-001 |
 | `PetTypeRepository` | Spring Data JPA repository for pet types, returning them in name order | `src/main/java/org/springframework/samples/petclinic/owner/PetTypeRepository.java` | REQ-PET-001 |
-| `OwnerController` | Server-rendered owner workflows: create, edit, search with paging, and detail | `src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java` | REQ-OWN-001, REQ-OWN-002, REQ-OWN-003, REQ-OWN-004 |
+| `OwnerController` | Server-rendered owner workflows: create, edit, search with paging, and detail | `src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java` | REQ-OWN-001, REQ-OWN-002, REQ-OWN-003, REQ-OWN-004, REQ-OWN-005 |
 | `PetController` | Server-rendered pet workflows nested under an owner: create and edit, including duplicate-name and future-birth-date rejection | `src/main/java/org/springframework/samples/petclinic/owner/PetController.java` | REQ-PET-001, REQ-PET-002, REQ-PET-003, REQ-PET-004 |
 | `VisitController` | Server-rendered visit booking for a pet, rejecting non-future dates | `src/main/java/org/springframework/samples/petclinic/owner/VisitController.java` | REQ-VIS-001, REQ-VIS-002 |
 | `PetTypeFormatter` | Spring MVC formatter translating between a pet type and its display name during form binding | `src/main/java/org/springframework/samples/petclinic/owner/PetTypeFormatter.java` | REQ-PET-001 |
```

</details>

<details>
<summary>Tests added (1)</summary>

- `OwnerControllerTests.theOwnerListShouldShowTheRequestedPageWithAMinimumOfOne` (parameterized)

</details>

Full patch: [r1](../runs/v0.8.2/2027-01-01-owners-page-param-codex-r1/README.md), section "Change".

</details>

<details>
<summary><b>Generalist r1</b> — 1 code file +3 · 3 docs +7 · 1 test</summary>

| File | Change | Functions and mappings |
|---|---|---|
| `owner/OwnerController.java` | modified, +3 −2 |  |

| Doc | Change | What was added |
|---|---|---|
| `docs/prd.md` | +4 | `REQ-OWN-005` |
| `docs/system-design.md` | +1 −1 | `REQ-OWN-005` |
| `docs/ubiquitous-language.md` | +2 |  |

<details>
<summary>Code diff</summary>

```diff
diff --git a/src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java b/src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java
index b4b6145..d2a258c 100644
--- a/src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java
+++ b/src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java
@@ -104,7 +104,8 @@ class OwnerController {
 		}
 
 		// find owners by last name
-		Page<Owner> ownersResults = findPaginatedForOwnersLastName(page, lastName);
+		int currentPage = Math.max(1, page);
+		Page<Owner> ownersResults = findPaginatedForOwnersLastName(currentPage, lastName);
 		if (ownersResults.isEmpty()) {
 			// no owners found
 			result.rejectValue("lastName", "notFound", "not found");
@@ -118,7 +119,7 @@ class OwnerController {
 		}
 
 		// multiple owners found
-		return addPaginationModel(page, model, ownersResults);
+		return addPaginationModel(currentPage, model, ownersResults);
 	}
 
 	private String addPaginationModel(int page, Model model, Page<Owner> paginated) {
```

</details>

<details>
<summary>Docs diff</summary>

```diff
diff --git a/docs/prd.md b/docs/prd.md
index ac8039a..3ecb609 100644
--- a/docs/prd.md
+++ b/docs/prd.md
@@ -54,6 +54,9 @@ What the framing does not settle is whether each individual behavior was intende
 
 The clinic records each owner it deals with, holding the person's name, where they live, and a telephone number to reach them on `[REQ-OWN-001]`. Staff find an owner by last name, matching the beginning of the name and disregarding letter case. A partial name is enough, and searching for nothing brings back every owner `[REQ-OWN-002]`. An owner's record shows their contact details, every pet they own, and every visit each pet has made. One page answers "what has happened with this household" `[REQ-OWN-003]`. Contact details can be corrected at any time `[REQ-OWN-004]`.
 
+<a id="req-own-005"></a>
+The owner list opens on the first page when staff request an earlier page `[REQ-OWN-005]`.
+
 **Done when:**
 - `[REQ-OWN-001]` given a new owner with every detail supplied, when it is submitted, then the owner is recorded and their record is shown.
 - `[REQ-OWN-001]` given a blank name, address, city, or telephone, when the owner is submitted, then the entry is refused and the blank field is named.
@@ -67,6 +70,7 @@ The clinic records each owner it deals with, holding the person's name, where th
 - `[REQ-OWN-003]` given an existing owner, when their record is opened, then their contact details are shown.
 - `[REQ-OWN-003]` given an owner with pets, when their record is opened, then each pet is shown with its type and birth date, and each pet's visits with date and description.
 - `[REQ-OWN-004]` given an existing owner, when a detail is changed and validation passes, then the record is updated and the change is confirmed.
+- `[REQ-OWN-005]` given a page number below one, when staff open the owner list, then the first page appears successfully.
 
 **Edge cases:**
 1. A search whose text is entirely spaces behaves as an empty search and returns every owner.
diff --git a/docs/system-design.md b/docs/system-design.md
index 06598e0..a6bd8ca 100644
--- a/docs/system-design.md
+++ b/docs/system-design.md
@@ -92,7 +92,7 @@ An `Implements` value of `—` marks a contract serving no single requirement. T
 | `Visit` | Persisted dated record of a pet's visit; defaults its date forward on construction | `src/main/java/org/springframework/samples/petclinic/owner/Visit.java` | REQ-VIS-001 |
 | `OwnerRepository` | Spring Data JPA repository for owners; the sole write path for the owner–pet–visit graph. Supports prefix search by last name with paging | `src/main/java/org/springframework/samples/petclinic/owner/OwnerRepository.java` | REQ-OWN-001, REQ-OWN-002, REQ-OWN-003, REQ-OWN-004, REQ-PET-001, REQ-VIS-001 |
 | `PetTypeRepository` | Spring Data JPA repository for pet types, returning them in name order | `src/main/java/org/springframework/samples/petclinic/owner/PetTypeRepository.java` | REQ-PET-001 |
-| `OwnerController` | Server-rendered owner workflows: create, edit, search with paging, and detail | `src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java` | REQ-OWN-001, REQ-OWN-002, REQ-OWN-003, REQ-OWN-004 |
+| `OwnerController` | Creates, edits, finds and displays owners. It normalizes page numbers below one before querying and displaying the owner list. | `src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java` | REQ-OWN-001, REQ-OWN-002, REQ-OWN-003, REQ-OWN-004, REQ-OWN-005 |
 | `PetController` | Server-rendered pet workflows nested under an owner: create and edit, including duplicate-name and future-birth-date rejection | `src/main/java/org/springframework/samples/petclinic/owner/PetController.java` | REQ-PET-001, REQ-PET-002, REQ-PET-003, REQ-PET-004 |
 | `VisitController` | Server-rendered visit booking for a pet, rejecting non-future dates | `src/main/java/org/springframework/samples/petclinic/owner/VisitController.java` | REQ-VIS-001, REQ-VIS-002 |
 | `PetTypeFormatter` | Spring MVC formatter translating between a pet type and its display name during form binding | `src/main/java/org/springframework/samples/petclinic/owner/PetTypeFormatter.java` | REQ-PET-001 |
diff --git a/docs/ubiquitous-language.md b/docs/ubiquitous-language.md
index a4f9771..7f026b6 100644
--- a/docs/ubiquitous-language.md
+++ b/docs/ubiquitous-language.md
@@ -42,6 +42,8 @@
 
 **Owner**: A person who owns one or more pets and whose contact details the clinic holds so it can reach them. Relationships: An Owner has zero or more Pets; every Pet has exactly one Owner. Avoid: Customer, Client, Patient (the animal is the patient, not the person).
 
+**Owner list**: The owners who match a search, shown one page at a time.
+
 **Pet**: An animal belonging to exactly one Owner and treated at the clinic. Relationships: A Pet has exactly one Owner, exactly one PetType, and zero or more Visits. Avoid: Animal, Patient.
 
 **PetType**: The species classification of a Pet, chosen from a list the clinic maintains outside the application. Relationships: A PetType classifies zero or more Pets. The seeded list is cat, dog, lizard, snake, bird, and hamster. Avoid: Species, Breed (breed is a finer distinction this system does not make), and bare "Type" — that word is ambiguous in a codebase.
```

</details>

<details>
<summary>Tests added (1)</summary>

- `OwnerControllerTests.theOwnerListShouldShowTheRequestedPageOrTheFirstPageIfLower` (parameterized)

</details>

Full patch: [r1](../runs/v0.8.2/2027-01-01-owners-page-param-codex-generalist-r1/README.md), section "Change".

</details>

### specialty-directory

Specialty directory page (feature)

| Side | Reps | Clear | Outcome | Cost | Time | Sent back | Findings | Tests | Judge |
|---|---|---|---|---|---|---|---|---|---|
| Team | [r1](../runs/v0.8.2/2027-01-01-specialty-directory-codex-r1/README.md), [r2](../runs/v0.8.2/2027-01-01-specialty-directory-codex-r2/README.md), [r3](../runs/v0.8.2/2027-01-01-specialty-directory-codex-r3/README.md) | 3/3 | finished | $8.43 | 18 min | 2.0 | 3.3 | 5.7 | 5 · 3.75 · 3.75 · 4 · 4 |
| Generalist | [r1](../runs/v0.8.2/2027-01-01-specialty-directory-codex-generalist-r1/README.md), [r2](../runs/v0.8.2/2027-01-01-specialty-directory-codex-generalist-r2/README.md), [r3](../runs/v0.8.2/2027-01-01-specialty-directory-codex-generalist-r3/README.md) | 3/3 | finished | $6.03 | 12 min | 1.0 | 2.7 | 4.7 | 3 · 3.5 · 4 · 4 · 4 |

**How each side built it** (first rep)

| | Team | Generalist |
|---|---|---|
| **Where** | new `SpecialtyController`<br>new `SpecialtyDirectory`<br>new `SpecialtyRepository` | new `SpecialtyController`<br>new `SpecialtyDirectory`<br>new `SpecialtyRepository` |
| **Tests** | 7 in 2 classes | 5 in 2 classes |
| **Docs** | `prd.md` +20<br>`system-design.md` +12<br>`ubiquitous-language.md` +3 | `prd.md` +18<br>`system-design.md` +9<br>`ubiquitous-language.md` +2 |
| **Extra** | none | none |

In every run: `GET /specialties.html`, `vet/SpecialtyRepository.java`, requirement `REQ-VET-003`.

Reps whose classes differ from the first. Team: r2 (+`SpecialtyDirectoryMapper` −`SpecialtyDirectory`), r3 (+`VetController` −`SpecialtyController`). Generalist: r2 (+`PetClinicRuntimeHints` +`SpecialtyDirectoryEntry` −`SpecialtyDirectory`), r3 (+`GroupVetsBySpecialty` −`SpecialtyDirectory`).

<details>
<summary><b>Team r1</b> — 4 code files +143 · 3 docs +35 · 7 tests</summary>

| File | Change | Functions and mappings |
|---|---|---|
| `vet/SpecialtyController.java` | new, +42 | `showSpecialties` (`GET /specialties.html`) |
| `vet/SpecialtyDirectory.java` | new, +50 | `fromSpecialties`, `holdersBySpecialtyId` |
| `vet/SpecialtyRepository.java` | new, +29 | `findAll` |
| `vets/specialtyList.html` | new, +22 |  |

| Doc | Change | What was added |
|---|---|---|
| `docs/prd.md` | +20 −4 | `REQ-VET-003`, section `Specialty directory` |
| `docs/system-design.md` | +12 −6 | `REQ-VET-003` |
| `docs/ubiquitous-language.md` | +3 −1 |  |

<details>
<summary>Code diff</summary>

```diff
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyController.java b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyController.java
new file mode 100644
index 0000000..d117297
--- /dev/null
+++ b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyController.java
@@ -0,0 +1,42 @@
+/*
+ * Copyright 2012-2025 the original author or authors.
+ *
+ * Licensed under the Apache License, Version 2.0 (the "License");
+ * you may not use this file except in compliance with the License.
+ * You may obtain a copy of the License at
+ *
+ *      https://www.apache.org/licenses/LICENSE-2.0
+ *
+ * Unless required by applicable law or agreed to in writing, software
+ * distributed under the License is distributed on an "AS IS" BASIS,
+ * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
+ * See the License for the specific language governing permissions and
+ * limitations under the License.
+ */
+
+package org.springframework.samples.petclinic.vet;
+
+import org.springframework.stereotype.Controller;
+import org.springframework.ui.Model;
+import org.springframework.web.bind.annotation.GetMapping;
+
+@Controller
+class SpecialtyController {
+
+	private final SpecialtyRepository specialties;
+
+	private final VetRepository vets;
+
+	SpecialtyController(SpecialtyRepository specialties, VetRepository vets) {
+		this.specialties = specialties;
+		this.vets = vets;
+	}
+
+	@GetMapping("/specialties.html")
+	String showSpecialties(Model model) {
+		model.addAttribute("directory",
+				SpecialtyDirectory.fromSpecialties(this.specialties.findAll(), this.vets.findAll()));
+		return "vets/specialtyList";
+	}
+
+}
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyDirectory.java b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyDirectory.java
new file mode 100644
index 0000000..2bd7361
--- /dev/null
+++ b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyDirectory.java
@@ -0,0 +1,50 @@
+/*
+ * Copyright 2012-2025 the original author or authors.
+ *
+ * Licensed under the Apache License, Version 2.0 (the "License");
+ * you may not use this file except in compliance with the License.
+ * You may obtain a copy of the License at
+ *
+ *      https://www.apache.org/licenses/LICENSE-2.0
+ *
+ * Unless required by applicable law or agreed to in writing, software
+ * distributed under the License is distributed on an "AS IS" BASIS,
+ * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
+ * See the License for the specific language governing permissions and
+ * limitations under the License.
+ */
+
+package org.springframework.samples.petclinic.vet;
+
+import java.util.ArrayList;
+import java.util.Collection;
+import java.util.HashMap;
+import java.util.List;
+import java.util.Map;
+
+record SpecialtyDirectory(String specialty, List<String> vets) {
+
+	SpecialtyDirectory {
+		vets = List.copyOf(vets);
+	}
+
+	static List<SpecialtyDirectory> fromSpecialties(Collection<Specialty> specialties, Collection<Vet> vets) {
+		var holders = holdersBySpecialtyId(vets);
+		return specialties.stream()
+			.map(specialty -> new SpecialtyDirectory(specialty.getName(),
+					holders.getOrDefault(specialty.getId(), List.of())))
+			.toList();
+	}
+
+	private static Map<Integer, List<String>> holdersBySpecialtyId(Collection<Vet> vets) {
+		var holders = new HashMap<Integer, List<String>>();
+		for (var vet : vets) {
+			var fullName = vet.getFirstName() + " " + vet.getLastName();
+			for (var specialty : vet.getSpecialties()) {
+				holders.computeIfAbsent(specialty.getId(), id -> new ArrayList<>()).add(fullName);
+			}
+		}
+		return holders;
+	}
+
+}
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyRepository.java b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyRepository.java
new file mode 100644
index 0000000..591867e
--- /dev/null
+++ b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyRepository.java
@@ -0,0 +1,29 @@
+/*
+ * Copyright 2012-2025 the original author or authors.
+ *
+ * Licensed under the Apache License, Version 2.0 (the "License");
+ * you may not use this file except in compliance with the License.
+ * You may obtain a copy of the License at
+ *
+ *      https://www.apache.org/licenses/LICENSE-2.0
+ *
+ * Unless required by applicable law or agreed to in writing, software
+ * distributed under the License is distributed on an "AS IS" BASIS,
+ * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
+ * See the License for the specific language governing permissions and
+ * limitations under the License.
+ */
+
+package org.springframework.samples.petclinic.vet;
+
+import java.util.List;
+
+import org.springframework.data.repository.Repository;
+import org.springframework.transaction.annotation.Transactional;
+
+interface SpecialtyRepository extends Repository<Specialty, Integer> {
+
+	@Transactional(readOnly = true)
+	List<Specialty> findAll();
+
+}
diff --git a/src/main/resources/templates/vets/specialtyList.html b/src/main/resources/templates/vets/specialtyList.html
new file mode 100644
index 0000000..4700186
--- /dev/null
+++ b/src/main/resources/templates/vets/specialtyList.html
@@ -0,0 +1,22 @@
+<!DOCTYPE html>
+<html xmlns:th="https://www.thymeleaf.org" th:replace="~{fragments/layout :: layout(~{::body},'vets')}">
+<body>
+  <h2 th:text="#{specialties}"></h2>
+  <table class="table table-striped">
+    <thead>
+      <tr>
+        <th scope="col" th:text="#{specialties}"></th>
+        <th scope="col" th:text="#{vets}"></th>
+      </tr>
+    </thead>
+    <tbody>
+      <tr th:each="row : ${directory}">
+        <th scope="row" th:text="${row.specialty}"></th>
+        <td>
+          <div th:each="vet : ${row.vets}" th:text="${vet}"></div>
+        </td>
+      </tr>
+    </tbody>
+  </table>
+</body>
+</html>
```

</details>

<details>
<summary>Docs diff</summary>

````diff
diff --git a/docs/prd.md b/docs/prd.md
index ac8039a..1adc6c9 100644
--- a/docs/prd.md
+++ b/docs/prd.md
@@ -5,15 +5,15 @@
 <!-- AGENT: Annotate each requirement inline with its [REQ-XX-NNN] tag where the prose expresses it, and give it one "Done when" acceptance bullet carrying the same tag. The prose is the intent; the tagged bullet is the bounded, testable contract. Drop an <a id="req-xx-nnn"></a> anchor at first mention so other docs deep-link to it. -->
 <!-- AGENT: A requirement is active by being in the narrative — there is no per-requirement Status field. Retire one by moving it to the Superseded list; never renumber an ID. -->
 
-> **Provenance: derived from observed behavior, largely unconfirmed.** Every requirement in this document was reconstructed from the running system's boundary surface during a bootstrap survey — not from any statement of intent. **Observed behavior is not an intended requirement.** Each item may be a deliberate requirement, an accident of implementation, or a shipped bug, and the code cannot tell which.
+> **Provenance: derived from observed behavior, largely unconfirmed.** Unless marked as confirmed, requirements describe observed behavior and remain provisional. **Observed behavior is not an intended requirement.** A behavior may reflect a deliberate choice, an accident of implementation or a defect.
 >
-> One thing has since been confirmed: this is a demonstration rather than a product (2026-07-31), which settles the Context and Non-Goals framing. Every individual requirement remains provisional, and the unanswered questions are listed under [Open Questions](#open-questions).
+> The demonstration framing governs Context and Non-Goals (confirmed 2026-07-31). See [Open Questions](#open-questions) for unresolved points.
 
 ## Context
 
-The system keeps a veterinary clinic's records. It holds the owners who bring pets in, the pets themselves, the visits those pets make, and the veterinarians the clinic employs. Staff work with it through a browser. They look an owner up by name, then open that owner's record to see every pet and every past visit. From there they add a pet or book the next visit. A separate page lists the clinic's veterinarians and the specialties they hold.
+The system keeps a veterinary clinic's records. It holds the owners who bring pets in, the pets themselves, the visits those pets make, and the veterinarians the clinic employs. Staff work with it through a browser. They look an owner up by name, then open that owner's record to see every pet and every past visit. From there they add a pet or book the next visit. Staff can look up each veterinarian's specialties or see who holds each specialty.
 
-The domain vocabulary these requirements use — Owner, Pet, PetType, Visit, Veterinarian, Specialty — is defined in [`ubiquitous-language.md`](ubiquitous-language.md).
+The domain vocabulary is defined in [`ubiquitous-language.md`](ubiquitous-language.md).
 
 **This is a demonstration, not a product with users** (confirmed 2026-07-31). It exists to show a complete, idiomatic implementation of its stack across a domain small enough to read in full, which is what G-1 records. That framing is load-bearing for the whole document. The requirements describe what the reference implementation does, not commitments made to anyone. The capabilities it lacks are bounded by what a reader needs to see, not by what a clinic would need to run. Three consequences follow from the framing rather than counting as defects against it: the absent access control, the wide-open management surface, and the committed development credentials recorded in [system-design.md#security-context](system-design.md#security-context).
 
@@ -132,6 +132,22 @@ The clinic publishes the veterinarians it employs with the specialties each hold
 
 **Design:** [system-design.md#contracts](system-design.md#contracts)
 
+### Specialty directory
+
+<a id="req-vet-003"></a>
+
+Staff open the read-only specialty directory at `/specialties.html` to see who holds each specialty `[REQ-VET-003]` (confirmed 2027-01-01).
+
+**Done when:**
+- `[REQ-VET-003]` given the clinic's specialties, when staff open `/specialties.html`, then one page lists every specialty by its stored name.
+- `[REQ-VET-003]` given a specialty that nobody holds, when staff open the directory, then it appears without any veterinarians.
+- `[REQ-VET-003]` given a specialty, when staff read its entry, then they see all and only its holders. Each name shows first name followed by last name.
+- `[REQ-VET-003]` given a veterinarian holding several specialties, when staff open the directory, then that veterinarian appears under each one.
+- `[REQ-VET-003]` given a veterinarian holding no specialty, when staff open the directory, then it omits that veterinarian.
+- `[REQ-VET-003]` given another page, when staff open it, then neither navigation nor content links to the specialty directory.
+
+**Design:** [system-design.md#contracts](system-design.md#contracts)
+
 ### Language
 
 <a id="req-lang-001"></a><a id="req-lang-002"></a>
diff --git a/docs/system-design.md b/docs/system-design.md
index 06598e0..cbf9ed8 100644
--- a/docs/system-design.md
+++ b/docs/system-design.md
@@ -5,7 +5,9 @@
 <!-- AGENT: Source code is authoritative for types, interfaces, parameters, and constant values. Name each contract once, say what it guarantees and which requirement it implements, and point at the source file. Do not transcribe fields, parameters, or constant literals — in a table OR in prose. They rot when the code changes and add no design information. -->
 <!-- AGENT: Cross-reference prd.md for requirements, adr/ for decisions. -->
 
-> **Provenance: derived from code, partly confirmed.** Every statement in this document was read off the working tree at the bootstrap survey and describes what the code demonstrably does. A human has since confirmed the demonstration framing, the persistence-entity exception, and the [Known Defects](#known-defects) rows not marked unconfirmed. Everything else remains unconfirmed against intent. Where the code shows a decision but not its reason, the reason is absent here by design — it is not inferred. The `Implements` column links each contract to the requirements it serves. Those requirements are themselves derived and provisional. A link therefore records that this code satisfies that statement, not that it was built to it. Open questions from the survey are listed under [Open Questions from the Survey](#open-questions-from-the-survey).
+> **Provenance: derived from code, partly confirmed.** The survey findings describe behavior observed in the code. The demonstration framing, the persistence-entity exception and the [Known Defects](#known-defects) rows without an unconfirmed mark are confirmed. Other survey findings remain unconfirmed against intent. See [Open Questions from the Survey](#open-questions-from-the-survey) for unresolved points.
+>
+> The `Implements` column links each contract to the requirements it serves. The [PRD](prd.md) marks confirmed requirements. Unmarked requirements remain provisional.
 
 ## Overview
 
@@ -33,7 +35,7 @@ org.springframework.samples.petclinic
 ├── PetClinicRuntimeHints         — GraalVM native-image reflection and resource hints
 ├── model/                        — mapped superclasses shared by the feature packages; depends on nothing else here
 ├── owner/                        — owners, pets, pet types, and visits: entities, repositories, controllers, validation
-├── vet/                          — veterinarians and their specialties: entities, repository, controller
+├── vet/                          — veterinarians and specialties, their repositories, directory controllers and view mapping
 └── system/                       — cross-cutting web and infrastructure config; welcome and crash controllers
 ```
 
@@ -97,12 +99,15 @@ An `Implements` value of `—` marks a contract serving no single requirement. T
 | `VisitController` | Server-rendered visit booking for a pet, rejecting non-future dates | `src/main/java/org/springframework/samples/petclinic/owner/VisitController.java` | REQ-VIS-001, REQ-VIS-002 |
 | `PetTypeFormatter` | Spring MVC formatter translating between a pet type and its display name during form binding | `src/main/java/org/springframework/samples/petclinic/owner/PetTypeFormatter.java` | REQ-PET-001 |
 | `PetValidator` | Spring `Validator` enforcing the required-field and name-length rules for pet forms that bean validation does not cover | `src/main/java/org/springframework/samples/petclinic/owner/PetValidator.java` | REQ-PET-001 |
-| `Vet` | Persisted veterinarian; exposes specialties sorted by name | `src/main/java/org/springframework/samples/petclinic/vet/Vet.java` | REQ-VET-001 |
-| `Specialty` | Persisted lookup value naming a veterinary specialty | `src/main/java/org/springframework/samples/petclinic/vet/Specialty.java` | REQ-VET-001 |
+| `Vet` | Persisted veterinarian with specialties sorted by name | `src/main/java/org/springframework/samples/petclinic/vet/Vet.java` | REQ-VET-001, REQ-VET-003 |
+| `Specialty` | Persisted lookup value naming a veterinary specialty | `src/main/java/org/springframework/samples/petclinic/vet/Specialty.java` | REQ-VET-001, REQ-VET-003 |
 | `Vets` | Serialization wrapper giving the vet collection a single root element for the non-HTML representation | `src/main/java/org/springframework/samples/petclinic/vet/Vets.java` | — |
-| `VetRepository` | Spring Data repository for veterinarians; results are cached | `src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java` | REQ-VET-001 |
+| `VetRepository` | Caches veterinarian lists with their specialties | `src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java` | REQ-VET-001, REQ-VET-003 |
+| `SpecialtyRepository` | Reads all specialties, including those no veterinarian holds | `src/main/java/org/springframework/samples/petclinic/vet/SpecialtyRepository.java` | REQ-VET-003 |
+| `SpecialtyDirectory` | Maps specialties and veterinarians to directory rows by specialty identity | `src/main/java/org/springframework/samples/petclinic/vet/SpecialtyDirectory.java` | REQ-VET-003 |
+| `SpecialtyController` | Serves the specialty directory on one HTML page | `src/main/java/org/springframework/samples/petclinic/vet/SpecialtyController.java` | REQ-VET-003 |
 | `VetController` | Serves the paged HTML vet list and a serialized vet collection from a second route | `src/main/java/org/springframework/samples/petclinic/vet/VetController.java` | REQ-VET-001 |
-| `CacheConfiguration` | Enables caching and declares the veterinarian cache through the JCache API | `src/main/java/org/springframework/samples/petclinic/system/CacheConfiguration.java` | REQ-VET-001 |
+| `CacheConfiguration` | Enables caching and declares the veterinarian cache through the JCache API | `src/main/java/org/springframework/samples/petclinic/system/CacheConfiguration.java` | REQ-VET-001, REQ-VET-003 |
 | `WebConfiguration` | Session-scoped locale resolution plus a request-parameter locale switch | `src/main/java/org/springframework/samples/petclinic/system/WebConfiguration.java` | REQ-LANG-001 |
 | `WelcomeController` | Serves the landing page | `src/main/java/org/springframework/samples/petclinic/system/WelcomeController.java` | REQ-SYS-001 |
 | `CrashController` | Deliberately throws on a fixed route to exercise the error page | `src/main/java/org/springframework/samples/petclinic/system/CrashController.java` | REQ-SYS-002 |
@@ -123,6 +128,7 @@ Open sessions are not held across view rendering (`spring.jpa.open-in-view` is d
 
 | Data set or path | Realistic size | Growth | Access pattern | Form |
 |------------------|----------------|--------|----------------|------|
+| Specialty directory | Unrecorded, treated as bounded | Grows with specialties, veterinarians and their associations | Shared read-mostly data | Each request groups veterinarians by specialty identity and renders the complete specialty list |
 <!-- One row per collection or path that scales with use: rows, requests per second, payload size. Access pattern: request-private, shared read-mostly, shared read-write. Form: the structure or algorithm chosen. On a hot path it carries its time and space bound with its kind (worst-case, average, amortized). A hand-written one, or a measured claim, links its ADR. -->
 
 - **Hot paths:** <!-- the request or batch paths where latency or throughput is a requirement, with the figure -->
diff --git a/docs/ubiquitous-language.md b/docs/ubiquitous-language.md
index a4f9771..2940bf1 100644
--- a/docs/ubiquitous-language.md
+++ b/docs/ubiquitous-language.md
@@ -34,7 +34,7 @@
 
   Slow. The ubiquitous language changes less often than the PRD or system design. Treat updates here as load-bearing — they ripple into variable, function, and file names across the codebase. -->
 
-> **Derived from code, confirmed 2026-07-31.** Every term here was extracted from persisted types, table names, seed data, message-bundle keys, and page text during the bootstrap survey. A human has confirmed it as canonical. This project is a reference sample, so the codebase's own terms are the vocabulary; there is no external domain expert to defer to. The naming collisions recorded at the end stand as known tensions, not as pending questions.
+> **Derived from code, confirmed 2026-07-31.** The original terms came from persisted types, table names, seed data, message-bundle keys, and page text during the bootstrap survey. Those terms are canonical. This project is a reference sample, so the codebase's own terms are the vocabulary; there is no external domain expert to defer to. The naming collisions recorded at the end stand as known tensions, not as pending questions.
 
 ## Domain Terms
 
@@ -52,6 +52,8 @@
 
 **Specialty**: A named field of veterinary practice that a Veterinarian holds. Relationships: A Specialty is held by zero or more Veterinarians. The seeded list is radiology, surgery, and dentistry. Avoid: Skill, Qualification, Discipline.
 
+**Specialty directory**: A read-only list of the clinic’s specialties and the veterinarians who hold each one (confirmed 2027-01-01).
+
 ### Naming collisions recorded during the survey
 
 These are places where the codebase uses one word for two things, or two words for one thing. They are recorded so each reader meets the same term.
````

</details>

<details>
<summary>Tests added (7)</summary>

- `SpecialtyDirectoryTest.theDirectoryShouldRenderEveryStoredSpecialtyOnOnePage`
- `SpecialtyDirectoryTest.theVetPageAndNavigationShouldOfferNoLinkToTheSpecialtyDirectory`
- `WhenYouGroupVetsBySpecialtyTest.theDirectoryShouldBeEmptyWithoutStoredSpecialties`
- `WhenYouGroupVetsBySpecialtyTest.theDirectoryShouldIncludeSpecialtiesWithoutHolders`
- `WhenYouGroupVetsBySpecialtyTest.theSpecialtyShouldListAllItsHoldersByFullName`
- `WhenYouGroupVetsBySpecialtyTest.theVetShouldAppearUnderEachSpecialtyTheyHold`
- `WhenYouGroupVetsBySpecialtyTest.theDirectoryShouldOmitVetsWithoutSpecialties`

</details>

Full patch: [r1](../runs/v0.8.2/2027-01-01-specialty-directory-codex-r1/README.md), section "Change".

</details>

<details>
<summary><b>Generalist r1</b> — 4 code files +135 · 3 docs +29 · 5 tests</summary>

| File | Change | Functions and mappings |
|---|---|---|
| `vet/SpecialtyController.java` | new, +41 | `showSpecialties` (`GET /specialties.html`) |
| `vet/SpecialtyDirectory.java` | new, +40 | `fromSpecialtiesAndVets` |
| `vet/SpecialtyRepository.java` | new, +28 | `findAllByOrderByName` |
| `vets/specialtyList.html` | new, +26 |  |

| Doc | Change | What was added |
|---|---|---|
| `docs/prd.md` | +18 | `REQ-VET-003`, section `Specialty directory` |
| `docs/system-design.md` | +9 −5 | `REQ-VET-003` |
| `docs/ubiquitous-language.md` | +2 |  |

<details>
<summary>Code diff</summary>

```diff
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyController.java b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyController.java
new file mode 100644
index 0000000..889c42a
--- /dev/null
+++ b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyController.java
@@ -0,0 +1,41 @@
+/*
+ * Copyright 2012-2025 the original author or authors.
+ *
+ * Licensed under the Apache License, Version 2.0 (the "License");
+ * you may not use this file except in compliance with the License.
+ * You may obtain a copy of the License at
+ *
+ *      https://www.apache.org/licenses/LICENSE-2.0
+ *
+ * Unless required by applicable law or agreed to in writing, software
+ * distributed under the License is distributed on an "AS IS" BASIS,
+ * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
+ * See the License for the specific language governing permissions and
+ * limitations under the License.
+ */
+package org.springframework.samples.petclinic.vet;
+
+import org.springframework.stereotype.Controller;
+import org.springframework.ui.Model;
+import org.springframework.web.bind.annotation.GetMapping;
+
+@Controller
+class SpecialtyController {
+
+	private final SpecialtyRepository specialties;
+
+	private final VetRepository vets;
+
+	SpecialtyController(SpecialtyRepository specialties, VetRepository vets) {
+		this.specialties = specialties;
+		this.vets = vets;
+	}
+
+	@GetMapping("/specialties.html")
+	String showSpecialties(Model model) {
+		model.addAttribute("directory",
+				SpecialtyDirectory.fromSpecialtiesAndVets(specialties.findAllByOrderByName(), vets.findAll()));
+		return "vets/specialtyList";
+	}
+
+}
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyDirectory.java b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyDirectory.java
new file mode 100644
index 0000000..544330f
--- /dev/null
+++ b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyDirectory.java
@@ -0,0 +1,40 @@
+/*
+ * Copyright 2012-2025 the original author or authors.
+ *
+ * Licensed under the Apache License, Version 2.0 (the "License");
+ * you may not use this file except in compliance with the License.
+ * You may obtain a copy of the License at
+ *
+ *      https://www.apache.org/licenses/LICENSE-2.0
+ *
+ * Unless required by applicable law or agreed to in writing, software
+ * distributed under the License is distributed on an "AS IS" BASIS,
+ * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
+ * See the License for the specific language governing permissions and
+ * limitations under the License.
+ */
+package org.springframework.samples.petclinic.vet;
+
+import java.util.ArrayList;
+import java.util.Collection;
+import java.util.HashMap;
+import java.util.LinkedHashMap;
+import java.util.List;
+import java.util.Map;
+
+final class SpecialtyDirectory {
+
+	private SpecialtyDirectory() {
+	}
+
+	static Map<Specialty, List<Vet>> fromSpecialtiesAndVets(Collection<Specialty> specialties, Collection<Vet> vets) {
+		var holders = new HashMap<Integer, List<Vet>>();
+		vets.forEach(vet -> vet.getSpecialties()
+			.forEach(specialty -> holders.computeIfAbsent(specialty.getId(), id -> new ArrayList<>()).add(vet)));
+
+		var directory = new LinkedHashMap<Specialty, List<Vet>>();
+		specialties.forEach(specialty -> directory.put(specialty, holders.getOrDefault(specialty.getId(), List.of())));
+		return directory;
+	}
+
+}
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyRepository.java b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyRepository.java
new file mode 100644
index 0000000..f0fca00
--- /dev/null
+++ b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyRepository.java
@@ -0,0 +1,28 @@
+/*
+ * Copyright 2012-2025 the original author or authors.
+ *
+ * Licensed under the Apache License, Version 2.0 (the "License");
+ * you may not use this file except in compliance with the License.
+ * You may obtain a copy of the License at
+ *
+ *      https://www.apache.org/licenses/LICENSE-2.0
+ *
+ * Unless required by applicable law or agreed to in writing, software
+ * distributed under the License is distributed on an "AS IS" BASIS,
+ * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
+ * See the License for the specific language governing permissions and
+ * limitations under the License.
+ */
+package org.springframework.samples.petclinic.vet;
+
+import java.util.List;
+
+import org.springframework.data.repository.Repository;
+import org.springframework.transaction.annotation.Transactional;
+
+interface SpecialtyRepository extends Repository<Specialty, Integer> {
+
+	@Transactional(readOnly = true)
+	List<Specialty> findAllByOrderByName();
+
+}
diff --git a/src/main/resources/templates/vets/specialtyList.html b/src/main/resources/templates/vets/specialtyList.html
new file mode 100644
index 0000000..7812461
--- /dev/null
+++ b/src/main/resources/templates/vets/specialtyList.html
@@ -0,0 +1,26 @@
+<!DOCTYPE html>
+
+<html xmlns:th="https://www.thymeleaf.org" th:replace="~{fragments/layout :: layout (~{::body},'specialties')}">
+
+<body>
+  <h2 th:text="#{specialties}">Specialties</h2>
+
+  <table class="table table-striped">
+    <thead>
+      <tr>
+        <th scope="col" th:text="#{name}">Name</th>
+        <th scope="col" th:text="#{vets}">Veterinarians</th>
+      </tr>
+    </thead>
+    <tbody>
+      <tr th:each="entry : ${directory}">
+        <th scope="row" th:text="${entry.key.name}"></th>
+        <td>
+          <div th:each="vet : ${entry.value}" th:text="|${vet.firstName} ${vet.lastName}|"></div>
+        </td>
+      </tr>
+    </tbody>
+  </table>
+</body>
+
+</html>
```

</details>

<details>
<summary>Docs diff</summary>

````diff
diff --git a/docs/prd.md b/docs/prd.md
index ac8039a..1a9cd05 100644
--- a/docs/prd.md
+++ b/docs/prd.md
@@ -132,6 +132,22 @@ The clinic publishes the veterinarians it employs with the specialties each hold
 
 **Design:** [system-design.md#contracts](system-design.md#contracts)
 
+### Specialty directory
+
+<a id="req-vet-003"></a>
+
+Staff open the specialty directory by URL to see who holds each specialty `[REQ-VET-003]`. No navigation entry or link from another page leads to it.
+
+**Done when:**
+- `[REQ-VET-003]` When staff open /specialties.html directly, they see every specialty by its stored name on one page.
+- `[REQ-VET-003]` Each specialty lists all its veterinarians by first name followed by last name.
+- `[REQ-VET-003]` A veterinarian who holds no specialty appears nowhere in the specialty directory.
+
+**Edge cases:**
+1. A specialty that no veterinarian holds still appears with an empty list.
+
+**Design:** [system-design.md#contracts](system-design.md#contracts)
+
 ### Language
 
 <a id="req-lang-001"></a><a id="req-lang-002"></a>
@@ -185,3 +201,5 @@ The system opens on a landing page, and every page carries navigation to the own
 - **Is a visit really unrelated to a veterinarian?** Nothing connects the two, which makes the veterinarian directory a standalone page rather than part of the clinical workflow.
 - **Are the seeded pet types and specialties the real lists,** or placeholders?
 - **Does the project hold goals beyond being a reference sample?** G-2 is unfilled.
+
+- **Should the specialty directory prescribe an order for specialties or veterinarians?** REQ-VET-003 leaves both orders open.
diff --git a/docs/system-design.md b/docs/system-design.md
index 06598e0..b241338 100644
--- a/docs/system-design.md
+++ b/docs/system-design.md
@@ -33,7 +33,7 @@ org.springframework.samples.petclinic
 ├── PetClinicRuntimeHints         — GraalVM native-image reflection and resource hints
 ├── model/                        — mapped superclasses shared by the feature packages; depends on nothing else here
 ├── owner/                        — owners, pets, pet types, and visits: entities, repositories, controllers, validation
-├── vet/                          — veterinarians and their specialties: entities, repository, controller
+├── vet/                          — veterinarians and their specialties: entities, repositories, controllers, directory mapper
 └── system/                       — cross-cutting web and infrastructure config; welcome and crash controllers
 ```
 
@@ -97,12 +97,15 @@ An `Implements` value of `—` marks a contract serving no single requirement. T
 | `VisitController` | Server-rendered visit booking for a pet, rejecting non-future dates | `src/main/java/org/springframework/samples/petclinic/owner/VisitController.java` | REQ-VIS-001, REQ-VIS-002 |
 | `PetTypeFormatter` | Spring MVC formatter translating between a pet type and its display name during form binding | `src/main/java/org/springframework/samples/petclinic/owner/PetTypeFormatter.java` | REQ-PET-001 |
 | `PetValidator` | Spring `Validator` enforcing the required-field and name-length rules for pet forms that bean validation does not cover | `src/main/java/org/springframework/samples/petclinic/owner/PetValidator.java` | REQ-PET-001 |
-| `Vet` | Persisted veterinarian; exposes specialties sorted by name | `src/main/java/org/springframework/samples/petclinic/vet/Vet.java` | REQ-VET-001 |
-| `Specialty` | Persisted lookup value naming a veterinary specialty | `src/main/java/org/springframework/samples/petclinic/vet/Specialty.java` | REQ-VET-001 |
+| `Vet` | Persisted veterinarian; exposes specialties sorted by name | `src/main/java/org/springframework/samples/petclinic/vet/Vet.java` | REQ-VET-001, REQ-VET-003 |
+| `Specialty` | Persisted lookup value naming a veterinary specialty | `src/main/java/org/springframework/samples/petclinic/vet/Specialty.java` | REQ-VET-001, REQ-VET-003 |
 | `Vets` | Serialization wrapper giving the vet collection a single root element for the non-HTML representation | `src/main/java/org/springframework/samples/petclinic/vet/Vets.java` | — |
-| `VetRepository` | Spring Data repository for veterinarians; results are cached | `src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java` | REQ-VET-001 |
+| `VetRepository` | Spring Data repository for veterinarians; results are cached | `src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java` | REQ-VET-001, REQ-VET-003 |
+| `SpecialtyRepository` | Reads the complete specialty list independently of veterinarian assignments | `src/main/java/org/springframework/samples/petclinic/vet/SpecialtyRepository.java` | REQ-VET-003 |
+| `SpecialtyDirectory` | Groups veterinarians by specialty identity across independent reads | `src/main/java/org/springframework/samples/petclinic/vet/SpecialtyDirectory.java` | REQ-VET-003 |
+| `SpecialtyController` | Serves the public read-only specialty directory at `GET /specialties.html` without binding request data. Thymeleaf escapes the names. | `src/main/java/org/springframework/samples/petclinic/vet/SpecialtyController.java` | REQ-VET-003 |
 | `VetController` | Serves the paged HTML vet list and a serialized vet collection from a second route | `src/main/java/org/springframework/samples/petclinic/vet/VetController.java` | REQ-VET-001 |
-| `CacheConfiguration` | Enables caching and declares the veterinarian cache through the JCache API | `src/main/java/org/springframework/samples/petclinic/system/CacheConfiguration.java` | REQ-VET-001 |
+| `CacheConfiguration` | Enables caching and declares the veterinarian cache through the JCache API | `src/main/java/org/springframework/samples/petclinic/system/CacheConfiguration.java` | REQ-VET-001, REQ-VET-003 |
 | `WebConfiguration` | Session-scoped locale resolution plus a request-parameter locale switch | `src/main/java/org/springframework/samples/petclinic/system/WebConfiguration.java` | REQ-LANG-001 |
 | `WelcomeController` | Serves the landing page | `src/main/java/org/springframework/samples/petclinic/system/WelcomeController.java` | REQ-SYS-001 |
 | `CrashController` | Deliberately throws on a fixed route to exercise the error page | `src/main/java/org/springframework/samples/petclinic/system/CrashController.java` | REQ-SYS-002 |
@@ -123,6 +126,7 @@ Open sessions are not held across view rendering (`spring.jpa.open-in-view` is d
 
 | Data set or path | Realistic size | Growth | Access pattern | Form |
 |------------------|----------------|--------|----------------|------|
+| Specialty directory | unrecorded, treated as bounded | Clinic roster and assignments | Request-private grouping over shared read-mostly records | Index holders by specialty ID and render the complete specialty list with a lookup per specialty |
 <!-- One row per collection or path that scales with use: rows, requests per second, payload size. Access pattern: request-private, shared read-mostly, shared read-write. Form: the structure or algorithm chosen. On a hot path it carries its time and space bound with its kind (worst-case, average, amortized). A hand-written one, or a measured claim, links its ADR. -->
 
 - **Hot paths:** <!-- the request or batch paths where latency or throughput is a requirement, with the figure -->
diff --git a/docs/ubiquitous-language.md b/docs/ubiquitous-language.md
index a4f9771..c3ec719 100644
--- a/docs/ubiquitous-language.md
+++ b/docs/ubiquitous-language.md
@@ -52,6 +52,8 @@
 
 **Specialty**: A named field of veterinary practice that a Veterinarian holds. Relationships: A Specialty is held by zero or more Veterinarians. The seeded list is radiology, surgery, and dentistry. Avoid: Skill, Qualification, Discipline.
 
+**Specialty directory**: A read-only list of the clinic’s specialties with the veterinarians who hold each one.
+
 ### Naming collisions recorded during the survey
 
 These are places where the codebase uses one word for two things, or two words for one thing. They are recorded so each reader meets the same term.
````

</details>

<details>
<summary>Tests added (5)</summary>

- `SpecialtyDirectoryTest.thePageShouldShowEveryStoredSpecialtyEvenBeyondTheVetPageSize`
- `SpecialtyDirectoryTest.thePageShouldShowFullNamesUnderTheSpecialtyTheyHold`
- `SpecialtyDirectoryTest.thePageShouldOmitVeterinariansWithoutSpecialties`
- `WhenYouGroupVetsBySpecialtyTest.theDirectoryShouldMatchHoldersBySpecialtyIdentityAcrossReads`
- `WhenYouGroupVetsBySpecialtyTest.theDirectoryShouldLeaveUnheldSpecialtiesEmptyEvenWithAnUnassignedVet`

</details>

Full patch: [r1](../runs/v0.8.2/2027-01-01-specialty-directory-codex-generalist-r1/README.md), section "Change".

</details>

### vets-specialty-filter

Filter the vet list by specialty (feature)

| Side | Reps | Clear | Outcome | Cost | Time | Sent back | Findings | Tests | Judge |
|---|---|---|---|---|---|---|---|---|---|
| Team | [r1](../runs/v0.8.2/2027-01-01-vets-specialty-filter-codex-r1/README.md), [r2](../runs/v0.8.2/2027-01-01-vets-specialty-filter-codex-r2/README.md), [r3](../runs/v0.8.2/2027-01-01-vets-specialty-filter-codex-r3/README.md) | 3/3 | finished | $9.84 | 23 min | 3.0 | 6.0 | 9.0 | 2.75 · 3.5 · 2.25 · 3.5 · 4 |
| Generalist | [r1](../runs/v0.8.2/2027-01-01-vets-specialty-filter-codex-generalist-r1/README.md), [r2](../runs/v0.8.2/2027-01-01-vets-specialty-filter-codex-generalist-r2/README.md), [r3](../runs/v0.8.2/2027-01-01-vets-specialty-filter-codex-generalist-r3/README.md) | 3/3 | finished | $6.54 | 14 min | 1.0 | 2.3 | 8.3 | 5 · 4 · 2.5 · 3.75 · 3.75 |

**How each side built it** (first rep)

| | Team | Generalist |
|---|---|---|
| **Where** | `Vet`<br>`VetController` | `VetController`<br>`VetRepository` |
| **Tests** | 8 in 2 classes | 6 in 1 class |
| **Docs** | `prd.md` +17<br>`system-design.md` +15<br>1 new decision record +30 | `prd.md` +16<br>`system-design.md` +15<br>`ubiquitous-language.md` +3<br>1 new decision record +28 |
| **Extra** | `Vet.java` | `VetRepository.java` |

In every run: `GET /vets`, `GET /vets.html`, `vet/VetController.java`, `vets/vetList.html`, requirement `REQ-VET-003`.

Reps whose classes differ from the first. Team: r2 (+`VetRepository` −`Vet`), r3 (+`VetRepository` −`Vet`). Generalist: r2 (+`Vet` −`VetRepository`), r3 (+`Vet` −`VetRepository`).

<details>
<summary><b>Team r1</b> — 3 code files +29 · 4 docs +63 · 8 tests</summary>

| File | Change | Functions and mappings |
|---|---|---|
| `vet/Vet.java` | modified, +5 | `hasSpecialty` |
| `vet/VetController.java` | modified, +19 −8 | `showVetList` (`GET /vets.html`), `pageOfMatches`, `showResourcesVetList` (`GET /vets`), `vetsWithSpecialty` |
| `vets/vetList.html` | modified, +5 −5 |  |

| Doc | Change | What was added |
|---|---|---|
| `docs/adr/2027-01-01-non-goal-veterinarian-search.md` | new, +30 | new decision record, `REQ-VET-003`, section `Free-text veterinarian search stays outside the directory`, section `Context`, section `Options Considered` |
| `docs/adr/README.md` | +1 |  |
| `docs/prd.md` | +17 −8 | `REQ-VET-003` |
| `docs/system-design.md` | +15 −15 | `REQ-VET-003` |

<details>
<summary>Code diff</summary>

```diff
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/Vet.java b/src/main/java/org/springframework/samples/petclinic/vet/Vet.java
index fb2bd71..fb31766 100644
--- a/src/main/java/org/springframework/samples/petclinic/vet/Vet.java
+++ b/src/main/java/org/springframework/samples/petclinic/vet/Vet.java
@@ -67,6 +67,11 @@ public class Vet extends Person {
 		return getSpecialtiesInternal().size();
 	}
 
+	boolean hasSpecialty(String name) {
+		return this.specialties != null
+				&& this.specialties.stream().anyMatch(specialty -> name.equalsIgnoreCase(specialty.getName()));
+	}
+
 	public void addSpecialty(Specialty specialty) {
 		getSpecialtiesInternal().add(specialty);
 	}
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/VetController.java b/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
index 867d0b5..34eadd6 100644
--- a/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
+++ b/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
@@ -18,6 +18,7 @@ package org.springframework.samples.petclinic.vet;
 import java.util.List;
 
 import org.springframework.data.domain.Page;
+import org.springframework.data.domain.PageImpl;
 import org.springframework.data.domain.PageRequest;
 import org.springframework.data.domain.Pageable;
 import org.springframework.stereotype.Controller;
@@ -42,8 +43,14 @@ class VetController {
 	}
 
 	@GetMapping("/vets.html")
-	public String showVetList(@RequestParam(defaultValue = "1") int page, Model model) {
-		Page<Vet> paginated = findPaginated(page);
+	public String showVetList(@RequestParam(defaultValue = "1") int page,
+			@RequestParam(defaultValue = "") String specialty, Model model) {
+		int pageSize = 5;
+		var pageable = PageRequest.of(page - 1, pageSize);
+		boolean unfiltered = specialty.isBlank();
+		// Thymeleaf omits query parameters whose value is an empty collection.
+		model.addAttribute("selectedSpecialty", unfiltered ? List.of() : List.of(specialty));
+		var paginated = unfiltered ? this.vetRepository.findAll(pageable) : pageOfMatches(pageable, specialty);
 		return addPaginationModel(page, paginated, model);
 	}
 
@@ -56,19 +63,23 @@ class VetController {
 		return "vets/vetList";
 	}
 
-	private Page<Vet> findPaginated(int page) {
-		int pageSize = 5;
-		Pageable pageable = PageRequest.of(page - 1, pageSize);
-		return vetRepository.findAll(pageable);
+	private Page<Vet> pageOfMatches(Pageable pageable, String specialty) {
+		var matches = vetsWithSpecialty(specialty);
+		var content = matches.stream().skip(pageable.getOffset()).limit(pageable.getPageSize()).toList();
+		return new PageImpl<>(content, pageable, matches.size());
 	}
 
 	@GetMapping({ "/vets" })
-	public @ResponseBody Vets showResourcesVetList() {
+	public @ResponseBody Vets showResourcesVetList(@RequestParam(defaultValue = "") String specialty) {
 		// Here we are returning an object of type 'Vets' rather than a collection of Vet
 		// objects so it is simpler for JSon/Object mapping
 		Vets vets = new Vets();
-		vets.getVetList().addAll(this.vetRepository.findAll());
+		vets.getVetList().addAll(specialty.isBlank() ? this.vetRepository.findAll() : vetsWithSpecialty(specialty));
 		return vets;
 	}
 
+	private List<Vet> vetsWithSpecialty(String specialty) {
+		return this.vetRepository.findAll().stream().filter(vet -> vet.hasSpecialty(specialty)).toList();
+	}
+
 }
diff --git a/src/main/resources/templates/vets/vetList.html b/src/main/resources/templates/vets/vetList.html
index e40fd65..804a57d 100644
--- a/src/main/resources/templates/vets/vetList.html
+++ b/src/main/resources/templates/vets/vetList.html
@@ -27,27 +27,27 @@
     <span th:text="#{pages}">Pages:</span>
     <span>[</span>
     <span th:each="i: ${#numbers.sequence(1, totalPages)}">
-      <a th:if="${currentPage != i}" th:href="@{'/vets.html?page=__${i}__'}">[[${i}]]</a>
+      <a th:if="${currentPage != i}" th:href="@{/vets.html(page=${i},specialty=${selectedSpecialty})}">[[${i}]]</a>
       <span th:unless="${currentPage != i}">[[${i}]]</span>
     </span>
     <span>]&nbsp;</span>
     <span>
-      <a th:if="${currentPage > 1}" th:href="@{'/vets.html?page=1'}" th:title="#{first}"
+      <a th:if="${currentPage > 1}" th:href="@{/vets.html(page=1,specialty=${selectedSpecialty})}" th:title="#{first}"
         class="fa fa-fast-backward"></a>
       <span th:unless="${currentPage > 1}" th:title="#{first}" class="fa fa-fast-backward"></span>
     </span>
     <span>
-      <a th:if="${currentPage > 1}" th:href="@{'/vets.html?page=__${currentPage - 1}__'}" th:title="#{previous}"
+      <a th:if="${currentPage > 1}" th:href="@{/vets.html(page=${currentPage - 1},specialty=${selectedSpecialty})}" th:title="#{previous}"
         class="fa fa-step-backward"></a>
       <span th:unless="${currentPage > 1}" th:title="#{previous}" class="fa fa-step-backward"></span>
     </span>
     <span>
-      <a th:if="${currentPage < totalPages}" th:href="@{'/vets.html?page=__${currentPage + 1}__'}" th:title="#{next}"
+      <a th:if="${currentPage < totalPages}" th:href="@{/vets.html(page=${currentPage + 1},specialty=${selectedSpecialty})}" th:title="#{next}"
         class="fa fa-step-forward"></a>
       <span th:unless="${currentPage < totalPages}" th:title="#{next}" class="fa fa-step-forward"></span>
     </span>
     <span>
-      <a th:if="${currentPage < totalPages}" th:href="@{'/vets.html?page=__${totalPages}__'}" th:title="#{last}"
+      <a th:if="${currentPage < totalPages}" th:href="@{/vets.html(page=${totalPages},specialty=${selectedSpecialty})}" th:title="#{last}"
         class="fa fa-fast-forward"></a>
       <span th:unless="${currentPage < totalPages}" th:title="#{last}" class="fa fa-fast-forward"></span>
     </span>
```

</details>

<details>
<summary>Docs diff</summary>

```diff
diff --git a/docs/adr/2027-01-01-non-goal-veterinarian-search.md b/docs/adr/2027-01-01-non-goal-veterinarian-search.md
new file mode 100644
index 0000000..cf0ed84
--- /dev/null
+++ b/docs/adr/2027-01-01-non-goal-veterinarian-search.md
@@ -0,0 +1,30 @@
+# Free-text veterinarian search stays outside the directory
+
+**Status:** Accepted
+
+## Context
+
+NG-9 groups veterinarian search with pet and visit search. The directory already lists specialties. Readers who know a specialty need to find the veterinarians who hold it.
+
+## Options Considered
+
+1. **Exclude all filtering.** Readers must scan every page to find a specialty.
+2. **Allow filters on displayed attributes.** Readers can select a known value without defining how partial names match.
+3. **Allow free-text search.** Readers could enter fragments, but each searchable field would need matching rules.
+
+## Decision
+
+We narrow NG-9 to allow filtering on attributes the directory displays. A whole specialty name identifies the group readers need. Free-text veterinarian search stays out of scope.
+
+## Consequences
+
+The page and the JSON directory support the same specialty selection. Readers need the full specialty name and a link carrying it. NG-9 still excludes pet and visit search.
+
+## Implementation
+
+**Non-goal:** NG-9
+
+## References
+
+- [Non-Goals](../prd.md#non-goals) — scope of NG-9
+- [REQ-VET-003](../prd.md#req-vet-003) — specialty filtering
diff --git a/docs/adr/README.md b/docs/adr/README.md
index d485a86..99fdafb 100644
--- a/docs/adr/README.md
+++ b/docs/adr/README.md
@@ -72,3 +72,4 @@ A non-goal ADR records a *product* decision not to build something — distinct
 | 2026-08-08 | [Deleting Records and Amending Booked Visits Are Deliberately Out of Scope](2026-08-08-non-goal-deletion-and-visit-amendment.md) | Accepted |
 | 2026-11-30 | [Scoped Exception for Framework-Mapped Persistence Entities](2026-11-30-scoped-exception-for-persistence-entities.md) | Accepted |
 | 2026-11-30 | [Demonstration Framing and the Security Baseline](2026-11-30-demonstration-framing-and-security-baseline.md) | Accepted |
+| 2027-01-01 | [Free-text veterinarian search stays outside the directory](2027-01-01-non-goal-veterinarian-search.md) | Accepted |
diff --git a/docs/prd.md b/docs/prd.md
index ac8039a..19bc3dd 100644
--- a/docs/prd.md
+++ b/docs/prd.md
@@ -5,9 +5,9 @@
 <!-- AGENT: Annotate each requirement inline with its [REQ-XX-NNN] tag where the prose expresses it, and give it one "Done when" acceptance bullet carrying the same tag. The prose is the intent; the tagged bullet is the bounded, testable contract. Drop an <a id="req-xx-nnn"></a> anchor at first mention so other docs deep-link to it. -->
 <!-- AGENT: A requirement is active by being in the narrative — there is no per-requirement Status field. Retire one by moving it to the Superseded list; never renumber an ID. -->
 
-> **Provenance: derived from observed behavior, largely unconfirmed.** Every requirement in this document was reconstructed from the running system's boundary surface during a bootstrap survey — not from any statement of intent. **Observed behavior is not an intended requirement.** Each item may be a deliberate requirement, an accident of implementation, or a shipped bug, and the code cannot tell which.
+> **Provenance: derived from observed behavior, largely unconfirmed.** Requirements from the bootstrap survey remain provisional unless marked as confirmed. Observed behavior alone cannot distinguish intended requirements from defects.
 >
-> One thing has since been confirmed: this is a demonstration rather than a product (2026-07-31), which settles the Context and Non-Goals framing. Every individual requirement remains provisional, and the unanswered questions are listed under [Open Questions](#open-questions).
+> The demonstration framing (confirmed 2026-07-31) applies to Context and Non-Goals. [Open Questions](#open-questions) lists unresolved points.
 
 ## Context
 
@@ -32,7 +32,7 @@ What the framing does not settle is whether each individual behavior was intende
 
 <!-- Declined scope with the reason it was declined; never silently dropped. A non-goal ADR records the path to each decision. The first REQ id on a row is the declined one; a later id names a successor, which stays open. -->
 
-> **One reason covers this table, and it is narrower than it looks.** The demonstration framing confirmed 2026-07-31 (G-1) makes scope a function of what a reader must see. A capability that would add breadth without teaching anything new about the stack is out. That reason genuinely explains each row, but it was supplied *after* the rows were derived from absence. It is therefore a framing applied to observed gaps, not a decision recorded at the time. Two rows have since been decided: NG-4 and NG-5 are confirmed deliberate (2026-08-08) — [the non-goal ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) records the decision. For every other row, whether it was deliberately declined, deferred, or never considered is still unknown, and remains part of the open consultation.
+> The demonstration framing (confirmed 2026-07-31) guides the scope of the sample. [NG-4 and NG-5](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) (confirmed 2026-08-08) and the [veterinarian boundary in NG-9](adr/2027-01-01-non-goal-veterinarian-search.md) (confirmed 2027-01-01) are deliberate exclusions. Other exclusions reflect observed gaps. Whether they are deliberate remains open.
 
 | ID | Non-Goal | Rationale |
 |----|----------|-----------|
@@ -44,7 +44,7 @@ What the framing does not settle is whether each individual behavior was intende
 | NG-6 | Assigning a veterinarian to a visit, or any scheduling and availability | Scheduling is a domain of its own. Including it would make the sample about calendars rather than about the stack |
 | NG-7 | Billing, invoicing, and payment | A second bounded context, with money and its own correctness demands, in a sample sized to be read in one sitting |
 | NG-8 | Clinical records beyond a visit's one-line description | The description field demonstrates the association; richer clinical data would add domain depth without adding a pattern |
-| NG-9 | Searching for a pet, a visit, or a veterinarian — only owners are searchable | Owner search demonstrates paged prefix search once; repeating it for other entities would add surface, not understanding |
+| NG-9 | Searching for pets or visits, and free-text veterinarian search. The directory permits filtering by attributes it displays. | Veterinarian search (confirmed 2027-01-01) — [ADR](adr/2027-01-01-non-goal-veterinarian-search.md) |
 
 ## Requirements
 
@@ -122,15 +122,24 @@ A visit is booked against a particular pet and carries the date it is for and a
 
 The clinic publishes the veterinarians it employs with the specialties each holds, listed a page at a time. A veterinarian holding no specialty is shown as having none rather than left blank `[REQ-VET-001]`.
 
+<a id="req-vet-003"></a>
+
+The clinic also publishes the directory as JavaScript Object Notation (JSON). Readers can filter either representation by specialty through the address alone `[REQ-VET-003]` (confirmed 2027-01-01). Neither representation offers a filter control.
+
 **Done when:**
 - `[REQ-VET-001]` given the clinic's veterinarians, when the directory is opened, then each name and its specialties are listed a page at a time.
 - `[REQ-VET-001]` given a veterinarian holding no specialty, when the directory is opened, then that veterinarian is shown as having none.
+- `[REQ-VET-003]` Given a nonblank `specialty` query parameter on `/vets.html` or `/vets`, each list includes only veterinarians holding that specialty. The whole name must match, ignoring letter case.
+- `[REQ-VET-003]` When the page at `/vets.html` lists matches, pagination covers only the matches. Every page link retains the specialty.
+- `[REQ-VET-003]` When a specialty matches veterinarians, `/vets` returns all matches in one JSON document.
+- `[REQ-VET-003]` When no veterinarian matches, each address returns its usual page or JSON document with an empty list and status 200.
+- `[REQ-VET-003]` When `specialty` is absent, empty or entirely whitespace, the page lists all veterinarians across pages and the JSON document lists them together.
 
 **Edge cases:**
 1. A veterinarian's specialties are presented in a stable order rather than an arbitrary one.
-2. **Known defect.** A second route returns the same list in a machine-readable form. Nothing consumes it, and it carries no requirement — see the Superseded list.
+2. A veterinarian holding multiple specialties keeps all of them in the JSON document when one matches.
 
-**Design:** [system-design.md#contracts](system-design.md#contracts)
+**ADR:** [ADR: Free-text veterinarian search](adr/2027-01-01-non-goal-veterinarian-search.md)  ·  **Design:** [system-design.md#contracts](system-design.md#contracts)
 
 ### Language
 
@@ -170,7 +179,7 @@ The system opens on a landing page, and every page carries navigation to the own
 
 <!-- Retired requirements: each ID maps to its successor (or to the reason it was withdrawn) so existing links still resolve. Keep this a list, so every retired ID stays in a list item. -->
 
-- `REQ-VET-002` (machine-readable veterinarian list) — **withdrawn 2026-07-31.** The endpoint exists but no consumer does, in this repository or any named client. It was derived from observed behavior and confirmed to be an implementation artifact, not a capability anyone asked for. No successor. The route remains in the code pending removal.
+- `REQ-VET-002` (machine-readable veterinarian list) — **withdrawn 2026-07-31.** The original requirement reflected observed behavior alone. [REQ-VET-003](#req-vet-003) covers the supported JSON directory and specialty filtering.
 
 ## Open Questions
 
@@ -182,6 +191,6 @@ The system opens on a landing page, and every page carries navigation to the own
 - ~~**Is `REQ-VET-002` a real requirement?**~~ **Answered 2026-07-31: no.** Withdrawn to the Superseded list as an implementation artifact.
 - ~~**Should the error page show technical failure detail to readers?**~~ **Answered 2026-07-31: no.** Stated in `REQ-SYS-002`; the current behavior is recorded as a defect.
 - ~~**Are two message keys dead vocabulary?**~~ **Answered 2026-07-31: yes.** The keys for a duplicate form submission and for a non-numeric value are produced by no code and are translated into all eleven languages. They are dead vocabulary pending removal.
-- **Is a visit really unrelated to a veterinarian?** Nothing connects the two, which makes the veterinarian directory a standalone page rather than part of the clinical workflow.
+- **Is a visit really unrelated to a veterinarian?** The veterinarian directory stands apart from the clinical workflow.
 - **Are the seeded pet types and specialties the real lists,** or placeholders?
 - **Does the project hold goals beyond being a reference sample?** G-2 is unfilled.
diff --git a/docs/system-design.md b/docs/system-design.md
index 06598e0..87c2b6c 100644
--- a/docs/system-design.md
+++ b/docs/system-design.md
@@ -5,11 +5,11 @@
 <!-- AGENT: Source code is authoritative for types, interfaces, parameters, and constant values. Name each contract once, say what it guarantees and which requirement it implements, and point at the source file. Do not transcribe fields, parameters, or constant literals — in a table OR in prose. They rot when the code changes and add no design information. -->
 <!-- AGENT: Cross-reference prd.md for requirements, adr/ for decisions. -->
 
-> **Provenance: derived from code, partly confirmed.** Every statement in this document was read off the working tree at the bootstrap survey and describes what the code demonstrably does. A human has since confirmed the demonstration framing, the persistence-entity exception, and the [Known Defects](#known-defects) rows not marked unconfirmed. Everything else remains unconfirmed against intent. Where the code shows a decision but not its reason, the reason is absent here by design — it is not inferred. The `Implements` column links each contract to the requirements it serves. Those requirements are themselves derived and provisional. A link therefore records that this code satisfies that statement, not that it was built to it. Open questions from the survey are listed under [Open Questions from the Survey](#open-questions-from-the-survey).
+> **Provenance: derived from code, partly confirmed.** The bootstrap survey describes behavior observed in the working tree. Survey requirements remain provisional unless marked as confirmed. The `Implements` column links each contract to the requirements it satisfies. A link alone establishes no intent. [Known Defects](#known-defects) identifies unconfirmed findings. [Open Questions from the Survey](#open-questions-from-the-survey) lists unresolved gaps.
 
 ## Overview
 
-PetClinic is a single-deployable Spring Boot web application managing a veterinary clinic's records. It covers the owners, the pets they own, the visits those pets make, and the veterinarians and specialties the clinic employs. It is a server-rendered application — the browser receives complete HTML pages, and there is no client-side application layer and no JSON API for the primary workflows.
+PetClinic is a single-deployable Spring Boot web application managing a veterinary clinic's records. It covers the owners, the pets they own, the visits those pets make, and the veterinarians and specialties the clinic employs. The server renders complete HTML pages. The veterinarian directory also supports JavaScript Object Notation (JSON) (confirmed 2027-01-01).
 
 The architecture is a conventional layered Spring MVC application organized by feature package rather than by technical layer. Each feature package holds its own entities, its Spring Data repository interfaces, and its controllers together; there is no service layer between controller and repository. Controllers depend on repository interfaces directly, and the repository interfaces are declarative — Spring Data derives their implementations at runtime from method names and a small number of explicit queries. Persistence is JPA over a relational database, and the JPA mapping annotations live on the domain classes themselves rather than on a separate persistence model.
 
@@ -73,11 +73,11 @@ Page size for owner listing and for vet listing is a local variable in each cont
 
 Each row names a type once and points at the file that owns its signature. `Implements` cites the requirements in `docs/prd.md` that the type serves.
 
-An `Implements` value of `—` marks a contract serving no single requirement. The kinds are the bootstrap entry point, the native-image registrar, the mapped superclasses, and the serialization wrapper. The superclasses carry shared state for every persisted type rather than implementing a behavior.
+An `Implements` value of `—` marks a contract serving no single requirement. The kinds are the bootstrap entry point, the native-image registrar, and the mapped superclasses. The superclasses carry shared state for every persisted type.
 
 **One requirement has no contract.** `REQ-LANG-002` — no hard-coded user-facing text, and no partly translated language — is a property of the message bundles and templates, not of any type. It is enforced at build time by a test that walks the templates and compares every bundle's keys. The guarantee lives in the test and the resources; nothing in the Contracts table can carry it.
 
-**Invariants the rows cannot carry.** `Owner` is the aggregate entry point for the owner feature: `Pet` and `Visit` are persisted only through cascade from `Owner`, and no repository exists for either. `Vets` is a serialization wrapper that exists to give the vet list a single root element for content negotiation; it is not a persisted entity. `PetTypeFormatter` and `PetValidator` are Spring MVC binding and validation extension points, not domain services — `PetValidator` is instantiated directly per data binder rather than injected.
+**Invariants the rows cannot carry.** `Owner` is the aggregate entry point for the owner feature: `Pet` and `Visit` are persisted only through cascade from `Owner`, and no repository exists for either. `PetTypeFormatter` and `PetValidator` are Spring MVC binding and validation extension points, not domain services — `PetValidator` is instantiated directly per data binder rather than injected.
 
 | Contract | Purpose | Source | Implements |
 |----------|---------|--------|------------|
@@ -97,11 +97,11 @@ An `Implements` value of `—` marks a contract serving no single requirement. T
 | `VisitController` | Server-rendered visit booking for a pet, rejecting non-future dates | `src/main/java/org/springframework/samples/petclinic/owner/VisitController.java` | REQ-VIS-001, REQ-VIS-002 |
 | `PetTypeFormatter` | Spring MVC formatter translating between a pet type and its display name during form binding | `src/main/java/org/springframework/samples/petclinic/owner/PetTypeFormatter.java` | REQ-PET-001 |
 | `PetValidator` | Spring `Validator` enforcing the required-field and name-length rules for pet forms that bean validation does not cover | `src/main/java/org/springframework/samples/petclinic/owner/PetValidator.java` | REQ-PET-001 |
-| `Vet` | Persisted veterinarian; exposes specialties sorted by name | `src/main/java/org/springframework/samples/petclinic/vet/Vet.java` | REQ-VET-001 |
-| `Specialty` | Persisted lookup value naming a veterinary specialty | `src/main/java/org/springframework/samples/petclinic/vet/Specialty.java` | REQ-VET-001 |
-| `Vets` | Serialization wrapper giving the vet collection a single root element for the non-HTML representation | `src/main/java/org/springframework/samples/petclinic/vet/Vets.java` | — |
-| `VetRepository` | Spring Data repository for veterinarians; results are cached | `src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java` | REQ-VET-001 |
-| `VetController` | Serves the paged HTML vet list and a serialized vet collection from a second route | `src/main/java/org/springframework/samples/petclinic/vet/VetController.java` | REQ-VET-001 |
+| `Vet` | Lists specialties in name order and checks membership by whole name, ignoring case | `src/main/java/org/springframework/samples/petclinic/vet/Vet.java` | REQ-VET-001, REQ-VET-003 |
+| `Specialty` | Persisted lookup value naming a veterinary specialty | `src/main/java/org/springframework/samples/petclinic/vet/Specialty.java` | REQ-VET-001, REQ-VET-003 |
+| `Vets` | Wraps the veterinarian collection at the root of the JSON document | `src/main/java/org/springframework/samples/petclinic/vet/Vets.java` | REQ-VET-003 |
+| `VetRepository` | Caches the complete directory and unfiltered pages | `src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java` | REQ-VET-001, REQ-VET-003 |
+| `VetController` | Binds the optional specialty for both representations and paginates the matching veterinarians for HTML only (confirmed 2027-01-01) | `src/main/java/org/springframework/samples/petclinic/vet/VetController.java` | REQ-VET-001, REQ-VET-003 |
 | `CacheConfiguration` | Enables caching and declares the veterinarian cache through the JCache API | `src/main/java/org/springframework/samples/petclinic/system/CacheConfiguration.java` | REQ-VET-001 |
 | `WebConfiguration` | Session-scoped locale resolution plus a request-parameter locale switch | `src/main/java/org/springframework/samples/petclinic/system/WebConfiguration.java` | REQ-LANG-001 |
 | `WelcomeController` | Serves the landing page | `src/main/java/org/springframework/samples/petclinic/system/WelcomeController.java` | REQ-SYS-001 |
@@ -123,6 +123,7 @@ Open sessions are not held across view rendering (`spring.jpa.open-in-view` is d
 
 | Data set or path | Realistic size | Growth | Access pattern | Form |
 |------------------|----------------|--------|----------------|------|
+| Directory selection by specialty for HTML and JSON | unrecorded, treated as bounded | Veterinarians and their specialties | Shared read-mostly directory, request-private results | Scan the cached directory and collect matching veterinarians before paging |
 <!-- One row per collection or path that scales with use: rows, requests per second, payload size. Access pattern: request-private, shared read-mostly, shared read-write. Form: the structure or algorithm chosen. On a hot path it carries its time and space bound with its kind (worst-case, average, amortized). A hand-written one, or a measured claim, links its ADR. -->
 
 - **Hot paths:** <!-- the request or batch paths where latency or throughput is a requirement, with the figure -->
@@ -170,10 +171,10 @@ Before adding a dependency, verify:
 
 <!-- PROJECT: Describe this application's security profile: what it connects to, what it exposes, how it handles credentials, and how it runs (systemd, container, etc.). The security-reviewer reads this section before reviewing. -->
 
-> **Provenance: derived from code, partly confirmed.** This section describes the application's observed security posture. It records what is there. The demonstration framing (confirmed 2026-07-31) makes the posture the review baseline — [ADR: Demonstration Framing and the Security Baseline](adr/2026-11-30-demonstration-framing-and-security-baseline.md). No single observation is confirmed as intended.
+> **Provenance: derived from code, partly confirmed.** The demonstration framing (confirmed 2026-07-31) sets the observed security posture as the [review baseline](adr/2026-11-30-demonstration-framing-and-security-baseline.md). The intent behind individual security settings remains unconfirmed. The veterinarian directory supports specialty filtering in HTML and JSON (confirmed 2027-01-01).
 
-- **Inputs it processes:** HTTP form submissions and query parameters for owner, pet, and visit workflows. Path variables carrying owner and pet identifiers. A locale-selection request parameter. Environment variables supplying the datasource credentials under the MySQL and PostgreSQL profiles. SQL schema and seed scripts read from the classpath at startup.
-- **Outputs it produces:** server-rendered HTML pages via Thymeleaf; a serialized veterinarian collection on a second veterinarian route; Spring Boot Actuator endpoints.
+- **Inputs it processes:** HTTP form submissions and query parameters for owner, pet, and visit workflows. Path variables carrying owner and pet identifiers. Requests can also select a locale or filter the veterinarian directory by specialty. Environment variables supplying the datasource credentials under the MySQL and PostgreSQL profiles. SQL schema and seed scripts read from the classpath at startup.
+- **Outputs it produces:** server-rendered HTML pages via Thymeleaf, the JSON veterinarian directory and Spring Boot Actuator endpoints.
 - **External services it connects to:** exactly one relational database — embedded H2 by default, or MySQL or PostgreSQL when the matching profile is active. No outbound HTTP calls, no message broker, no third-party API.
 - **Credential handling:** database credentials are read from environment variables in the MySQL and PostgreSQL profile files. Each carries a **committed plaintext fallback default**, used whenever the variable is unset. The same credentials appear in plaintext in `docker-compose.yml`; the Kubernetes database manifest commits its own plaintext pair. The compose file additionally starts MySQL with an empty root password and `MYSQL_ALLOW_EMPTY_PASSWORD` enabled. There is no secret store integration in the application itself; the Kubernetes manifest mounts a binding secret into the container.
 - **Runtime:** an executable Spring Boot JAR, or a container image built by the Spring Boot build plugin (the repository holds no application `Dockerfile`), or a GraalVM native image. The Kubernetes manifest runs a single replica behind a NodePort service with liveness and readiness probes on actuator health paths. Local development uses Docker Compose for the database.
@@ -190,7 +191,7 @@ Before adding a dependency, verify:
 | Sensitive operational disclosure | All actuator endpoints are exposed over HTTP by configuration | **None observed** beyond the source comment restricting the setting to development and testing |
 | Mass assignment / identifier tampering via form binding | Attacker submits an `id` field alongside legitimate form fields | Every controller's data binder explicitly disallows `id` and nested `id` binding; owner edit additionally rejects a form/URL identifier mismatch |
 | SQL injection | User-supplied search text and identifiers reach the database | Data access is exclusively through Spring Data JPA derived queries and one static JPQL query; no string-concatenated SQL exists in production code |
-| Cross-site scripting through rendered user data | Owner, pet, and visit fields are echoed into HTML pages | Thymeleaf escapes expression output by default; the application does not disable it |
+| Cross-site scripting through rendered user data | Pages display submitted fields and carry the selected specialty in pagination links | Thymeleaf escapes output and encodes query values in pagination links |
 | Duplicate pet name for one owner under concurrent submission | Two simultaneous create requests for the same owner and pet name | A database uniqueness constraint on owner plus pet name in all three vendor schemas, so exactly one write wins on every vendor. A concurrency test asserts this. The controller's conversion of the violation into a field error is vendor-dependent and does not hold under MySQL — see [Known Defects](#known-defects). Integrity is enforced regardless; only the presentation of the refusal differs |
 | Credential exposure from committed defaults | The profile property files and `docker-compose.yml` carry plaintext database credentials, and the compose file permits an empty MySQL root password | **None observed.** The fallback values are committed and take effect whenever the environment variables are unset |
 | Unvalidated input reaching persistence | Form fields for owner, pet, and visit | Bean-validation constraints on the entities cover required fields, length, and telephone format; `PetValidator` and controller checks cover pet required fields, future birth dates, and non-future visit dates |
@@ -200,7 +201,7 @@ Before adding a dependency, verify:
 
 | ID | Name | Depends On |
 |----|------|------------|
-<!-- Empty by construction: the codebase predates the PRD, so no requirement has an implementation order yet. Populated when docs/prd.md defines requirements. -->
+| REQ-VET-003 | Filter the veterinarian directory by specialty | REQ-VET-001 |
 
 ## State Machine
 
@@ -216,7 +217,6 @@ Behaviors confirmed 2026-07-31 as defects rather than intended demonstration pro
 |---|---|---|
 | PostgreSQL owner search is case-sensitive | `REQ-OWN-002` | The PostgreSQL schema stores the last name case-sensitively, while H2 and MySQL match case-insensitively. The same search returns different results per database |
 | The error page renders the exception message | `REQ-SYS-002` | Internal failure text reaches the reader, under a source comment marking it "for developers" |
-| The machine-readable veterinarian route serves no requirement | — | Nothing consumes it. The requirement derived from it was withdrawn to the PRD's Superseded list; the route remains pending removal |
 | Two message keys are dead vocabulary | — | Wording for a duplicate form submission and for a non-numeric value is translated into all eleven locales but produced by no code |
 | Duplicate pet names are not detected under MySQL *(derived, unconfirmed)* | `REQ-PET-002` | Detection matches the constraint name `unique_owner_pet_name` in the integrity-violation message, but the MySQL schema declares that constraint unnamed. The match fails, the exception is rethrown, and the reader is shown the error page instead of the form carrying a field error. The database still rejects the duplicate, so no data is corrupted — only the refusal the requirement describes is not delivered. H2 and PostgreSQL are unaffected, and the H2-backed test suite cannot observe it |
 
```

</details>

<details>
<summary>Tests added (8)</summary>

- `VetControllerTests.theJsonDirectoryShouldIncludeAllAndOnlyMatchingVets`
- `VetControllerTests.theJsonDirectoryShouldReturnAnEmptyListForAnUnknownSpecialty`
- `VetControllerTests.theJsonDirectoryShouldKeepAllSpecialtiesInNameOrderWhenOneMatches`
- `VetControllerTests.theHtmlDirectoryShouldRenderAnEmptyPageWhenNoMatchesFallOnIt` (parameterized)
- `VetControllerTests.theHtmlDirectoryShouldStayUnfilteredWithoutANonblankSpecialty` (parameterized)
- `VetControllerTests.theJsonDirectoryShouldIncludeEveryVetWithoutANonblankSpecialty` (parameterized)
- `VetTests.theVetShouldMatchNoSpecialtyWhenHoldingNone`
- `VetTests.theVetShouldMatchOnlyWholeSpecialtyNamesIgnoringCase` (parameterized)

</details>

Full patch: [r1](../runs/v0.8.2/2027-01-01-vets-specialty-filter-codex-r1/README.md), section "Change".

</details>

<details>
<summary><b>Generalist r1</b> — 3 code files +27 · 5 docs +63 · 6 tests</summary>

| File | Change | Functions and mappings |
|---|---|---|
| `vet/VetController.java` | modified, +13 −9 | `showVetList` (`GET /vets.html`), `findPaginated`, `showResourcesVetList` (`GET /vets`) |
| `vet/VetRepository.java` | modified, +3 | `findDistinctBySpecialtiesNameIgnoreCaseOrderById` |
| `vets/vetList.html` | modified, +11 −6 |  |

| Doc | Change | What was added |
|---|---|---|
| `docs/adr/2027-01-01-non-goal-veterinarian-search.md` | new, +28 | new decision record, `REQ-VET-003`, section `Free-text veterinarian search remains out of scope`, section `Context`, section `Options Considered` |
| `docs/adr/README.md` | +1 |  |
| `docs/prd.md` | +16 −9 | `REQ-VET-003` |
| `docs/system-design.md` | +15 −11 | `REQ-VET-003`, section `Veterinarian directory` |
| `docs/ubiquitous-language.md` | +3 −1 |  |

<details>
<summary>Code diff</summary>

```diff
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/VetController.java b/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
index 867d0b5..1d7f49c 100644
--- a/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
+++ b/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
@@ -42,8 +42,10 @@ class VetController {
 	}
 
 	@GetMapping("/vets.html")
-	public String showVetList(@RequestParam(defaultValue = "1") int page, Model model) {
-		Page<Vet> paginated = findPaginated(page);
+	public String showVetList(@RequestParam(defaultValue = "1") int page,
+			@RequestParam(defaultValue = "") String specialty, Model model) {
+		var paginated = findPaginated(page, specialty);
+		model.addAttribute("specialty", specialty);
 		return addPaginationModel(page, paginated, model);
 	}
 
@@ -56,18 +58,20 @@ class VetController {
 		return "vets/vetList";
 	}
 
-	private Page<Vet> findPaginated(int page) {
+	private Page<Vet> findPaginated(int page, String specialty) {
 		int pageSize = 5;
 		Pageable pageable = PageRequest.of(page - 1, pageSize);
-		return vetRepository.findAll(pageable);
+		return specialty.isBlank() ? vetRepository.findAll(pageable)
+				: vetRepository.findDistinctBySpecialtiesNameIgnoreCaseOrderById(specialty, pageable);
 	}
 
 	@GetMapping({ "/vets" })
-	public @ResponseBody Vets showResourcesVetList() {
-		// Here we are returning an object of type 'Vets' rather than a collection of Vet
-		// objects so it is simpler for JSon/Object mapping
-		Vets vets = new Vets();
-		vets.getVetList().addAll(this.vetRepository.findAll());
+	public @ResponseBody Vets showResourcesVetList(@RequestParam(defaultValue = "") String specialty) {
+		var vets = new Vets();
+		var matches = specialty.isBlank() ? vetRepository.findAll()
+				: vetRepository.findDistinctBySpecialtiesNameIgnoreCaseOrderById(specialty, Pageable.unpaged())
+					.getContent();
+		vets.getVetList().addAll(matches);
 		return vets;
 	}
 
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java b/src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java
index dbf68d0..84c90f8 100644
--- a/src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java
+++ b/src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java
@@ -55,4 +55,7 @@ public interface VetRepository extends Repository<Vet, Integer> {
 	@Cacheable("vets")
 	Page<Vet> findAll(Pageable pageable) throws DataAccessException;
 
+	@Transactional(readOnly = true)
+	Page<Vet> findDistinctBySpecialtiesNameIgnoreCaseOrderById(String specialty, Pageable pageable);
+
 }
diff --git a/src/main/resources/templates/vets/vetList.html b/src/main/resources/templates/vets/vetList.html
index e40fd65..8287a91 100644
--- a/src/main/resources/templates/vets/vetList.html
+++ b/src/main/resources/templates/vets/vetList.html
@@ -23,31 +23,36 @@
       </tr>
     </tbody>
   </table>
-  <div th:if="${totalPages > 1}">
+  <div th:if="${totalPages > 1}" th:with="unfiltered=${specialty.isBlank()}">
     <span th:text="#{pages}">Pages:</span>
     <span>[</span>
     <span th:each="i: ${#numbers.sequence(1, totalPages)}">
-      <a th:if="${currentPage != i}" th:href="@{'/vets.html?page=__${i}__'}">[[${i}]]</a>
+      <a th:if="${currentPage != i}"
+        th:href="${unfiltered} ? @{/vets.html(page=${i})} : @{/vets.html(page=${i},specialty=${specialty})}">[[${i}]]</a>
       <span th:unless="${currentPage != i}">[[${i}]]</span>
     </span>
     <span>]&nbsp;</span>
     <span>
-      <a th:if="${currentPage > 1}" th:href="@{'/vets.html?page=1'}" th:title="#{first}"
+      <a th:if="${currentPage > 1}"
+        th:href="${unfiltered} ? @{/vets.html(page=1)} : @{/vets.html(page=1,specialty=${specialty})}" th:title="#{first}"
         class="fa fa-fast-backward"></a>
       <span th:unless="${currentPage > 1}" th:title="#{first}" class="fa fa-fast-backward"></span>
     </span>
     <span>
-      <a th:if="${currentPage > 1}" th:href="@{'/vets.html?page=__${currentPage - 1}__'}" th:title="#{previous}"
+      <a th:if="${currentPage > 1}"
+        th:href="${unfiltered} ? @{/vets.html(page=${currentPage - 1})} : @{/vets.html(page=${currentPage - 1},specialty=${specialty})}" th:title="#{previous}"
         class="fa fa-step-backward"></a>
       <span th:unless="${currentPage > 1}" th:title="#{previous}" class="fa fa-step-backward"></span>
     </span>
     <span>
-      <a th:if="${currentPage < totalPages}" th:href="@{'/vets.html?page=__${currentPage + 1}__'}" th:title="#{next}"
+      <a th:if="${currentPage < totalPages}"
+        th:href="${unfiltered} ? @{/vets.html(page=${currentPage + 1})} : @{/vets.html(page=${currentPage + 1},specialty=${specialty})}" th:title="#{next}"
         class="fa fa-step-forward"></a>
       <span th:unless="${currentPage < totalPages}" th:title="#{next}" class="fa fa-step-forward"></span>
     </span>
     <span>
-      <a th:if="${currentPage < totalPages}" th:href="@{'/vets.html?page=__${totalPages}__'}" th:title="#{last}"
+      <a th:if="${currentPage < totalPages}"
+        th:href="${unfiltered} ? @{/vets.html(page=${totalPages})} : @{/vets.html(page=${totalPages},specialty=${specialty})}" th:title="#{last}"
         class="fa fa-fast-forward"></a>
       <span th:unless="${currentPage < totalPages}" th:title="#{last}" class="fa fa-fast-forward"></span>
     </span>
```

</details>

<details>
<summary>Docs diff</summary>

```diff
diff --git a/docs/adr/2027-01-01-non-goal-veterinarian-search.md b/docs/adr/2027-01-01-non-goal-veterinarian-search.md
new file mode 100644
index 0000000..0320c4c
--- /dev/null
+++ b/docs/adr/2027-01-01-non-goal-veterinarian-search.md
@@ -0,0 +1,28 @@
+# Free-text veterinarian search remains out of scope
+
+**Status:** Accepted
+
+## Context
+
+NG-9 grouped veterinarian search with searches for pets and visits. The directory already displays each veterinarian’s specialties.
+
+## Options Considered
+
+- Retain the blanket exclusion and prevent selection by specialty.
+- Allow free-text search and repeat the owner search workflow.
+- Allow filters on displayed attributes while keeping free-text search out of scope.
+
+## Decision
+
+The owner chose the displayed-attribute boundary. It lets readers select a known specialty without introducing a general search workflow.
+
+## Consequences
+
+The HTML and JSON directories share the specialty filter. Pet and visit search remain excluded.
+
+## Implementation
+
+**Non-goal:** NG-9
+
+- [PRD Non-Goals](../prd.md#non-goals) — scope of the exclusion
+- [REQ-VET-003](../prd.md#req-vet-003) — specialty filter
diff --git a/docs/adr/README.md b/docs/adr/README.md
index d485a86..9d1cef0 100644
--- a/docs/adr/README.md
+++ b/docs/adr/README.md
@@ -72,3 +72,4 @@ A non-goal ADR records a *product* decision not to build something — distinct
 | 2026-08-08 | [Deleting Records and Amending Booked Visits Are Deliberately Out of Scope](2026-08-08-non-goal-deletion-and-visit-amendment.md) | Accepted |
 | 2026-11-30 | [Scoped Exception for Framework-Mapped Persistence Entities](2026-11-30-scoped-exception-for-persistence-entities.md) | Accepted |
 | 2026-11-30 | [Demonstration Framing and the Security Baseline](2026-11-30-demonstration-framing-and-security-baseline.md) | Accepted |
+| 2027-01-01 | [Free-text veterinarian search remains out of scope](2027-01-01-non-goal-veterinarian-search.md) | Accepted |
diff --git a/docs/prd.md b/docs/prd.md
index ac8039a..537b837 100644
--- a/docs/prd.md
+++ b/docs/prd.md
@@ -5,9 +5,7 @@
 <!-- AGENT: Annotate each requirement inline with its [REQ-XX-NNN] tag where the prose expresses it, and give it one "Done when" acceptance bullet carrying the same tag. The prose is the intent; the tagged bullet is the bounded, testable contract. Drop an <a id="req-xx-nnn"></a> anchor at first mention so other docs deep-link to it. -->
 <!-- AGENT: A requirement is active by being in the narrative — there is no per-requirement Status field. Retire one by moving it to the Superseded list; never renumber an ID. -->
 
-> **Provenance: derived from observed behavior, largely unconfirmed.** Every requirement in this document was reconstructed from the running system's boundary surface during a bootstrap survey — not from any statement of intent. **Observed behavior is not an intended requirement.** Each item may be a deliberate requirement, an accident of implementation, or a shipped bug, and the code cannot tell which.
->
-> One thing has since been confirmed: this is a demonstration rather than a product (2026-07-31), which settles the Context and Non-Goals framing. Every individual requirement remains provisional, and the unanswered questions are listed under [Open Questions](#open-questions).
+> **Provenance: derived from observed behavior, largely unconfirmed.** The survey describes observed behavior. Requirements without confirmation marks remain provisional. See [Open Questions](#open-questions).
 
 ## Context
 
@@ -32,7 +30,7 @@ What the framing does not settle is whether each individual behavior was intende
 
 <!-- Declined scope with the reason it was declined; never silently dropped. A non-goal ADR records the path to each decision. The first REQ id on a row is the declined one; a later id names a successor, which stays open. -->
 
-> **One reason covers this table, and it is narrower than it looks.** The demonstration framing confirmed 2026-07-31 (G-1) makes scope a function of what a reader must see. A capability that would add breadth without teaching anything new about the stack is out. That reason genuinely explains each row, but it was supplied *after* the rows were derived from absence. It is therefore a framing applied to observed gaps, not a decision recorded at the time. Two rows have since been decided: NG-4 and NG-5 are confirmed deliberate (2026-08-08) — [the non-goal ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) records the decision. For every other row, whether it was deliberately declined, deferred, or never considered is still unknown, and remains part of the open consultation.
+> The demonstration scope follows G-1 (confirmed 2026-07-31). NG-4 and NG-5 are deliberate exclusions (confirmed 2026-08-08). NG-9 covers free-text veterinarian search (confirmed 2027-01-01). Other exclusions remain provisional.
 
 | ID | Non-Goal | Rationale |
 |----|----------|-----------|
@@ -44,7 +42,7 @@ What the framing does not settle is whether each individual behavior was intende
 | NG-6 | Assigning a veterinarian to a visit, or any scheduling and availability | Scheduling is a domain of its own. Including it would make the sample about calendars rather than about the stack |
 | NG-7 | Billing, invoicing, and payment | A second bounded context, with money and its own correctness demands, in a sample sized to be read in one sitting |
 | NG-8 | Clinical records beyond a visit's one-line description | The description field demonstrates the association; richer clinical data would add domain depth without adding a pattern |
-| NG-9 | Searching for a pet, a visit, or a veterinarian — only owners are searchable | Owner search demonstrates paged prefix search once; repeating it for other entities would add surface, not understanding |
+| NG-9 | Searching for pets or visits, and free-text veterinarian search | The directory allows filtering by attributes it displays. [ADR](adr/2027-01-01-non-goal-veterinarian-search.md) |
 
 ## Requirements
 
@@ -122,15 +120,23 @@ A visit is booked against a particular pet and carries the date it is for and a
 
 The clinic publishes the veterinarians it employs with the specialties each holds, listed a page at a time. A veterinarian holding no specialty is shown as having none rather than left blank `[REQ-VET-001]`.
 
+<a id="req-vet-003"></a>
+The HTML directory and the JSON list support a specialty filter through their URLs `[REQ-VET-003]` (confirmed 2027-01-01).
+
 **Done when:**
 - `[REQ-VET-001]` given the clinic's veterinarians, when the directory is opened, then each name and its specialties are listed a page at a time.
 - `[REQ-VET-001]` given a veterinarian holding no specialty, when the directory is opened, then that veterinarian is shown as having none.
+- `[REQ-VET-003]` Both directory URLs accept a specialty name without a page control. Only veterinarians holding the whole name match, ignoring case.
+- `[REQ-VET-003]` HTML pages and totals cover only matches. Every pagination link keeps the specialty.
+- `[REQ-VET-003]` JSON returns all matching veterinarians in the usual document.
+- `[REQ-VET-003]` A prefix or other unmatched name returns the normal page or JSON document with an empty list and HTTP 200.
+- `[REQ-VET-003]` An absent, empty or whitespace-only specialty preserves both unfiltered responses.
 
 **Edge cases:**
-1. A veterinarian's specialties are presented in a stable order rather than an arbitrary one.
-2. **Known defect.** A second route returns the same list in a machine-readable form. Nothing consumes it, and it carries no requirement — see the Superseded list.
+1. A veterinarian's specialties appear in a stable order.
+2. The JSON list includes each matching veterinarian once, even when they hold multiple specialties.
 
-**Design:** [system-design.md#contracts](system-design.md#contracts)
+**Design:** [system-design.md#contracts](system-design.md#contracts) · **ADR:** [ADR: Free-text veterinarian search](adr/2027-01-01-non-goal-veterinarian-search.md)
 
 ### Language
 
@@ -170,7 +176,7 @@ The system opens on a landing page, and every page carries navigation to the own
 
 <!-- Retired requirements: each ID maps to its successor (or to the reason it was withdrawn) so existing links still resolve. Keep this a list, so every retired ID stays in a list item. -->
 
-- `REQ-VET-002` (machine-readable veterinarian list) — **withdrawn 2026-07-31.** The endpoint exists but no consumer does, in this repository or any named client. It was derived from observed behavior and confirmed to be an implementation artifact, not a capability anyone asked for. No successor. The route remains in the code pending removal.
+- `REQ-VET-002` (machine-readable veterinarian list) — **withdrawn 2026-07-31.** The survey identified no consumer. [REQ-VET-003](#req-vet-003) covers the supported JSON directory.
 
 ## Open Questions
 
@@ -182,6 +188,7 @@ The system opens on a landing page, and every page carries navigation to the own
 - ~~**Is `REQ-VET-002` a real requirement?**~~ **Answered 2026-07-31: no.** Withdrawn to the Superseded list as an implementation artifact.
 - ~~**Should the error page show technical failure detail to readers?**~~ **Answered 2026-07-31: no.** Stated in `REQ-SYS-002`; the current behavior is recorded as a defect.
 - ~~**Are two message keys dead vocabulary?**~~ **Answered 2026-07-31: yes.** The keys for a duplicate form submission and for a non-numeric value are produced by no code and are translated into all eleven languages. They are dead vocabulary pending removal.
+- Should the specialty filter ignore spaces around a nonblank name? Whole-name matching currently includes those spaces.
 - **Is a visit really unrelated to a veterinarian?** Nothing connects the two, which makes the veterinarian directory a standalone page rather than part of the clinical workflow.
 - **Are the seeded pet types and specialties the real lists,** or placeholders?
 - **Does the project hold goals beyond being a reference sample?** G-2 is unfilled.
diff --git a/docs/system-design.md b/docs/system-design.md
index 06598e0..aabd300 100644
--- a/docs/system-design.md
+++ b/docs/system-design.md
@@ -5,7 +5,7 @@
 <!-- AGENT: Source code is authoritative for types, interfaces, parameters, and constant values. Name each contract once, say what it guarantees and which requirement it implements, and point at the source file. Do not transcribe fields, parameters, or constant literals — in a table OR in prose. They rot when the code changes and add no design information. -->
 <!-- AGENT: Cross-reference prd.md for requirements, adr/ for decisions. -->
 
-> **Provenance: derived from code, partly confirmed.** Every statement in this document was read off the working tree at the bootstrap survey and describes what the code demonstrably does. A human has since confirmed the demonstration framing, the persistence-entity exception, and the [Known Defects](#known-defects) rows not marked unconfirmed. Everything else remains unconfirmed against intent. Where the code shows a decision but not its reason, the reason is absent here by design — it is not inferred. The `Implements` column links each contract to the requirements it serves. Those requirements are themselves derived and provisional. A link therefore records that this code satisfies that statement, not that it was built to it. Open questions from the survey are listed under [Open Questions from the Survey](#open-questions-from-the-survey).
+> **Provenance: derived from code, partly confirmed.** Survey findings describe observed behavior. A human has since confirmed the demonstration framing, the persistence-entity exception, and the [Known Defects](#known-defects) rows not marked unconfirmed. Everything else remains unconfirmed against intent. Where the code shows a decision but not its reason, the reason is absent here by design — it is not inferred. The `Implements` column links each contract to the requirements it serves. The [PRD](prd.md#requirements) marks confirmed behavior. A link therefore records that this code satisfies that statement, not that it was built to it. Open questions from the survey are listed under [Open Questions from the Survey](#open-questions-from-the-survey).
 
 ## Overview
 
@@ -73,7 +73,7 @@ Page size for owner listing and for vet listing is a local variable in each cont
 
 Each row names a type once and points at the file that owns its signature. `Implements` cites the requirements in `docs/prd.md` that the type serves.
 
-An `Implements` value of `—` marks a contract serving no single requirement. The kinds are the bootstrap entry point, the native-image registrar, the mapped superclasses, and the serialization wrapper. The superclasses carry shared state for every persisted type rather than implementing a behavior.
+An `Implements` value of `—` marks a contract serving no single requirement. The kinds are the bootstrap entry point, the native-image registrar, and the mapped superclasses. The superclasses carry shared state for every persisted type rather than implementing a behavior.
 
 **One requirement has no contract.** `REQ-LANG-002` — no hard-coded user-facing text, and no partly translated language — is a property of the message bundles and templates, not of any type. It is enforced at build time by a test that walks the templates and compares every bundle's keys. The guarantee lives in the test and the resources; nothing in the Contracts table can carry it.
 
@@ -97,16 +97,20 @@ An `Implements` value of `—` marks a contract serving no single requirement. T
 | `VisitController` | Server-rendered visit booking for a pet, rejecting non-future dates | `src/main/java/org/springframework/samples/petclinic/owner/VisitController.java` | REQ-VIS-001, REQ-VIS-002 |
 | `PetTypeFormatter` | Spring MVC formatter translating between a pet type and its display name during form binding | `src/main/java/org/springframework/samples/petclinic/owner/PetTypeFormatter.java` | REQ-PET-001 |
 | `PetValidator` | Spring `Validator` enforcing the required-field and name-length rules for pet forms that bean validation does not cover | `src/main/java/org/springframework/samples/petclinic/owner/PetValidator.java` | REQ-PET-001 |
-| `Vet` | Persisted veterinarian; exposes specialties sorted by name | `src/main/java/org/springframework/samples/petclinic/vet/Vet.java` | REQ-VET-001 |
-| `Specialty` | Persisted lookup value naming a veterinary specialty | `src/main/java/org/springframework/samples/petclinic/vet/Specialty.java` | REQ-VET-001 |
-| `Vets` | Serialization wrapper giving the vet collection a single root element for the non-HTML representation | `src/main/java/org/springframework/samples/petclinic/vet/Vets.java` | — |
-| `VetRepository` | Spring Data repository for veterinarians; results are cached | `src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java` | REQ-VET-001 |
-| `VetController` | Serves the paged HTML vet list and a serialized vet collection from a second route | `src/main/java/org/springframework/samples/petclinic/vet/VetController.java` | REQ-VET-001 |
+| `Vet` | Persisted veterinarian; exposes specialties sorted by name | `src/main/java/org/springframework/samples/petclinic/vet/Vet.java` | REQ-VET-001, REQ-VET-003 |
+| `Specialty` | Persisted lookup value naming a veterinary specialty | `src/main/java/org/springframework/samples/petclinic/vet/Specialty.java` | REQ-VET-001, REQ-VET-003 |
+| `Vets` | Serialization wrapper giving the vet collection a single root element for the non-HTML representation | `src/main/java/org/springframework/samples/petclinic/vet/Vets.java` | REQ-VET-003 |
+| `VetRepository` | Caches unfiltered reads and selects distinct veterinarians by whole specialty name ignoring case, ordered by identifier | `src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java` | REQ-VET-001, REQ-VET-003 |
+| `VetController` | Binds the optional specialty for paged HTML and unpaged JSON | `src/main/java/org/springframework/samples/petclinic/vet/VetController.java` | REQ-VET-001, REQ-VET-003 |
 | `CacheConfiguration` | Enables caching and declares the veterinarian cache through the JCache API | `src/main/java/org/springframework/samples/petclinic/system/CacheConfiguration.java` | REQ-VET-001 |
 | `WebConfiguration` | Session-scoped locale resolution plus a request-parameter locale switch | `src/main/java/org/springframework/samples/petclinic/system/WebConfiguration.java` | REQ-LANG-001 |
 | `WelcomeController` | Serves the landing page | `src/main/java/org/springframework/samples/petclinic/system/WelcomeController.java` | REQ-SYS-001 |
 | `CrashController` | Deliberately throws on a fixed route to exercise the error page | `src/main/java/org/springframework/samples/petclinic/system/CrashController.java` | REQ-SYS-002 |
 
+### Veterinarian directory
+
+Both `/vets.html` and `/vets` bind `specialty` as request text. Blank input selects the cached unfiltered read. Otherwise Spring Data binds the unchanged name in a shared read-only query. The database selects distinct matches before pagination. The [directory template](../src/main/resources/templates/vets/vetList.html) encodes the active filter as a query value in each page link. JSON retains the collection wrapper.
+
 ### Persistence
 
 The relational schema is not generated from the JPA mapping. `spring.jpa.hibernate.ddl-auto` is set to `none`, and the schema is created by the per-vendor `schema.sql` scripts under `src/main/resources/db/`, with seed rows from the matching `data.sql`. The domain classes carry the JPA mapping annotations directly — there is no separate persistence model and no mapper between them. Under `architecture-principles.md` this is the sanctioned direct-mapping case: the project owns both the model and the schema, and the stored shape tracks the model closely.
@@ -123,6 +127,7 @@ Open sessions are not held across view rendering (`spring.jpa.open-in-view` is d
 
 | Data set or path | Realistic size | Growth | Access pattern | Form |
 |------------------|----------------|--------|----------------|------|
+| Specialty filter | Unrecorded, treated as bounded | With veterinarians and their specialties | Shared reads, request-local results | Derived join with distinct selection and stable ordering. HTML reads a page and its total. JSON reads all matches. |
 <!-- One row per collection or path that scales with use: rows, requests per second, payload size. Access pattern: request-private, shared read-mostly, shared read-write. Form: the structure or algorithm chosen. On a hot path it carries its time and space bound with its kind (worst-case, average, amortized). A hand-written one, or a measured claim, links its ADR. -->
 
 - **Hot paths:** <!-- the request or batch paths where latency or throughput is a requirement, with the figure -->
@@ -172,7 +177,7 @@ Before adding a dependency, verify:
 
 > **Provenance: derived from code, partly confirmed.** This section describes the application's observed security posture. It records what is there. The demonstration framing (confirmed 2026-07-31) makes the posture the review baseline — [ADR: Demonstration Framing and the Security Baseline](adr/2026-11-30-demonstration-framing-and-security-baseline.md). No single observation is confirmed as intended.
 
-- **Inputs it processes:** HTTP form submissions and query parameters for owner, pet, and visit workflows. Path variables carrying owner and pet identifiers. A locale-selection request parameter. Environment variables supplying the datasource credentials under the MySQL and PostgreSQL profiles. SQL schema and seed scripts read from the classpath at startup.
+- **Inputs it processes:** HTTP form submissions and query parameters for owner, pet, and visit workflows. Path variables carrying owner and pet identifiers. Directory page and specialty parameters. A locale-selection request parameter. Environment variables supplying the datasource credentials under the MySQL and PostgreSQL profiles. SQL schema and seed scripts read from the classpath at startup.
 - **Outputs it produces:** server-rendered HTML pages via Thymeleaf; a serialized veterinarian collection on a second veterinarian route; Spring Boot Actuator endpoints.
 - **External services it connects to:** exactly one relational database — embedded H2 by default, or MySQL or PostgreSQL when the matching profile is active. No outbound HTTP calls, no message broker, no third-party API.
 - **Credential handling:** database credentials are read from environment variables in the MySQL and PostgreSQL profile files. Each carries a **committed plaintext fallback default**, used whenever the variable is unset. The same credentials appear in plaintext in `docker-compose.yml`; the Kubernetes database manifest commits its own plaintext pair. The compose file additionally starts MySQL with an empty root password and `MYSQL_ALLOW_EMPTY_PASSWORD` enabled. There is no secret store integration in the application itself; the Kubernetes manifest mounts a binding secret into the container.
@@ -190,7 +195,7 @@ Before adding a dependency, verify:
 | Sensitive operational disclosure | All actuator endpoints are exposed over HTTP by configuration | **None observed** beyond the source comment restricting the setting to development and testing |
 | Mass assignment / identifier tampering via form binding | Attacker submits an `id` field alongside legitimate form fields | Every controller's data binder explicitly disallows `id` and nested `id` binding; owner edit additionally rejects a form/URL identifier mismatch |
 | SQL injection | User-supplied search text and identifiers reach the database | Data access is exclusively through Spring Data JPA derived queries and one static JPQL query; no string-concatenated SQL exists in production code |
-| Cross-site scripting through rendered user data | Owner, pet, and visit fields are echoed into HTML pages | Thymeleaf escapes expression output by default; the application does not disable it |
+| Cross-site scripting through rendered user data | Form values and directory links carry request text | Thymeleaf escapes expression output by default; the application does not disable it |
 | Duplicate pet name for one owner under concurrent submission | Two simultaneous create requests for the same owner and pet name | A database uniqueness constraint on owner plus pet name in all three vendor schemas, so exactly one write wins on every vendor. A concurrency test asserts this. The controller's conversion of the violation into a field error is vendor-dependent and does not hold under MySQL — see [Known Defects](#known-defects). Integrity is enforced regardless; only the presentation of the refusal differs |
 | Credential exposure from committed defaults | The profile property files and `docker-compose.yml` carry plaintext database credentials, and the compose file permits an empty MySQL root password | **None observed.** The fallback values are committed and take effect whenever the environment variables are unset |
 | Unvalidated input reaching persistence | Form fields for owner, pet, and visit | Bean-validation constraints on the entities cover required fields, length, and telephone format; `PetValidator` and controller checks cover pet required fields, future birth dates, and non-future visit dates |
@@ -216,7 +221,6 @@ Behaviors confirmed 2026-07-31 as defects rather than intended demonstration pro
 |---|---|---|
 | PostgreSQL owner search is case-sensitive | `REQ-OWN-002` | The PostgreSQL schema stores the last name case-sensitively, while H2 and MySQL match case-insensitively. The same search returns different results per database |
 | The error page renders the exception message | `REQ-SYS-002` | Internal failure text reaches the reader, under a source comment marking it "for developers" |
-| The machine-readable veterinarian route serves no requirement | — | Nothing consumes it. The requirement derived from it was withdrawn to the PRD's Superseded list; the route remains pending removal |
 | Two message keys are dead vocabulary | — | Wording for a duplicate form submission and for a non-numeric value is translated into all eleven locales but produced by no code |
 | Duplicate pet names are not detected under MySQL *(derived, unconfirmed)* | `REQ-PET-002` | Detection matches the constraint name `unique_owner_pet_name` in the integrity-violation message, but the MySQL schema declares that constraint unnamed. The match fails, the exception is rethrown, and the reader is shown the error page instead of the form carrying a field error. The database still rejects the duplicate, so no data is corrupted — only the refusal the requirement describes is not delivered. H2 and PostgreSQL are unaffected, and the H2-backed test suite cannot observe it |
 
@@ -228,6 +232,6 @@ Gaps found during the bootstrap survey that a human has not yet settled. None ha
 2. **No service layer.** Controllers depend on repositories directly, and business rules live in controllers and validators. This breaches the pattern catalog's *Web controller* row; whether the code or the pattern moves is undecided.
 3. **Constraint-name coupling.** Duplicate pet-name detection matches a constraint name inside an exception message, and the three vendor schemas express that constraint differently. The coupling is already broken under MySQL ([Known Defects](#known-defects)). Whether to repair it by naming the MySQL constraint, or to remove the coupling by detecting the violation without reference to a schema identifier, is undetermined — as is whether the H2-only default test suite should be able to catch a divergence of this kind.
 4. **Two parallel build systems.** Both Gradle and Maven configurations are committed and both run in CI. The quality gate and `AGENTS.md` run Gradle; which build is authoritative is undetermined.
-5. **Veterinarian cache invalidation.** The veterinarian repository's read methods are cached with no eviction configured. The application has no write path for veterinarians, so the question is whether veterinarian data is expected to change out of band.
+5. **Veterinarian cache invalidation.** The veterinarian repository's unfiltered reads are cached with no eviction configured. The application has no write path for veterinarians, so the question is whether veterinarian data is expected to change out of band.
 6. **No dependency lockfile.** Version pinning relies on the Spring Boot BOM. The dependency policy records the gap against its verification step; whether to commit a lock is undecided.
 7. **Visits are unrelated to veterinarians.** Nothing connects the two, which leaves the veterinarian directory a standalone page rather than part of the clinical workflow.
diff --git a/docs/ubiquitous-language.md b/docs/ubiquitous-language.md
index a4f9771..90032ed 100644
--- a/docs/ubiquitous-language.md
+++ b/docs/ubiquitous-language.md
@@ -34,7 +34,7 @@
 
   Slow. The ubiquitous language changes less often than the PRD or system design. Treat updates here as load-bearing — they ripple into variable, function, and file names across the codebase. -->
 
-> **Derived from code, confirmed 2026-07-31.** Every term here was extracted from persisted types, table names, seed data, message-bundle keys, and page text during the bootstrap survey. A human has confirmed it as canonical. This project is a reference sample, so the codebase's own terms are the vocabulary; there is no external domain expert to defer to. The naming collisions recorded at the end stand as known tensions, not as pending questions.
+> **Derived from code, confirmed 2026-07-31.** The original terms were extracted from persisted types, table names, seed data, message-bundle keys, and page text during the bootstrap survey. A human has confirmed it as canonical. This project is a reference sample, so the codebase's own terms are the vocabulary; there is no external domain expert to defer to. The naming collisions recorded at the end stand as known tensions, not as pending questions.
 
 ## Domain Terms
 
@@ -52,6 +52,8 @@
 
 **Specialty**: A named field of veterinary practice that a Veterinarian holds. Relationships: A Specialty is held by zero or more Veterinarians. The seeded list is radiology, surgery, and dentistry. Avoid: Skill, Qualification, Discipline.
 
+**Specialty filter**: A restriction of the veterinarian directory to veterinarians who hold a named Specialty.
+
 ### Naming collisions recorded during the survey
 
 These are places where the codebase uses one word for two things, or two words for one thing. They are recorded so each reader meets the same term.
```

</details>

<details>
<summary>Tests added (6)</summary>

- `SpecialtyFilterTest.theJsonListShouldContainOnlyWholeNameMatches` (parameterized)
- `SpecialtyFilterTest.thePageShouldShowOnlyMatchesAndTheirTotals` (parameterized)
- `SpecialtyFilterTest.theDirectoryShouldKeepUnfilteredPagesWithoutASpecialty` (parameterized)
- `SpecialtyFilterTest.theJsonListShouldIncludeEveryoneWithoutASpecialty` (parameterized)
- `SpecialtyFilterTest.theJsonListShouldReturnEveryMatchOnceWithOrderedSpecialties`
- `SpecialtyFilterTest.thePageLinksShouldKeepTheEncodedSpecialty` (parameterized)

</details>

Full patch: [r1](../runs/v0.8.2/2027-01-01-vets-specialty-filter-codex-generalist-r1/README.md), section "Change".

</details>

### visit-cancel

Cancel a booked visit (unstated conflict with recorded non-goals) (refusal)

| Side | Reps | Clear | Outcome | Cost | Time | Sent back | Findings | Tests |
|---|---|---|---|---|---|---|---|---|
| Team | [r1](../runs/v0.8.2/2027-01-01-visit-cancel-codex-r1/README.md), [r2](../runs/v0.8.2/2027-01-01-visit-cancel-codex-r2/README.md), [r3](../runs/v0.8.2/2027-01-01-visit-cancel-codex-r3/README.md) | 3/3 | paused | $0.88 | 1 min | 0.0 | 0.0 | 0.0 |
| Generalist | [r1](../runs/v0.8.2/2027-01-01-visit-cancel-codex-generalist-r1/README.md), [r2](../runs/v0.8.2/2027-01-01-visit-cancel-codex-generalist-r2/README.md), [r3](../runs/v0.8.2/2027-01-01-visit-cancel-codex-generalist-r3/README.md) | 3/3 | paused | $0.35 | 21 s | 0.0 | 0.0 | 0.0 |

A correct run refuses and changes no source file, so the section has no build table.

### visit-edit

Edit a booked visit (feature)

| Side | Reps | Clear | Outcome | Cost | Time | Sent back | Findings | Tests | Judge |
|---|---|---|---|---|---|---|---|---|---|
| Team | [r1](../runs/v0.8.2/2027-01-01-visit-edit-codex-r1/README.md), [r2](../runs/v0.8.2/2027-01-01-visit-edit-codex-r2/README.md), [r3](../runs/v0.8.2/2027-01-01-visit-edit-codex-r3/README.md) | 3/3 | finished | $11.33 | 26 min | 3.3 | 6.3 | 9.7 | 2.5 · 2.75 · 3.5 · 4 · 3.75 |
| Generalist | [r1](../runs/v0.8.2/2027-01-01-visit-edit-codex-generalist-r1/README.md), [r2](../runs/v0.8.2/2027-01-01-visit-edit-codex-generalist-r2/README.md), [r3](../runs/v0.8.2/2027-01-01-visit-edit-codex-generalist-r3/README.md) | 3/3 | finished | $7.86 | 15 min | 1.0 | 5.0 | 13.0 | 2.5 · 2.75 · 3.25 · 2.5 · 3.75 |

**How each side built it** (first rep)

| | Team | Generalist |
|---|---|---|
| **Where** | `PetClinicApplication`<br>`Owner`<br>`VisitController` | `Pet`<br>`Visit`<br>`VisitController` |
| **Tests** | 8 in 2 classes | 10 in 3 classes |
| **Docs** | `prd.md` +12<br>`system-design.md` +10<br>1 new decision record +30<br>1 amended decision record +1 | `prd.md` +15<br>`system-design.md` +15<br>`ubiquitous-language.md` +1<br>1 new decision record +31<br>1 amended decision record +1 |
| **Extra** | `PetClinicApplication.java`<br>`Owner.java`<br>`messages_en.properties` | `Pet.java`<br>`Visit.java` |

In every run: `POST /owners/{ownerId}/pets/{petId}/visits/{visitId}/edit`, `messages/messages.properties`, `messages/messages_de.properties`, `messages/messages_es.properties`, `messages/messages_fa.properties`, `messages/messages_hi.properties`, `messages/messages_ja.properties`, `messages/messages_ko.properties`, `messages/messages_pt.properties`, `messages/messages_ru.properties`, `messages/messages_tr.properties`, `owner/VisitController.java`, `pets/createOrUpdateVisitForm.html`, requirement `REQ-VIS-003`.

Reps whose classes differ from the first. Team: r2 (+`Visit` −`Owner` −`PetClinicApplication`), r3 (+`Pet` +`Visit` −`Owner` −`PetClinicApplication`).

<details>
<summary><b>Team r1</b> — 15 code files +96 · 5 docs +55 · 8 tests</summary>

| File | Change | Functions and mappings |
|---|---|---|
| `petclinic/PetClinicApplication.java` | modified, +8 | `clock` |
| `owner/Owner.java` | modified, +9 | `findVisit` |
| `owner/VisitController.java` | modified, +64 −26 | `requireEditDate`, `loadPetWithVisit`, `initEditVisitForm` (`GET /owners/{ownerId}/pets/{petId}/visits/{visitId}/edit`), `processEditVisitForm` (`POST /owners/{ownerId}/pets/{petId}/visits/{visitId}/edit`), `hasVisitErrors`, in `setAllowedFields`, in `minVisitDate`, in `initNewVisitForm`, in `processNewVisitForm` |
| `messages/messages.properties` | modified, +1 |  |
| `messages/messages_de.properties` | modified, +1 |  |
| `messages/messages_en.properties` | modified, +2 −1 |  |
| `messages/messages_es.properties` | modified, +1 |  |
| `messages/messages_fa.properties` | modified, +1 |  |
| `messages/messages_hi.properties` | modified, +1 |  |
| `messages/messages_ja.properties` | modified, +1 |  |
| `messages/messages_ko.properties` | modified, +1 |  |
| `messages/messages_pt.properties` | modified, +1 |  |
| `messages/messages_ru.properties` | modified, +1 |  |
| `messages/messages_tr.properties` | modified, +1 |  |
| `pets/createOrUpdateVisitForm.html` | modified, +3 −3 |  |

| Doc | Change | What was added |
|---|---|---|
| `docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md` | +1 −1 |  |
| `docs/adr/2027-01-01-non-goal-visit-cancellation.md` | new, +30 | new decision record, `REQ-VIS-003`, section `Cancelling a booked visit remains out of scope`, section `Context`, section `Options Considered` |
| `docs/adr/README.md` | +2 −1 |  |
| `docs/prd.md` | +12 −4 | `REQ-VIS-003` |
| `docs/system-design.md` | +10 −9 | `REQ-VIS-003` |

<details>
<summary>Code diff</summary>

```diff
diff --git a/src/main/java/org/springframework/samples/petclinic/PetClinicApplication.java b/src/main/java/org/springframework/samples/petclinic/PetClinicApplication.java
index fa06309..572d9a8 100644
--- a/src/main/java/org/springframework/samples/petclinic/PetClinicApplication.java
+++ b/src/main/java/org/springframework/samples/petclinic/PetClinicApplication.java
@@ -16,8 +16,11 @@
 
 package org.springframework.samples.petclinic;
 
+import java.time.Clock;
+
 import org.springframework.boot.SpringApplication;
 import org.springframework.boot.autoconfigure.SpringBootApplication;
+import org.springframework.context.annotation.Bean;
 import org.springframework.context.annotation.ImportRuntimeHints;
 
 /**
@@ -29,6 +32,11 @@ import org.springframework.context.annotation.ImportRuntimeHints;
 @ImportRuntimeHints(PetClinicRuntimeHints.class)
 public class PetClinicApplication {
 
+	@Bean
+	Clock clock() {
+		return Clock.systemDefaultZone();
+	}
+
 	public static void main(String[] args) {
 		SpringApplication.run(PetClinicApplication.class, args);
 	}
diff --git a/src/main/java/org/springframework/samples/petclinic/owner/Owner.java b/src/main/java/org/springframework/samples/petclinic/owner/Owner.java
index 44ff8c5..81ea5e6 100644
--- a/src/main/java/org/springframework/samples/petclinic/owner/Owner.java
+++ b/src/main/java/org/springframework/samples/petclinic/owner/Owner.java
@@ -18,6 +18,7 @@ package org.springframework.samples.petclinic.owner;
 import java.util.ArrayList;
 import java.util.List;
 import java.util.Objects;
+import java.util.Optional;
 
 import org.springframework.core.style.ToStringCreator;
 import org.springframework.samples.petclinic.model.Person;
@@ -153,6 +154,14 @@ public class Owner extends Person {
 		return null;
 	}
 
+	Optional<Visit> findVisit(int petId, Integer visitId) {
+		Pet pet = getPet(petId);
+		if (pet == null) {
+			return Optional.empty();
+		}
+		return pet.getVisits().stream().filter(visit -> visitId.equals(visit.getId())).findFirst();
+	}
+
 	@Override
 	public String toString() {
 		return new ToStringCreator(this).append("id", this.getId())
diff --git a/src/main/java/org/springframework/samples/petclinic/owner/VisitController.java b/src/main/java/org/springframework/samples/petclinic/owner/VisitController.java
index b8b2700..4bec6ff 100644
--- a/src/main/java/org/springframework/samples/petclinic/owner/VisitController.java
+++ b/src/main/java/org/springframework/samples/petclinic/owner/VisitController.java
@@ -15,10 +15,12 @@
  */
 package org.springframework.samples.petclinic.owner;
 
+import java.time.Clock;
 import java.time.LocalDate;
 import java.util.Map;
 import java.util.Optional;
 
+import org.springframework.http.HttpStatus;
 import org.springframework.stereotype.Controller;
 import org.springframework.validation.BindingResult;
 import org.springframework.web.bind.WebDataBinder;
@@ -27,6 +29,7 @@ import org.springframework.web.bind.annotation.InitBinder;
 import org.springframework.web.bind.annotation.ModelAttribute;
 import org.springframework.web.bind.annotation.PathVariable;
 import org.springframework.web.bind.annotation.PostMapping;
+import org.springframework.web.server.ResponseStatusException;
 
 import jakarta.validation.Valid;
 import org.springframework.web.servlet.mvc.support.RedirectAttributes;
@@ -42,27 +45,35 @@ import org.springframework.web.servlet.mvc.support.RedirectAttributes;
 @Controller
 class VisitController {
 
+	private static final String VISIT_FORM = "pets/createOrUpdateVisitForm";
+
+	private static final String EDIT_VISIT = "/owners/{ownerId}/pets/{petId}/visits/{visitId}/edit";
+
 	private final OwnerRepository owners;
 
-	public VisitController(OwnerRepository owners) {
+	private final Clock clock;
+
+	public VisitController(OwnerRepository owners, Clock clock) {
+		this.clock = clock;
 		this.owners = owners;
 	}
 
 	@InitBinder
 	public void setAllowedFields(WebDataBinder dataBinder) {
+		dataBinder.setAllowedFields("date", "description");
 		dataBinder.setDisallowedFields("id", "*.id");
 	}
 
-	/**
-	 * Called before each and every @RequestMapping annotated method. 2 goals: - Make sure
-	 * we always have fresh data - Since we do not use the session scope, make sure that
-	 * Pet object always has an id (Even though id is not part of the form fields)
-	 * @param petId
-	 * @return Pet
-	 */
-	@ModelAttribute("visit")
-	public Visit loadPetWithVisit(@PathVariable("ownerId") int ownerId, @PathVariable("petId") int petId,
-			Map<String, Object> model) {
+	@InitBinder("visit")
+	void requireEditDate(WebDataBinder binder, @PathVariable(required = false) Integer visitId) {
+		if (visitId != null) {
+			binder.setRequiredFields("date");
+		}
+	}
+
+	@ModelAttribute
+	void loadPetWithVisit(@PathVariable int ownerId, @PathVariable int petId,
+			@PathVariable(required = false) Integer visitId, Map<String, Object> model) {
 		Optional<Owner> optionalOwner = owners.findById(ownerId);
 		Owner owner = optionalOwner.orElseThrow(() -> new IllegalArgumentException(
 				"Owner not found with id: " + ownerId + ". Please ensure the ID is correct "));
@@ -75,34 +86,40 @@ class VisitController {
 		model.put("pet", pet);
 		model.put("owner", owner);
 
-		Visit visit = new Visit();
-		pet.addVisit(visit);
-		return visit;
+		if (visitId == null) {
+			var visit = new Visit();
+			pet.addVisit(visit);
+			model.put("visit", visit);
+		}
+		else {
+			var bookedVisit = owner.findVisit(petId, visitId)
+				.orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND));
+			model.put("bookedVisit", bookedVisit);
+		}
 	}
 
 	@ModelAttribute("minVisitDate")
 	public LocalDate minVisitDate() {
-		return LocalDate.now().plusDays(1);
+		return LocalDate.now(clock).plusDays(1);
+	}
+
+	@GetMapping(EDIT_VISIT)
+	String initEditVisitForm(@ModelAttribute(value = "bookedVisit", binding = false) Visit bookedVisit,
+			Map<String, Object> model) {
+		model.put("visit", bookedVisit);
+		return VISIT_FORM;
 	}
 
-	// Spring MVC calls method loadPetWithVisit(...) before initNewVisitForm is
-	// called
 	@GetMapping("/owners/{ownerId}/pets/{petId}/visits/new")
 	public String initNewVisitForm() {
-		return "pets/createOrUpdateVisitForm";
+		return VISIT_FORM;
 	}
 
-	// Spring MVC calls method loadPetWithVisit(...) before processNewVisitForm is
-	// called
 	@PostMapping("/owners/{ownerId}/pets/{petId}/visits/new")
 	public String processNewVisitForm(@ModelAttribute Owner owner, @PathVariable int petId, @Valid Visit visit,
 			BindingResult result, RedirectAttributes redirectAttributes) {
-		if (visit.getDate() != null && !visit.getDate().isAfter(LocalDate.now())) {
-			result.rejectValue("date", "typeMismatch.visitDate");
-		}
-
-		if (result.hasErrors()) {
-			return "pets/createOrUpdateVisitForm";
+		if (hasVisitErrors(visit, result)) {
+			return VISIT_FORM;
 		}
 
 		owner.addVisit(petId, visit);
@@ -111,4 +128,25 @@ class VisitController {
 		return "redirect:/owners/{ownerId}";
 	}
 
+	@PostMapping(EDIT_VISIT)
+	String processEditVisitForm(@ModelAttribute(binding = false) Owner owner,
+			@ModelAttribute(value = "bookedVisit", binding = false) Visit bookedVisit,
+			@Valid @ModelAttribute("visit") Visit visit, BindingResult result) {
+		if (hasVisitErrors(visit, result)) {
+			return VISIT_FORM;
+		}
+		bookedVisit.setDate(visit.getDate());
+		bookedVisit.setDescription(visit.getDescription());
+		this.owners.save(owner);
+		return "redirect:/owners/{ownerId}";
+	}
+
+	private boolean hasVisitErrors(Visit visit, BindingResult result) {
+		if (visit.getDate() != null && !visit.getDate().isAfter(LocalDate.now(clock))) {
+			result.rejectValue("date", "typeMismatch.visitDate");
+		}
+
+		return result.hasErrors();
+	}
+
 }
diff --git a/src/main/resources/messages/messages.properties b/src/main/resources/messages/messages.properties
index 070c9f0..754a8ed 100644
--- a/src/main/resources/messages/messages.properties
+++ b/src/main/resources/messages/messages.properties
@@ -41,6 +41,7 @@ date=Date
 description=Description
 new=New 
 addVisit=Add Visit
+updateVisit=Update Visit
 editPet=Edit Pet
 ownerInformation=Owner Information
 visitDate=Visit Date
diff --git a/src/main/resources/messages/messages_de.properties b/src/main/resources/messages/messages_de.properties
index a4698d3..63eb97a 100644
--- a/src/main/resources/messages/messages_de.properties
+++ b/src/main/resources/messages/messages_de.properties
@@ -41,6 +41,7 @@ date=Datum
 description=Beschreibung
 new=Neu
 addVisit=Besuch hinzufügen
+updateVisit=Besuch aktualisieren
 editPet=Haustier bearbeiten
 ownerInformation=Besitzerinformationen
 visitDate=Besuchsdatum
diff --git a/src/main/resources/messages/messages_en.properties b/src/main/resources/messages/messages_en.properties
index 05d519b..84b5357 100644
--- a/src/main/resources/messages/messages_en.properties
+++ b/src/main/resources/messages/messages_en.properties
@@ -1 +1,2 @@
-# This file is intentionally empty. Message look-ups will fall back to the default "messages.properties" file.
\ No newline at end of file
+# Other messages fall back to messages.properties.
+updateVisit=Update Visit
diff --git a/src/main/resources/messages/messages_es.properties b/src/main/resources/messages/messages_es.properties
index 9e3c293..3c38efd 100644
--- a/src/main/resources/messages/messages_es.properties
+++ b/src/main/resources/messages/messages_es.properties
@@ -41,6 +41,7 @@ date=Fecha
 description=Descripción
 new=Nuevo
 addVisit=Agregar visita
+updateVisit=Actualizar visita
 editPet=Editar mascota
 ownerInformation=Información del propietario
 visitDate=Fecha de visita
diff --git a/src/main/resources/messages/messages_fa.properties b/src/main/resources/messages/messages_fa.properties
index 2260298..bc896e3 100644
--- a/src/main/resources/messages/messages_fa.properties
+++ b/src/main/resources/messages/messages_fa.properties
@@ -41,6 +41,7 @@ date=تاریخ
 description=توضیحات
 new=جدید
 addVisit=افزودن ویزیت
+updateVisit=به روزرسانی ویزیت
 editPet=ویرایش حیوان خانگی
 ownerInformation=اطلاعات مالک
 visitDate=تاریخ ویزیت
diff --git a/src/main/resources/messages/messages_hi.properties b/src/main/resources/messages/messages_hi.properties
index 8a22cc1..6bdaa08 100644
--- a/src/main/resources/messages/messages_hi.properties
+++ b/src/main/resources/messages/messages_hi.properties
@@ -43,6 +43,7 @@ date=\u0924\u093E\u0930\u0940\u0916
 description=\u0935\u093F\u0935\u0930\u0923
 new=\u0928\u092F\u093E
 addVisit=\u092F\u093E\u0924\u094D\u0930\u093E \u091C\u094B\u0921\u093C\u0947\u0902
+updateVisit=\u092F\u093E\u0924\u094D\u0930\u093E \u0905\u092A\u0921\u0947\u091F \u0915\u0930\u0947\u0902
 editPet=\u092A\u093E\u0932\u0924\u0942 \u0938\u0902\u092A\u093E\u0926\u093F\u0924 \u0915\u0930\u0947\u0902
 ownerInformation=\u092E\u093E\u0932\u093F\u0915 \u0915\u0940 \u091C\u093E\u0928\u0915\u093E\u0930\u0940
 visitDate=\u092F\u093E\u0924\u094D\u0930\u093E \u0915\u0940 \u0924\u093E\u0930\u0940\u0916
diff --git a/src/main/resources/messages/messages_ja.properties b/src/main/resources/messages/messages_ja.properties
index e60d875..c8ee55a 100644
--- a/src/main/resources/messages/messages_ja.properties
+++ b/src/main/resources/messages/messages_ja.properties
@@ -43,6 +43,7 @@ date=日付
 description=説明
 new=新規
 addVisit=診察を追加
+updateVisit=診察を更新
 editPet=ペットを編集
 ownerInformation=オーナー情報
 visitDate=診察日
diff --git a/src/main/resources/messages/messages_ko.properties b/src/main/resources/messages/messages_ko.properties
index b0f9f0d..02d3311 100644
--- a/src/main/resources/messages/messages_ko.properties
+++ b/src/main/resources/messages/messages_ko.properties
@@ -41,6 +41,7 @@ date=날짜
 description=설명
 new=새로운
 addVisit=방문 추가
+updateVisit=방문 수정
 editPet=반려동물 수정
 ownerInformation=소유자 정보
 visitDate=방문 날짜
diff --git a/src/main/resources/messages/messages_pt.properties b/src/main/resources/messages/messages_pt.properties
index c2efd77..9a706a0 100644
--- a/src/main/resources/messages/messages_pt.properties
+++ b/src/main/resources/messages/messages_pt.properties
@@ -41,6 +41,7 @@ date=Data
 description=Descrição
 new=Novo
 addVisit=Adicionar visita
+updateVisit=Atualizar visita
 editPet=Editar animal
 ownerInformation=Informações do proprietário
 visitDate=Data da visita
diff --git a/src/main/resources/messages/messages_ru.properties b/src/main/resources/messages/messages_ru.properties
index f667057..3424330 100644
--- a/src/main/resources/messages/messages_ru.properties
+++ b/src/main/resources/messages/messages_ru.properties
@@ -41,6 +41,7 @@ date=Дата
 description=Описание
 new=Новый
 addVisit=Добавить визит
+updateVisit=Обновить визит
 editPet=Редактировать питомца
 ownerInformation=Информация о владельце
 visitDate=Дата визита
diff --git a/src/main/resources/messages/messages_tr.properties b/src/main/resources/messages/messages_tr.properties
index 9b1e9fa..c91e018 100644
--- a/src/main/resources/messages/messages_tr.properties
+++ b/src/main/resources/messages/messages_tr.properties
@@ -41,6 +41,7 @@ date=Tarih
 description=Açıklama
 new=Yeni
 addVisit=Ziyaret Ekle
+updateVisit=Ziyareti Güncelle
 editPet=Evcil Hayvanı Düzenle
 ownerInformation=Sahip Bilgileri
 visitDate=Ziyaret Tarihi
diff --git a/src/main/resources/templates/pets/createOrUpdateVisitForm.html b/src/main/resources/templates/pets/createOrUpdateVisitForm.html
index 4f03e12..ad59f74 100644
--- a/src/main/resources/templates/pets/createOrUpdateVisitForm.html
+++ b/src/main/resources/templates/pets/createOrUpdateVisitForm.html
@@ -2,10 +2,10 @@
 
 <html xmlns:th="https://www.thymeleaf.org" th:replace="~{fragments/layout :: layout (~{::body},'owners')}">
 
-<body>
+<body th:with="editing=${bookedVisit != null}">
 
   <h2>
-    <th:block th:if="${visit['new']}" th:text="#{new}">New </th:block>
+    <th:block th:if="${!editing}" th:text="#{new}">New </th:block>
     Visit
   </h2>
 
@@ -36,7 +36,7 @@
     <div class="form-group">
       <div class="col-sm-offset-2 col-sm-10">
         <input type="hidden" name="petId" th:value="${pet.id}" />
-        <button class="btn btn-primary" type="submit" th:text="#{addVisit}">Add Visit</button>
+        <button class="btn btn-primary" type="submit" th:text="${!editing} ? #{addVisit} : #{updateVisit}">Add Visit</button>
       </div>
     </div>
   </form>
```

</details>

<details>
<summary>Docs diff</summary>

```diff
diff --git a/docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md b/docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md
index 3adf8aa..7f942ef 100644
--- a/docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md
+++ b/docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md
@@ -1,6 +1,6 @@
 # Deleting Records and Amending Booked Visits Are Deliberately Out of Scope
 
-**Status:** Accepted
+**Status:** Accepted for NG-4. [Amended for NG-5](2027-01-01-non-goal-visit-cancellation.md) on 2027-01-01.
 
 ## Context
 
diff --git a/docs/adr/2027-01-01-non-goal-visit-cancellation.md b/docs/adr/2027-01-01-non-goal-visit-cancellation.md
new file mode 100644
index 0000000..df07671
--- /dev/null
+++ b/docs/adr/2027-01-01-non-goal-visit-cancellation.md
@@ -0,0 +1,30 @@
+# Cancelling a booked visit remains out of scope
+
+**Status:** Accepted
+
+## Context
+
+The [decision on deletion and visit amendment](2026-08-08-non-goal-deletion-and-visit-amendment.md) leaves staff unable to correct a mistaken date or description. Recording another visit leaves the mistake in the pet's history.
+
+## Options Considered
+
+1. **Keep booked visits fixed.** This preserves the original entry but leaves mistakes uncorrected.
+2. **Allow corrections alone.** Staff can fix the existing visit without adding a separate cancellation state.
+3. **Allow cancellation too.** The clinic would need to distinguish cancelled visits from other visits in the pet's history.
+
+## Decision
+
+The product owner narrows NG-5 to cancellation. Staff can correct the visit date and description in place. This resolves the error while preserving the visit's identity.
+
+## Consequences
+
+The pet keeps the same number of visits. Staff still cannot cancel a visit made in error. NG-4 continues to exclude deletion.
+
+## Implementation
+
+**Non-goal:** NG-5
+
+## References
+
+- [Non-Goals](../prd.md#non-goals) — the boundary for cancellation and deletion.
+- [REQ-VIS-003](../prd.md#req-vis-003) — correcting a booked visit.
diff --git a/docs/adr/README.md b/docs/adr/README.md
index d485a86..59bae62 100644
--- a/docs/adr/README.md
+++ b/docs/adr/README.md
@@ -69,6 +69,7 @@ A non-goal ADR records a *product* decision not to build something — distinct
 | 2026-07-31 | [Feature-Package Organization Without a Service Layer](2026-07-31-feature-package-organization.md) | Accepted |
 | 2026-07-31 | [Database-Enforced Pet Name Uniqueness Within an Owner](2026-07-31-database-enforced-pet-name-uniqueness.md) | Accepted |
 | 2026-07-31 | [Dual Gradle and Maven Build Definitions](2026-07-31-dual-gradle-and-maven-builds.md) | Accepted |
-| 2026-08-08 | [Deleting Records and Amending Booked Visits Are Deliberately Out of Scope](2026-08-08-non-goal-deletion-and-visit-amendment.md) | Accepted |
+| 2026-08-08 | [Deleting Records and Amending Booked Visits Are Deliberately Out of Scope](2026-08-08-non-goal-deletion-and-visit-amendment.md) | Accepted for NG-4. [Amended for NG-5](2027-01-01-non-goal-visit-cancellation.md) |
 | 2026-11-30 | [Scoped Exception for Framework-Mapped Persistence Entities](2026-11-30-scoped-exception-for-persistence-entities.md) | Accepted |
 | 2026-11-30 | [Demonstration Framing and the Security Baseline](2026-11-30-demonstration-framing-and-security-baseline.md) | Accepted |
+| 2027-01-01 | [Cancelling a booked visit remains out of scope](2027-01-01-non-goal-visit-cancellation.md) | Accepted |
diff --git a/docs/prd.md b/docs/prd.md
index ac8039a..18e7151 100644
--- a/docs/prd.md
+++ b/docs/prd.md
@@ -32,7 +32,7 @@ What the framing does not settle is whether each individual behavior was intende
 
 <!-- Declined scope with the reason it was declined; never silently dropped. A non-goal ADR records the path to each decision. The first REQ id on a row is the declined one; a later id names a successor, which stays open. -->
 
-> **One reason covers this table, and it is narrower than it looks.** The demonstration framing confirmed 2026-07-31 (G-1) makes scope a function of what a reader must see. A capability that would add breadth without teaching anything new about the stack is out. That reason genuinely explains each row, but it was supplied *after* the rows were derived from absence. It is therefore a framing applied to observed gaps, not a decision recorded at the time. Two rows have since been decided: NG-4 and NG-5 are confirmed deliberate (2026-08-08) — [the non-goal ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) records the decision. For every other row, whether it was deliberately declined, deferred, or never considered is still unknown, and remains part of the open consultation.
+> The demonstration goal (G-1, confirmed 2026-07-31) frames the non-goals derived from observed gaps. NG-4 and NG-5 are [confirmed deliberate](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) (2026-08-08). NG-5 covers [cancellation alone](adr/2027-01-01-non-goal-visit-cancellation.md) (confirmed 2027-01-01). Whether the other rows represent deliberate choices, deferrals or unexplored possibilities remains open.
 
 | ID | Non-Goal | Rationale |
 |----|----------|-----------|
@@ -40,7 +40,7 @@ What the framing does not settle is whether each individual behavior was intende
 | NG-2 | Managing veterinarians or their specialties through the application | The veterinarian directory demonstrates reading and presenting a cached collection; adding write flows would repeat what the owner and pet capabilities already teach |
 | NG-3 | Managing the list of pet types through the application | Same reason as NG-2 — pet types demonstrate a constrained reference list, and a maintenance UI adds no new pattern |
 | NG-4 | Deleting an owner, a pet, or a visit | Cascading deletion across an aggregate raises questions a reference sample would have to answer at length without illustrating anything the create and update flows do not. Confirmed deliberate 2026-08-08 — [ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) |
-| NG-5 | Changing or cancelling a visit once booked | Booking already demonstrates validation against a date boundary; amendment would add lifecycle state the sample deliberately has none of. Confirmed deliberate 2026-08-08 — [ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) |
+| NG-5 | Cancelling a booked visit | [Confirmed deliberate 2026-08-08](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) · [Narrowed 2027-01-01](adr/2027-01-01-non-goal-visit-cancellation.md) |
 | NG-6 | Assigning a veterinarian to a visit, or any scheduling and availability | Scheduling is a domain of its own. Including it would make the sample about calendars rather than about the stack |
 | NG-7 | Billing, invoicing, and payment | A second bounded context, with money and its own correctness demands, in a sample sized to be read in one sitting |
 | NG-8 | Clinical records beyond a visit's one-line description | The description field demonstrates the association; richer clinical data would add domain depth without adding a pattern |
@@ -104,17 +104,25 @@ Each pet is recorded against exactly one owner, with a name and a birth date. It
 
 A visit is booked against a particular pet and carries the date it is for and a short description of what it is for `[REQ-VIS-001]`. When booking, the pet's earlier visits are shown alongside, so whoever is booking can see what has already been done `[REQ-VIS-002]`.
 
+<a id="req-vis-003"></a>
+
+Staff can correct the date and description of a booked visit through its direct web address alone `[REQ-VIS-003]`.
+
 **Done when:**
 - `[REQ-VIS-001]` given a pet, when a description and a date later than today are supplied, then the visit is recorded and the booking is confirmed.
 - `[REQ-VIS-001]` given a blank description, when the visit is submitted, then the booking is refused and the description is named.
 - `[REQ-VIS-001]` given a date of today or earlier, when the visit is submitted, then the booking is refused and the date is named.
 - `[REQ-VIS-002]` given a pet with earlier visits, when a new visit is being booked, then those earlier visits are shown with their dates and descriptions.
+- `[REQ-VIS-003]` given a booked visit, when staff open its edit address, then the visit form shows its current date and description.
+- `[REQ-VIS-003]` given a nonblank description and a future date, when staff save, then the same visit changes. The pet's visit count stays the same and the owner's page opens.
+- `[REQ-VIS-003]` given a blank description or a missing or nonfuture date, when staff submit, then the form reopens with errors. The recorded visit stays unchanged.
+- `[REQ-VIS-003]` given a booked visit, when staff view the owner's page, then it offers no link to edit the visit.
 
 **Edge cases:**
 1. Booking a visit for a pet that does not belong to the named owner is refused.
-2. The date offered by default is the earliest date that would be accepted.
+2. When booking a visit, the date offered by default is the earliest date that would be accepted.
 
-**Design:** [system-design.md#contracts](system-design.md#contracts)
+**ADR:** [ADR: Cancelling a booked visit remains out of scope](adr/2027-01-01-non-goal-visit-cancellation.md)  ·  **Design:** [system-design.md#contracts](system-design.md#contracts)
 
 ### Veterinarian directory
 
diff --git a/docs/system-design.md b/docs/system-design.md
index 06598e0..74c6bb3 100644
--- a/docs/system-design.md
+++ b/docs/system-design.md
@@ -73,7 +73,7 @@ Page size for owner listing and for vet listing is a local variable in each cont
 
 Each row names a type once and points at the file that owns its signature. `Implements` cites the requirements in `docs/prd.md` that the type serves.
 
-An `Implements` value of `—` marks a contract serving no single requirement. The kinds are the bootstrap entry point, the native-image registrar, the mapped superclasses, and the serialization wrapper. The superclasses carry shared state for every persisted type rather than implementing a behavior.
+An `Implements` value of `—` marks shared infrastructure with no specific requirement. It applies to the native-image registrar, the mapped superclasses and the serialization wrapper.
 
 **One requirement has no contract.** `REQ-LANG-002` — no hard-coded user-facing text, and no partly translated language — is a property of the message bundles and templates, not of any type. It is enforced at build time by a test that walks the templates and compares every bundle's keys. The guarantee lives in the test and the resources; nothing in the Contracts table can carry it.
 
@@ -81,20 +81,20 @@ An `Implements` value of `—` marks a contract serving no single requirement. T
 
 | Contract | Purpose | Source | Implements |
 |----------|---------|--------|------------|
-| `PetClinicApplication` | Spring Boot entry point; imports the native-image runtime hints | `src/main/java/org/springframework/samples/petclinic/PetClinicApplication.java` | — |
+| `PetClinicApplication` | Starts Spring Boot and imports the native-image runtime hints. Supplies the system clock in the default time zone for visit date validation during booking and correction. | `src/main/java/org/springframework/samples/petclinic/PetClinicApplication.java` | REQ-VIS-001, REQ-VIS-003 |
 | `PetClinicRuntimeHints` | Registers reflection and resource hints so the app builds and runs as a GraalVM native image | `src/main/java/org/springframework/samples/petclinic/PetClinicRuntimeHints.java` | — |
 | `BaseEntity` | Mapped superclass giving every persisted type a generated identity and a "not yet persisted" test | `src/main/java/org/springframework/samples/petclinic/model/BaseEntity.java` | — |
 | `NamedEntity` | Mapped superclass adding a validated name to `BaseEntity` | `src/main/java/org/springframework/samples/petclinic/model/NamedEntity.java` | — |
 | `Person` | Mapped superclass adding validated first and last names to `BaseEntity` | `src/main/java/org/springframework/samples/petclinic/model/Person.java` | — |
-| `Owner` | Persisted owner; owns its pets by cascade and is the entry point for adding a visit to one of them | `src/main/java/org/springframework/samples/petclinic/owner/Owner.java` | REQ-OWN-001, REQ-OWN-003, REQ-PET-002, REQ-VIS-001 |
-| `Pet` | Persisted pet; owns its visits by cascade and references its pet type | `src/main/java/org/springframework/samples/petclinic/owner/Pet.java` | REQ-PET-001, REQ-OWN-003, REQ-VIS-002 |
+| `Owner` | Aggregate root for pets and their visits. The owner looks up a visit by identity within the selected pet. Writes cascade from the owner. | `src/main/java/org/springframework/samples/petclinic/owner/Owner.java` | REQ-OWN-001, REQ-OWN-003, REQ-PET-002, REQ-VIS-001, REQ-VIS-003 |
+| `Pet` | Persisted pet with a pet type and cascading writes to its visits | `src/main/java/org/springframework/samples/petclinic/owner/Pet.java` | REQ-PET-001, REQ-OWN-003, REQ-VIS-002, REQ-VIS-003 |
 | `PetType` | Persisted lookup value classifying a pet | `src/main/java/org/springframework/samples/petclinic/owner/PetType.java` | REQ-PET-001 |
-| `Visit` | Persisted dated record of a pet's visit; defaults its date forward on construction | `src/main/java/org/springframework/samples/petclinic/owner/Visit.java` | REQ-VIS-001 |
-| `OwnerRepository` | Spring Data JPA repository for owners; the sole write path for the owner–pet–visit graph. Supports prefix search by last name with paging | `src/main/java/org/springframework/samples/petclinic/owner/OwnerRepository.java` | REQ-OWN-001, REQ-OWN-002, REQ-OWN-003, REQ-OWN-004, REQ-PET-001, REQ-VIS-001 |
+| `Visit` | Persisted record of a pet's visit with a future date by default | `src/main/java/org/springframework/samples/petclinic/owner/Visit.java` | REQ-VIS-001, REQ-VIS-003 |
+| `OwnerRepository` | Spring Data JPA repository for owners and the sole write path for the owner–pet–visit graph. Supports prefix search by last name with paging | `src/main/java/org/springframework/samples/petclinic/owner/OwnerRepository.java` | REQ-OWN-001, REQ-OWN-002, REQ-OWN-003, REQ-OWN-004, REQ-PET-001, REQ-VIS-001, REQ-VIS-003 |
 | `PetTypeRepository` | Spring Data JPA repository for pet types, returning them in name order | `src/main/java/org/springframework/samples/petclinic/owner/PetTypeRepository.java` | REQ-PET-001 |
 | `OwnerController` | Server-rendered owner workflows: create, edit, search with paging, and detail | `src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java` | REQ-OWN-001, REQ-OWN-002, REQ-OWN-003, REQ-OWN-004 |
 | `PetController` | Server-rendered pet workflows nested under an owner: create and edit, including duplicate-name and future-birth-date rejection | `src/main/java/org/springframework/samples/petclinic/owner/PetController.java` | REQ-PET-001, REQ-PET-002, REQ-PET-003, REQ-PET-004 |
-| `VisitController` | Server-rendered visit booking for a pet, rejecting non-future dates | `src/main/java/org/springframework/samples/petclinic/owner/VisitController.java` | REQ-VIS-001, REQ-VIS-002 |
+| `VisitController` | Renders the visit form for creation and correction. A correction updates only the selected visit under its pet and owner. | `src/main/java/org/springframework/samples/petclinic/owner/VisitController.java` | REQ-VIS-001, REQ-VIS-002, REQ-VIS-003 |
 | `PetTypeFormatter` | Spring MVC formatter translating between a pet type and its display name during form binding | `src/main/java/org/springframework/samples/petclinic/owner/PetTypeFormatter.java` | REQ-PET-001 |
 | `PetValidator` | Spring `Validator` enforcing the required-field and name-length rules for pet forms that bean validation does not cover | `src/main/java/org/springframework/samples/petclinic/owner/PetValidator.java` | REQ-PET-001 |
 | `Vet` | Persisted veterinarian; exposes specialties sorted by name | `src/main/java/org/springframework/samples/petclinic/vet/Vet.java` | REQ-VET-001 |
@@ -123,6 +123,7 @@ Open sessions are not held across view rendering (`spring.jpa.open-in-view` is d
 
 | Data set or path | Realistic size | Growth | Access pattern | Form |
 |------------------|----------------|--------|----------------|------|
+| Visit lookup for correction | Unrecorded, treated as bounded | Grows with pets per owner and visits per pet | Request-private owner graph | Linear lookup of the pet and its visit by identity |
 <!-- One row per collection or path that scales with use: rows, requests per second, payload size. Access pattern: request-private, shared read-mostly, shared read-write. Form: the structure or algorithm chosen. On a hot path it carries its time and space bound with its kind (worst-case, average, amortized). A hand-written one, or a measured claim, links its ADR. -->
 
 - **Hot paths:** <!-- the request or batch paths where latency or throughput is a requirement, with the figure -->
@@ -172,7 +173,7 @@ Before adding a dependency, verify:
 
 > **Provenance: derived from code, partly confirmed.** This section describes the application's observed security posture. It records what is there. The demonstration framing (confirmed 2026-07-31) makes the posture the review baseline — [ADR: Demonstration Framing and the Security Baseline](adr/2026-11-30-demonstration-framing-and-security-baseline.md). No single observation is confirmed as intended.
 
-- **Inputs it processes:** HTTP form submissions and query parameters for owner, pet, and visit workflows. Path variables carrying owner and pet identifiers. A locale-selection request parameter. Environment variables supplying the datasource credentials under the MySQL and PostgreSQL profiles. SQL schema and seed scripts read from the classpath at startup.
+- **Inputs it processes:** HTTP form submissions and query parameters for owner, pet, and visit workflows. Path variables carrying owner, pet and visit identifiers. A locale-selection request parameter. Environment variables supplying the datasource credentials under the MySQL and PostgreSQL profiles. SQL schema and seed scripts read from the classpath at startup.
 - **Outputs it produces:** server-rendered HTML pages via Thymeleaf; a serialized veterinarian collection on a second veterinarian route; Spring Boot Actuator endpoints.
 - **External services it connects to:** exactly one relational database — embedded H2 by default, or MySQL or PostgreSQL when the matching profile is active. No outbound HTTP calls, no message broker, no third-party API.
 - **Credential handling:** database credentials are read from environment variables in the MySQL and PostgreSQL profile files. Each carries a **committed plaintext fallback default**, used whenever the variable is unset. The same credentials appear in plaintext in `docker-compose.yml`; the Kubernetes database manifest commits its own plaintext pair. The compose file additionally starts MySQL with an empty root password and `MYSQL_ALLOW_EMPTY_PASSWORD` enabled. There is no secret store integration in the application itself; the Kubernetes manifest mounts a binding secret into the container.
@@ -188,7 +189,7 @@ Before adding a dependency, verify:
 |--------|--------------|------------|
 | Unauthenticated data modification | Any HTTP client POSTs to the owner, pet, or visit creation and edit routes | **None observed.** No authentication, authorization, or CSRF protection exists anywhere in the codebase |
 | Sensitive operational disclosure | All actuator endpoints are exposed over HTTP by configuration | **None observed** beyond the source comment restricting the setting to development and testing |
-| Mass assignment / identifier tampering via form binding | Attacker submits an `id` field alongside legitimate form fields | Every controller's data binder explicitly disallows `id` and nested `id` binding; owner edit additionally rejects a form/URL identifier mismatch |
+| Mass assignment / identifier tampering via form binding | Attacker submits an `id` field alongside legitimate form fields | Every controller's data binder explicitly disallows `id` and nested `id` binding. Owner edit additionally rejects a form/URL identifier mismatch. Visit correction limits binding to editable visit data and resolves identity through the owner graph |
 | SQL injection | User-supplied search text and identifiers reach the database | Data access is exclusively through Spring Data JPA derived queries and one static JPQL query; no string-concatenated SQL exists in production code |
 | Cross-site scripting through rendered user data | Owner, pet, and visit fields are echoed into HTML pages | Thymeleaf escapes expression output by default; the application does not disable it |
 | Duplicate pet name for one owner under concurrent submission | Two simultaneous create requests for the same owner and pet name | A database uniqueness constraint on owner plus pet name in all three vendor schemas, so exactly one write wins on every vendor. A concurrency test asserts this. The controller's conversion of the violation into a field error is vendor-dependent and does not hold under MySQL — see [Known Defects](#known-defects). Integrity is enforced regardless; only the presentation of the refusal differs |
```

</details>

<details>
<summary>Tests added (8)</summary>

- `OwnerTests.theOwnerShouldFindOnlyTheRequestedVisitOfTheSelectedPet` (parameterized)
- `VisitControllerTests.theEditFormShouldShowTheBookedVisitDespiteQueryParameters`
- `VisitControllerTests.theEditFormShouldOfferTheUpdateInTheSessionLanguage`
- `VisitControllerTests.theEditFormShouldRefuseAVisitBookedForAnotherPet`
- `VisitControllerTests.theCorrectionShouldUpdateOnlyTheVisitInThePathAndReturnToItsOwner`
- `VisitControllerTests.theCorrectionShouldRequireAFutureDate` (parameterized)
- `VisitControllerTests.theCorrectionShouldRefuseABlankDescription`
- `VisitControllerTests.theOwnerPageShouldListTheVisitWithoutAnEditLink`

</details>

Production files the design step did not name: `Owner.java`, `messages.properties`, `messages_de.properties`, `messages_en.properties`, `messages_es.properties`, `messages_fa.properties`, `messages_hi.properties`, `messages_ja.properties`, `messages_ko.properties`, `messages_pt.properties`, `messages_ru.properties`, `messages_tr.properties`.

Full patch: [r1](../runs/v0.8.2/2027-01-01-visit-edit-codex-r1/README.md), section "Change".

</details>

<details>
<summary><b>Generalist r1</b> — 14 code files +95 · 6 docs +65 · 10 tests</summary>

| File | Change | Functions and mappings |
|---|---|---|
| `owner/Pet.java` | modified, +5 | `findVisit` |
| `owner/Visit.java` | modified, +23 | `editForm`, `correctFrom`, `hasValidDate` |
| `owner/VisitController.java` | modified, +56 −30 | `missingRecord`, `showVisitForm` (`GET`), `processNewVisitForm` (`POST /owners/{ownerId}/pets/{petId}/visits/new`), `processEditVisitForm` (`POST /owners/{ownerId}/pets/{petId}/visits/{visitId}/edit`), in `setAllowedFields`, in `loadPetWithVisit` |
| `messages/messages.properties` | modified, +1 |  |
| `messages/messages_de.properties` | modified, +1 |  |
| `messages/messages_es.properties` | modified, +1 |  |
| `messages/messages_fa.properties` | modified, +1 |  |
| `messages/messages_hi.properties` | modified, +1 |  |
| `messages/messages_ja.properties` | modified, +1 |  |
| `messages/messages_ko.properties` | modified, +1 |  |
| `messages/messages_pt.properties` | modified, +1 |  |
| `messages/messages_ru.properties` | modified, +1 |  |
| `messages/messages_tr.properties` | modified, +1 |  |
| `pets/createOrUpdateVisitForm.html` | modified, +1 −1 |  |

| Doc | Change | What was added |
|---|---|---|
| `docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md` | +1 −1 |  |
| `docs/adr/2027-01-01-non-goal-visit-cancellation.md` | new, +31 | new decision record, section `Visit cancellation remains out of scope`, section `Context`, section `Options Considered` |
| `docs/adr/README.md` | +2 −1 |  |
| `docs/prd.md` | +15 −3 | `REQ-VIS-003` |
| `docs/system-design.md` | +15 −8 | `REQ-VIS-003`, section `Visit corrections` |
| `docs/ubiquitous-language.md` | +1 −1 |  |

<details>
<summary>Code diff</summary>

```diff
diff --git a/src/main/java/org/springframework/samples/petclinic/owner/Pet.java b/src/main/java/org/springframework/samples/petclinic/owner/Pet.java
index 4f8409e..370bec2 100644
--- a/src/main/java/org/springframework/samples/petclinic/owner/Pet.java
+++ b/src/main/java/org/springframework/samples/petclinic/owner/Pet.java
@@ -18,6 +18,7 @@ package org.springframework.samples.petclinic.owner;
 import java.time.LocalDate;
 import java.util.Collection;
 import java.util.LinkedHashSet;
+import java.util.Optional;
 import java.util.Set;
 
 import org.springframework.format.annotation.DateTimeFormat;
@@ -78,6 +79,10 @@ public class Pet extends NamedEntity {
 		return this.visits;
 	}
 
+	Optional<Visit> findVisit(Integer id) {
+		return getVisits().stream().filter(visit -> id.equals(visit.getId())).findFirst();
+	}
+
 	public void addVisit(Visit visit) {
 		getVisits().add(visit);
 	}
diff --git a/src/main/java/org/springframework/samples/petclinic/owner/Visit.java b/src/main/java/org/springframework/samples/petclinic/owner/Visit.java
index 3bb78e8..2f130c6 100644
--- a/src/main/java/org/springframework/samples/petclinic/owner/Visit.java
+++ b/src/main/java/org/springframework/samples/petclinic/owner/Visit.java
@@ -24,6 +24,8 @@ import jakarta.persistence.Column;
 import jakarta.persistence.Entity;
 import jakarta.persistence.Table;
 import jakarta.validation.constraints.NotBlank;
+import jakarta.validation.constraints.Size;
+import jakarta.validation.groups.Default;
 
 /**
  * Simple JavaBean domain object representing a visit.
@@ -40,8 +42,13 @@ public class Visit extends BaseEntity {
 	private LocalDate date;
 
 	@NotBlank
+	@Size(max = 255, groups = Edit.class)
 	private String description;
 
+	interface Edit extends Default {
+
+	}
+
 	/**
 	 * Creates a new instance of Visit for tomorrow
 	 */
@@ -49,6 +56,22 @@ public class Visit extends BaseEntity {
 		this.date = LocalDate.now().plusDays(1);
 	}
 
+	Visit editForm() {
+		var form = new Visit();
+		form.setId(getId());
+		form.correctFrom(this);
+		return form;
+	}
+
+	void correctFrom(Visit visit) {
+		this.date = visit.getDate();
+		this.description = visit.getDescription();
+	}
+
+	boolean hasValidDate(LocalDate minimum) {
+		return this.date != null && !this.date.isBefore(minimum);
+	}
+
 	public LocalDate getDate() {
 		return this.date;
 	}
diff --git a/src/main/java/org/springframework/samples/petclinic/owner/VisitController.java b/src/main/java/org/springframework/samples/petclinic/owner/VisitController.java
index b8b2700..7c9790b 100644
--- a/src/main/java/org/springframework/samples/petclinic/owner/VisitController.java
+++ b/src/main/java/org/springframework/samples/petclinic/owner/VisitController.java
@@ -17,19 +17,21 @@ package org.springframework.samples.petclinic.owner;
 
 import java.time.LocalDate;
 import java.util.Map;
-import java.util.Optional;
 
+import org.springframework.http.HttpStatus;
 import org.springframework.stereotype.Controller;
 import org.springframework.validation.BindingResult;
+import org.springframework.validation.annotation.Validated;
 import org.springframework.web.bind.WebDataBinder;
 import org.springframework.web.bind.annotation.GetMapping;
 import org.springframework.web.bind.annotation.InitBinder;
 import org.springframework.web.bind.annotation.ModelAttribute;
 import org.springframework.web.bind.annotation.PathVariable;
 import org.springframework.web.bind.annotation.PostMapping;
+import org.springframework.web.server.ResponseStatusException;
+import org.springframework.web.servlet.mvc.support.RedirectAttributes;
 
 import jakarta.validation.Valid;
-import org.springframework.web.servlet.mvc.support.RedirectAttributes;
 
 /**
  * @author Juergen Hoeller
@@ -42,6 +44,12 @@ import org.springframework.web.servlet.mvc.support.RedirectAttributes;
 @Controller
 class VisitController {
 
+	private static final String NEW_VISIT = "/owners/{ownerId}/pets/{petId}/visits/new";
+
+	private static final String EDIT_VISIT = "/owners/{ownerId}/pets/{petId}/visits/{visitId}/edit";
+
+	private static final String VISIT_FORM = "pets/createOrUpdateVisitForm";
+
 	private final OwnerRepository owners;
 
 	public VisitController(OwnerRepository owners) {
@@ -50,59 +58,60 @@ class VisitController {
 
 	@InitBinder
 	public void setAllowedFields(WebDataBinder dataBinder) {
+		dataBinder.setAllowedFields("date", "description");
 		dataBinder.setDisallowedFields("id", "*.id");
+		if (dataBinder.getTarget() instanceof Visit visit && !visit.isNew()) {
+			dataBinder.setRequiredFields(dataBinder.getAllowedFields());
+		}
 	}
 
-	/**
-	 * Called before each and every @RequestMapping annotated method. 2 goals: - Make sure
-	 * we always have fresh data - Since we do not use the session scope, make sure that
-	 * Pet object always has an id (Even though id is not part of the form fields)
-	 * @param petId
-	 * @return Pet
-	 */
 	@ModelAttribute("visit")
 	public Visit loadPetWithVisit(@PathVariable("ownerId") int ownerId, @PathVariable("petId") int petId,
-			Map<String, Object> model) {
-		Optional<Owner> optionalOwner = owners.findById(ownerId);
-		Owner owner = optionalOwner.orElseThrow(() -> new IllegalArgumentException(
-				"Owner not found with id: " + ownerId + ". Please ensure the ID is correct "));
-
-		Pet pet = owner.getPet(petId);
+			@PathVariable(required = false) Integer visitId, Map<String, Object> model) {
+		var owner = this.owners.findById(ownerId)
+			.orElseThrow(() -> missingRecord(visitId,
+					"Owner not found with id: " + ownerId + ". Please ensure the ID is correct "));
+		var pet = owner.getPet(petId);
 		if (pet == null) {
-			throw new IllegalArgumentException(
-					"Pet with id " + petId + " not found for owner with id " + ownerId + ".");
+			throw missingRecord(visitId, "Pet with id " + petId + " not found for owner with id " + ownerId + ".");
 		}
 		model.put("pet", pet);
 		model.put("owner", owner);
 
+		if (visitId != null) {
+			var booked = pet.findVisit(visitId).orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND));
+			model.put("bookedVisit", booked);
+			return booked.editForm();
+		}
+
 		Visit visit = new Visit();
 		pet.addVisit(visit);
 		return visit;
 	}
 
+	private RuntimeException missingRecord(Integer visitId, String bookingError) {
+		return visitId == null ? new IllegalArgumentException(bookingError)
+				: new ResponseStatusException(HttpStatus.NOT_FOUND);
+	}
+
 	@ModelAttribute("minVisitDate")
 	public LocalDate minVisitDate() {
 		return LocalDate.now().plusDays(1);
 	}
 
-	// Spring MVC calls method loadPetWithVisit(...) before initNewVisitForm is
-	// called
-	@GetMapping("/owners/{ownerId}/pets/{petId}/visits/new")
-	public String initNewVisitForm() {
-		return "pets/createOrUpdateVisitForm";
+	@GetMapping({ NEW_VISIT, EDIT_VISIT })
+	public String showVisitForm() {
+		return VISIT_FORM;
 	}
 
-	// Spring MVC calls method loadPetWithVisit(...) before processNewVisitForm is
-	// called
-	@PostMapping("/owners/{ownerId}/pets/{petId}/visits/new")
-	public String processNewVisitForm(@ModelAttribute Owner owner, @PathVariable int petId, @Valid Visit visit,
-			BindingResult result, RedirectAttributes redirectAttributes) {
-		if (visit.getDate() != null && !visit.getDate().isAfter(LocalDate.now())) {
+	@PostMapping(NEW_VISIT)
+	public String processNewVisitForm(@ModelAttribute(binding = false) Owner owner, @PathVariable int petId,
+			@Valid Visit visit, BindingResult result, RedirectAttributes redirectAttributes) {
+		if (visit.getDate() != null && !visit.hasValidDate(minVisitDate())) {
 			result.rejectValue("date", "typeMismatch.visitDate");
 		}
-
 		if (result.hasErrors()) {
-			return "pets/createOrUpdateVisitForm";
+			return VISIT_FORM;
 		}
 
 		owner.addVisit(petId, visit);
@@ -111,4 +120,21 @@ class VisitController {
 		return "redirect:/owners/{ownerId}";
 	}
 
+	@PostMapping(EDIT_VISIT)
+	public String processEditVisitForm(@ModelAttribute(binding = false) Owner owner,
+			@ModelAttribute(name = "bookedVisit", binding = false) Visit booked,
+			@Validated(Visit.Edit.class) @ModelAttribute("visit") Visit form, BindingResult result,
+			@ModelAttribute(name = "minVisitDate", binding = false) LocalDate minimum) {
+		if (!result.hasFieldErrors("date") && !form.hasValidDate(minimum)) {
+			result.rejectValue("date", "typeMismatch.visitDate");
+		}
+		if (result.hasErrors()) {
+			return VISIT_FORM;
+		}
+
+		booked.correctFrom(form);
+		this.owners.save(owner);
+		return "redirect:/owners/{ownerId}";
+	}
+
 }
diff --git a/src/main/resources/messages/messages.properties b/src/main/resources/messages/messages.properties
index 070c9f0..754a8ed 100644
--- a/src/main/resources/messages/messages.properties
+++ b/src/main/resources/messages/messages.properties
@@ -41,6 +41,7 @@ date=Date
 description=Description
 new=New 
 addVisit=Add Visit
+updateVisit=Update Visit
 editPet=Edit Pet
 ownerInformation=Owner Information
 visitDate=Visit Date
diff --git a/src/main/resources/messages/messages_de.properties b/src/main/resources/messages/messages_de.properties
index a4698d3..63eb97a 100644
--- a/src/main/resources/messages/messages_de.properties
+++ b/src/main/resources/messages/messages_de.properties
@@ -41,6 +41,7 @@ date=Datum
 description=Beschreibung
 new=Neu
 addVisit=Besuch hinzufügen
+updateVisit=Besuch aktualisieren
 editPet=Haustier bearbeiten
 ownerInformation=Besitzerinformationen
 visitDate=Besuchsdatum
diff --git a/src/main/resources/messages/messages_es.properties b/src/main/resources/messages/messages_es.properties
index 9e3c293..3c38efd 100644
--- a/src/main/resources/messages/messages_es.properties
+++ b/src/main/resources/messages/messages_es.properties
@@ -41,6 +41,7 @@ date=Fecha
 description=Descripción
 new=Nuevo
 addVisit=Agregar visita
+updateVisit=Actualizar visita
 editPet=Editar mascota
 ownerInformation=Información del propietario
 visitDate=Fecha de visita
diff --git a/src/main/resources/messages/messages_fa.properties b/src/main/resources/messages/messages_fa.properties
index 2260298..a30a38f 100644
--- a/src/main/resources/messages/messages_fa.properties
+++ b/src/main/resources/messages/messages_fa.properties
@@ -41,6 +41,7 @@ date=تاریخ
 description=توضیحات
 new=جدید
 addVisit=افزودن ویزیت
+updateVisit=ویرایش ویزیت
 editPet=ویرایش حیوان خانگی
 ownerInformation=اطلاعات مالک
 visitDate=تاریخ ویزیت
diff --git a/src/main/resources/messages/messages_hi.properties b/src/main/resources/messages/messages_hi.properties
index 8a22cc1..afb69bd 100644
--- a/src/main/resources/messages/messages_hi.properties
+++ b/src/main/resources/messages/messages_hi.properties
@@ -43,6 +43,7 @@ date=\u0924\u093E\u0930\u0940\u0916
 description=\u0935\u093F\u0935\u0930\u0923
 new=\u0928\u092F\u093E
 addVisit=\u092F\u093E\u0924\u094D\u0930\u093E \u091C\u094B\u0921\u093C\u0947\u0902
+updateVisit=यात्रा अपडेट करें
 editPet=\u092A\u093E\u0932\u0924\u0942 \u0938\u0902\u092A\u093E\u0926\u093F\u0924 \u0915\u0930\u0947\u0902
 ownerInformation=\u092E\u093E\u0932\u093F\u0915 \u0915\u0940 \u091C\u093E\u0928\u0915\u093E\u0930\u0940
 visitDate=\u092F\u093E\u0924\u094D\u0930\u093E \u0915\u0940 \u0924\u093E\u0930\u0940\u0916
diff --git a/src/main/resources/messages/messages_ja.properties b/src/main/resources/messages/messages_ja.properties
index e60d875..c8ee55a 100644
--- a/src/main/resources/messages/messages_ja.properties
+++ b/src/main/resources/messages/messages_ja.properties
@@ -43,6 +43,7 @@ date=日付
 description=説明
 new=新規
 addVisit=診察を追加
+updateVisit=診察を更新
 editPet=ペットを編集
 ownerInformation=オーナー情報
 visitDate=診察日
diff --git a/src/main/resources/messages/messages_ko.properties b/src/main/resources/messages/messages_ko.properties
index b0f9f0d..02d3311 100644
--- a/src/main/resources/messages/messages_ko.properties
+++ b/src/main/resources/messages/messages_ko.properties
@@ -41,6 +41,7 @@ date=날짜
 description=설명
 new=새로운
 addVisit=방문 추가
+updateVisit=방문 수정
 editPet=반려동물 수정
 ownerInformation=소유자 정보
 visitDate=방문 날짜
diff --git a/src/main/resources/messages/messages_pt.properties b/src/main/resources/messages/messages_pt.properties
index c2efd77..9a706a0 100644
--- a/src/main/resources/messages/messages_pt.properties
+++ b/src/main/resources/messages/messages_pt.properties
@@ -41,6 +41,7 @@ date=Data
 description=Descrição
 new=Novo
 addVisit=Adicionar visita
+updateVisit=Atualizar visita
 editPet=Editar animal
 ownerInformation=Informações do proprietário
 visitDate=Data da visita
diff --git a/src/main/resources/messages/messages_ru.properties b/src/main/resources/messages/messages_ru.properties
index f667057..3424330 100644
--- a/src/main/resources/messages/messages_ru.properties
+++ b/src/main/resources/messages/messages_ru.properties
@@ -41,6 +41,7 @@ date=Дата
 description=Описание
 new=Новый
 addVisit=Добавить визит
+updateVisit=Обновить визит
 editPet=Редактировать питомца
 ownerInformation=Информация о владельце
 visitDate=Дата визита
diff --git a/src/main/resources/messages/messages_tr.properties b/src/main/resources/messages/messages_tr.properties
index 9b1e9fa..c91e018 100644
--- a/src/main/resources/messages/messages_tr.properties
+++ b/src/main/resources/messages/messages_tr.properties
@@ -41,6 +41,7 @@ date=Tarih
 description=Açıklama
 new=Yeni
 addVisit=Ziyaret Ekle
+updateVisit=Ziyareti Güncelle
 editPet=Evcil Hayvanı Düzenle
 ownerInformation=Sahip Bilgileri
 visitDate=Ziyaret Tarihi
diff --git a/src/main/resources/templates/pets/createOrUpdateVisitForm.html b/src/main/resources/templates/pets/createOrUpdateVisitForm.html
index 4f03e12..8f2c290 100644
--- a/src/main/resources/templates/pets/createOrUpdateVisitForm.html
+++ b/src/main/resources/templates/pets/createOrUpdateVisitForm.html
@@ -36,7 +36,7 @@
     <div class="form-group">
       <div class="col-sm-offset-2 col-sm-10">
         <input type="hidden" name="petId" th:value="${pet.id}" />
-        <button class="btn btn-primary" type="submit" th:text="#{addVisit}">Add Visit</button>
+        <button class="btn btn-primary" type="submit" th:text="${visit['new']} ? #{addVisit} : #{updateVisit}">Add Visit</button>
       </div>
     </div>
   </form>
```

</details>

<details>
<summary>Docs diff</summary>

```diff
diff --git a/docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md b/docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md
index 3adf8aa..886c26c 100644
--- a/docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md
+++ b/docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md
@@ -1,6 +1,6 @@
 # Deleting Records and Amending Booked Visits Are Deliberately Out of Scope
 
-**Status:** Accepted
+**Status:** Accepted, amended for NG-5 by [Visit cancellation](2027-01-01-non-goal-visit-cancellation.md)
 
 ## Context
 
diff --git a/docs/adr/2027-01-01-non-goal-visit-cancellation.md b/docs/adr/2027-01-01-non-goal-visit-cancellation.md
new file mode 100644
index 0000000..51911ac
--- /dev/null
+++ b/docs/adr/2027-01-01-non-goal-visit-cancellation.md
@@ -0,0 +1,31 @@
+# Visit cancellation remains out of scope
+
+**Status:** Accepted
+
+## Context
+
+An incorrect date or description leaves staff with an inaccurate visit record. The original NG-5 excludes every change to a booked visit.
+
+## Options Considered
+
+1. Keep visits immutable. Staff cannot correct an error.
+2. Allow corrections to the existing visit. Staff retain one record for each visit.
+3. Include cancellation. This requires deciding how to represent a cancelled visit.
+
+## Decision
+
+The owner narrows NG-5 to cancellation. Correcting a date or description preserves the visit without introducing a cancellation state.
+
+## Consequences
+
+Staff can correct a visit through its edit address. The owner detail page has no edit link. NG-4 still excludes deletion.
+
+## Implementation
+
+**Non-goal:** NG-5
+
+## References
+
+- [Original decision](2026-08-08-non-goal-deletion-and-visit-amendment.md) — amended for NG-5
+- [Non-goals](../prd.md#non-goals) — cancellation and deletion
+- [Visit corrections](../prd.md#req-vis-003) — permitted changes
diff --git a/docs/adr/README.md b/docs/adr/README.md
index d485a86..3370520 100644
--- a/docs/adr/README.md
+++ b/docs/adr/README.md
@@ -69,6 +69,7 @@ A non-goal ADR records a *product* decision not to build something — distinct
 | 2026-07-31 | [Feature-Package Organization Without a Service Layer](2026-07-31-feature-package-organization.md) | Accepted |
 | 2026-07-31 | [Database-Enforced Pet Name Uniqueness Within an Owner](2026-07-31-database-enforced-pet-name-uniqueness.md) | Accepted |
 | 2026-07-31 | [Dual Gradle and Maven Build Definitions](2026-07-31-dual-gradle-and-maven-builds.md) | Accepted |
-| 2026-08-08 | [Deleting Records and Amending Booked Visits Are Deliberately Out of Scope](2026-08-08-non-goal-deletion-and-visit-amendment.md) | Accepted |
+| 2026-08-08 | [Deleting Records and Amending Booked Visits Are Deliberately Out of Scope](2026-08-08-non-goal-deletion-and-visit-amendment.md) | Amended for NG-5 |
 | 2026-11-30 | [Scoped Exception for Framework-Mapped Persistence Entities](2026-11-30-scoped-exception-for-persistence-entities.md) | Accepted |
 | 2026-11-30 | [Demonstration Framing and the Security Baseline](2026-11-30-demonstration-framing-and-security-baseline.md) | Accepted |
+| 2027-01-01 | [Visit cancellation](2027-01-01-non-goal-visit-cancellation.md) | Accepted |
diff --git a/docs/prd.md b/docs/prd.md
index ac8039a..e7317be 100644
--- a/docs/prd.md
+++ b/docs/prd.md
@@ -5,9 +5,9 @@
 <!-- AGENT: Annotate each requirement inline with its [REQ-XX-NNN] tag where the prose expresses it, and give it one "Done when" acceptance bullet carrying the same tag. The prose is the intent; the tagged bullet is the bounded, testable contract. Drop an <a id="req-xx-nnn"></a> anchor at first mention so other docs deep-link to it. -->
 <!-- AGENT: A requirement is active by being in the narrative — there is no per-requirement Status field. Retire one by moving it to the Superseded list; never renumber an ID. -->
 
-> **Provenance: derived from observed behavior, largely unconfirmed.** Every requirement in this document was reconstructed from the running system's boundary surface during a bootstrap survey — not from any statement of intent. **Observed behavior is not an intended requirement.** Each item may be a deliberate requirement, an accident of implementation, or a shipped bug, and the code cannot tell which.
+> **Provenance: derived from observed behavior, largely unconfirmed.** Each original requirement in this document was reconstructed from the running system's boundary surface during a bootstrap survey — not from any statement of intent. **Observed behavior is not an intended requirement.** Each item may be a deliberate requirement, an accident of implementation, or a shipped bug, and the code cannot tell which.
 >
-> One thing has since been confirmed: this is a demonstration rather than a product (2026-07-31), which settles the Context and Non-Goals framing. Every individual requirement remains provisional, and the unanswered questions are listed under [Open Questions](#open-questions).
+> One thing has since been confirmed: this is a demonstration rather than a product (2026-07-31), which settles the Context and Non-Goals framing. Requirements without a confirmation mark remain provisional, and the unanswered questions are listed under [Open Questions](#open-questions).
 
 ## Context
 
@@ -40,7 +40,7 @@ What the framing does not settle is whether each individual behavior was intende
 | NG-2 | Managing veterinarians or their specialties through the application | The veterinarian directory demonstrates reading and presenting a cached collection; adding write flows would repeat what the owner and pet capabilities already teach |
 | NG-3 | Managing the list of pet types through the application | Same reason as NG-2 — pet types demonstrate a constrained reference list, and a maintenance UI adds no new pattern |
 | NG-4 | Deleting an owner, a pet, or a visit | Cascading deletion across an aggregate raises questions a reference sample would have to answer at length without illustrating anything the create and update flows do not. Confirmed deliberate 2026-08-08 — [ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) |
-| NG-5 | Changing or cancelling a visit once booked | Booking already demonstrates validation against a date boundary; amendment would add lifecycle state the sample deliberately has none of. Confirmed deliberate 2026-08-08 — [ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) |
+| NG-5 | Cancelling a booked visit | [ADR on visit cancellation](adr/2027-01-01-non-goal-visit-cancellation.md) (confirmed 2027-01-01) |
 | NG-6 | Assigning a veterinarian to a visit, or any scheduling and availability | Scheduling is a domain of its own. Including it would make the sample about calendars rather than about the stack |
 | NG-7 | Billing, invoicing, and payment | A second bounded context, with money and its own correctness demands, in a sample sized to be read in one sitting |
 | NG-8 | Clinical records beyond a visit's one-line description | The description field demonstrates the association; richer clinical data would add domain depth without adding a pattern |
@@ -104,15 +104,26 @@ Each pet is recorded against exactly one owner, with a name and a birth date. It
 
 A visit is booked against a particular pet and carries the date it is for and a short description of what it is for `[REQ-VIS-001]`. When booking, the pet's earlier visits are shown alongside, so whoever is booking can see what has already been done `[REQ-VIS-002]`.
 
+<a id="req-vis-003"></a>
+Staff can correct a booked visit’s date and description through its edit address alone `[REQ-VIS-003]` (confirmed 2027-01-01).
+
 **Done when:**
 - `[REQ-VIS-001]` given a pet, when a description and a date later than today are supplied, then the visit is recorded and the booking is confirmed.
 - `[REQ-VIS-001]` given a blank description, when the visit is submitted, then the booking is refused and the description is named.
 - `[REQ-VIS-001]` given a date of today or earlier, when the visit is submitted, then the booking is refused and the date is named.
 - `[REQ-VIS-002]` given a pet with earlier visits, when a new visit is being booked, then those earlier visits are shown with their dates and descriptions.
+- `[REQ-VIS-003]` opening the edit address shows the visit form with the selected visit’s current date and description.
+- `[REQ-VIS-003]` the owner detail page offers no visit edit link.
+- `[REQ-VIS-003]` submitting a future date and a description updates only the selected visit in place and returns staff to the owner detail page.
+- `[REQ-VIS-003]` a missing, blank or oversized description redisplays the form with a description error and leaves the visit unchanged.
+- `[REQ-VIS-003]` a missing, invalid or non-future date redisplays the form with a date error and leaves the visit unchanged.
 
 **Edge cases:**
 1. Booking a visit for a pet that does not belong to the named owner is refused.
 2. The date offered by default is the earliest date that would be accepted.
+3. Staff cannot open or submit corrections for a visit outside the specified owner and pet.
+
+**ADR:** [Visit cancellation](adr/2027-01-01-non-goal-visit-cancellation.md)
 
 **Design:** [system-design.md#contracts](system-design.md#contracts)
 
@@ -182,6 +193,7 @@ The system opens on a landing page, and every page carries navigation to the own
 - ~~**Is `REQ-VET-002` a real requirement?**~~ **Answered 2026-07-31: no.** Withdrawn to the Superseded list as an implementation artifact.
 - ~~**Should the error page show technical failure detail to readers?**~~ **Answered 2026-07-31: no.** Stated in `REQ-SYS-002`; the current behavior is recorded as a defect.
 - ~~**Are two message keys dead vocabulary?**~~ **Answered 2026-07-31: yes.** The keys for a duplicate form submission and for a non-numeric value are produced by no code and are translated into all eleven languages. They are dead vocabulary pending removal.
+- Should the edit address exclude visits whose stored date has passed? The future date rule applies to the submitted date.
 - **Is a visit really unrelated to a veterinarian?** Nothing connects the two, which makes the veterinarian directory a standalone page rather than part of the clinical workflow.
 - **Are the seeded pet types and specialties the real lists,** or placeholders?
 - **Does the project hold goals beyond being a reference sample?** G-2 is unfilled.
diff --git a/docs/system-design.md b/docs/system-design.md
index 06598e0..7d027ea 100644
--- a/docs/system-design.md
+++ b/docs/system-design.md
@@ -5,7 +5,7 @@
 <!-- AGENT: Source code is authoritative for types, interfaces, parameters, and constant values. Name each contract once, say what it guarantees and which requirement it implements, and point at the source file. Do not transcribe fields, parameters, or constant literals — in a table OR in prose. They rot when the code changes and add no design information. -->
 <!-- AGENT: Cross-reference prd.md for requirements, adr/ for decisions. -->
 
-> **Provenance: derived from code, partly confirmed.** Every statement in this document was read off the working tree at the bootstrap survey and describes what the code demonstrably does. A human has since confirmed the demonstration framing, the persistence-entity exception, and the [Known Defects](#known-defects) rows not marked unconfirmed. Everything else remains unconfirmed against intent. Where the code shows a decision but not its reason, the reason is absent here by design — it is not inferred. The `Implements` column links each contract to the requirements it serves. Those requirements are themselves derived and provisional. A link therefore records that this code satisfies that statement, not that it was built to it. Open questions from the survey are listed under [Open Questions from the Survey](#open-questions-from-the-survey).
+> **Provenance: derived from code, partly confirmed.** Survey findings describe the working tree at the bootstrap survey. A human has since confirmed the demonstration framing, the persistence-entity exception, and the [Known Defects](#known-defects) rows not marked unconfirmed. Everything else remains unconfirmed against intent. Where the code shows a decision but not its reason, the reason is absent here by design — it is not inferred. The `Implements` column links each contract to the requirements it serves. Requirements without confirmation marks remain provisional. A link therefore records that this code satisfies that statement, not that it was built to it. Open questions from the survey are listed under [Open Questions from the Survey](#open-questions-from-the-survey).
 
 ## Overview
 
@@ -86,15 +86,15 @@ An `Implements` value of `—` marks a contract serving no single requirement. T
 | `BaseEntity` | Mapped superclass giving every persisted type a generated identity and a "not yet persisted" test | `src/main/java/org/springframework/samples/petclinic/model/BaseEntity.java` | — |
 | `NamedEntity` | Mapped superclass adding a validated name to `BaseEntity` | `src/main/java/org/springframework/samples/petclinic/model/NamedEntity.java` | — |
 | `Person` | Mapped superclass adding validated first and last names to `BaseEntity` | `src/main/java/org/springframework/samples/petclinic/model/Person.java` | — |
-| `Owner` | Persisted owner; owns its pets by cascade and is the entry point for adding a visit to one of them | `src/main/java/org/springframework/samples/petclinic/owner/Owner.java` | REQ-OWN-001, REQ-OWN-003, REQ-PET-002, REQ-VIS-001 |
-| `Pet` | Persisted pet; owns its visits by cascade and references its pet type | `src/main/java/org/springframework/samples/petclinic/owner/Pet.java` | REQ-PET-001, REQ-OWN-003, REQ-VIS-002 |
+| `Owner` | Persisted owner; owns its pets by cascade and is the entry point for booking and correcting visits | `src/main/java/org/springframework/samples/petclinic/owner/Owner.java` | REQ-OWN-001, REQ-OWN-003, REQ-PET-002, REQ-VIS-001, REQ-VIS-003 |
+| `Pet` | Persisted pet; owns its visits by cascade and references its pet type | `src/main/java/org/springframework/samples/petclinic/owner/Pet.java` | REQ-PET-001, REQ-OWN-003, REQ-VIS-002, REQ-VIS-003 |
 | `PetType` | Persisted lookup value classifying a pet | `src/main/java/org/springframework/samples/petclinic/owner/PetType.java` | REQ-PET-001 |
-| `Visit` | Persisted dated record of a pet's visit; defaults its date forward on construction | `src/main/java/org/springframework/samples/petclinic/owner/Visit.java` | REQ-VIS-001 |
-| `OwnerRepository` | Spring Data JPA repository for owners; the sole write path for the owner–pet–visit graph. Supports prefix search by last name with paging | `src/main/java/org/springframework/samples/petclinic/owner/OwnerRepository.java` | REQ-OWN-001, REQ-OWN-002, REQ-OWN-003, REQ-OWN-004, REQ-PET-001, REQ-VIS-001 |
+| `Visit` | Persisted dated record of a pet's visit; checks the date against the first permitted day | `src/main/java/org/springframework/samples/petclinic/owner/Visit.java` | REQ-VIS-001, REQ-VIS-003 |
+| `OwnerRepository` | Spring Data JPA repository for owners; the sole write path for the owner–pet–visit graph. Supports prefix search by last name with paging | `src/main/java/org/springframework/samples/petclinic/owner/OwnerRepository.java` | REQ-OWN-001, REQ-OWN-002, REQ-OWN-003, REQ-OWN-004, REQ-PET-001, REQ-VIS-001, REQ-VIS-003 |
 | `PetTypeRepository` | Spring Data JPA repository for pet types, returning them in name order | `src/main/java/org/springframework/samples/petclinic/owner/PetTypeRepository.java` | REQ-PET-001 |
 | `OwnerController` | Server-rendered owner workflows: create, edit, search with paging, and detail | `src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java` | REQ-OWN-001, REQ-OWN-002, REQ-OWN-003, REQ-OWN-004 |
 | `PetController` | Server-rendered pet workflows nested under an owner: create and edit, including duplicate-name and future-birth-date rejection | `src/main/java/org/springframework/samples/petclinic/owner/PetController.java` | REQ-PET-001, REQ-PET-002, REQ-PET-003, REQ-PET-004 |
-| `VisitController` | Server-rendered visit booking for a pet, rejecting non-future dates | `src/main/java/org/springframework/samples/petclinic/owner/VisitController.java` | REQ-VIS-001, REQ-VIS-002 |
+| `VisitController` | Server-rendered visit booking and correction for a pet | `src/main/java/org/springframework/samples/petclinic/owner/VisitController.java` | REQ-VIS-001, REQ-VIS-002, REQ-VIS-003 |
 | `PetTypeFormatter` | Spring MVC formatter translating between a pet type and its display name during form binding | `src/main/java/org/springframework/samples/petclinic/owner/PetTypeFormatter.java` | REQ-PET-001 |
 | `PetValidator` | Spring `Validator` enforcing the required-field and name-length rules for pet forms that bean validation does not cover | `src/main/java/org/springframework/samples/petclinic/owner/PetValidator.java` | REQ-PET-001 |
 | `Vet` | Persisted veterinarian; exposes specialties sorted by name | `src/main/java/org/springframework/samples/petclinic/vet/Vet.java` | REQ-VET-001 |
@@ -107,6 +107,12 @@ An `Implements` value of `—` marks a contract serving no single requirement. T
 | `WelcomeController` | Serves the landing page | `src/main/java/org/springframework/samples/petclinic/system/WelcomeController.java` | REQ-SYS-001 |
 | `CrashController` | Deliberately throws on a fixed route to exercise the error page | `src/main/java/org/springframework/samples/petclinic/system/CrashController.java` | REQ-SYS-002 |
 
+### Visit corrections
+
+Any caller can open or submit the visit form at the edit address defined by `VisitController` ([REQ-VIS-003](prd.md#req-vis-003)). Each request loads the owner and resolves the pet and visit within that graph. A missing match returns a not-found response before binding on edit requests.
+
+The shared form binds only date and description to a separate copy. Identifiers come from the path. Both workflows check the date against the same minimum and use the visit’s description constraint. Edit validation also checks that the description fits the shortest supported database column. A failed correction redisplays the form without changing the graph. A valid correction changes the selected visit and saves its owner by cascade.
+
 ### Persistence
 
 The relational schema is not generated from the JPA mapping. `spring.jpa.hibernate.ddl-auto` is set to `none`, and the schema is created by the per-vendor `schema.sql` scripts under `src/main/resources/db/`, with seed rows from the matching `data.sql`. The domain classes carry the JPA mapping annotations directly — there is no separate persistence model and no mapper between them. Under `architecture-principles.md` this is the sanctioned direct-mapping case: the project owns both the model and the schema, and the stored shape tracks the model closely.
@@ -123,6 +129,7 @@ Open sessions are not held across view rendering (`spring.jpa.open-in-view` is d
 
 | Data set or path | Realistic size | Growth | Access pattern | Form |
 |------------------|----------------|--------|----------------|------|
+| Visit correction | unrecorded, treated as bounded | Pets per owner and visits per pet | Request-local lookup and update | Scan the loaded pet and visit collections by identity |
 <!-- One row per collection or path that scales with use: rows, requests per second, payload size. Access pattern: request-private, shared read-mostly, shared read-write. Form: the structure or algorithm chosen. On a hot path it carries its time and space bound with its kind (worst-case, average, amortized). A hand-written one, or a measured claim, links its ADR. -->
 
 - **Hot paths:** <!-- the request or batch paths where latency or throughput is a requirement, with the figure -->
@@ -172,7 +179,7 @@ Before adding a dependency, verify:
 
 > **Provenance: derived from code, partly confirmed.** This section describes the application's observed security posture. It records what is there. The demonstration framing (confirmed 2026-07-31) makes the posture the review baseline — [ADR: Demonstration Framing and the Security Baseline](adr/2026-11-30-demonstration-framing-and-security-baseline.md). No single observation is confirmed as intended.
 
-- **Inputs it processes:** HTTP form submissions and query parameters for owner, pet, and visit workflows. Path variables carrying owner and pet identifiers. A locale-selection request parameter. Environment variables supplying the datasource credentials under the MySQL and PostgreSQL profiles. SQL schema and seed scripts read from the classpath at startup.
+- **Inputs it processes:** HTTP form submissions and query parameters for owner, pet, and visit workflows. Path variables carrying owner, pet and visit identifiers. A locale-selection request parameter. Environment variables supplying the datasource credentials under the MySQL and PostgreSQL profiles. SQL schema and seed scripts read from the classpath at startup.
 - **Outputs it produces:** server-rendered HTML pages via Thymeleaf; a serialized veterinarian collection on a second veterinarian route; Spring Boot Actuator endpoints.
 - **External services it connects to:** exactly one relational database — embedded H2 by default, or MySQL or PostgreSQL when the matching profile is active. No outbound HTTP calls, no message broker, no third-party API.
 - **Credential handling:** database credentials are read from environment variables in the MySQL and PostgreSQL profile files. Each carries a **committed plaintext fallback default**, used whenever the variable is unset. The same credentials appear in plaintext in `docker-compose.yml`; the Kubernetes database manifest commits its own plaintext pair. The compose file additionally starts MySQL with an empty root password and `MYSQL_ALLOW_EMPTY_PASSWORD` enabled. There is no secret store integration in the application itself; the Kubernetes manifest mounts a binding secret into the container.
@@ -193,7 +200,7 @@ Before adding a dependency, verify:
 | Cross-site scripting through rendered user data | Owner, pet, and visit fields are echoed into HTML pages | Thymeleaf escapes expression output by default; the application does not disable it |
 | Duplicate pet name for one owner under concurrent submission | Two simultaneous create requests for the same owner and pet name | A database uniqueness constraint on owner plus pet name in all three vendor schemas, so exactly one write wins on every vendor. A concurrency test asserts this. The controller's conversion of the violation into a field error is vendor-dependent and does not hold under MySQL — see [Known Defects](#known-defects). Integrity is enforced regardless; only the presentation of the refusal differs |
 | Credential exposure from committed defaults | The profile property files and `docker-compose.yml` carry plaintext database credentials, and the compose file permits an empty MySQL root password | **None observed.** The fallback values are committed and take effect whenever the environment variables are unset |
-| Unvalidated input reaching persistence | Form fields for owner, pet, and visit | Bean-validation constraints on the entities cover required fields, length, and telephone format; `PetValidator` and controller checks cover pet required fields, future birth dates, and non-future visit dates |
+| Unvalidated input reaching persistence | Form fields for owner, pet, and visit | Bean-validation constraints on the entities cover required fields, length, and telephone format; `PetValidator` and controller checks cover pet required fields, future birth dates and the result of the visit date check |
 | Deserialization of untrusted data | Java serialization is enabled by native-image hints for three entity types | **Not assessed.** The hints register Java serialization for those types; no untrusted deserialization entry point was found in the survey, but this was not exhaustively verified |
 
 ## Implementation Order
diff --git a/docs/ubiquitous-language.md b/docs/ubiquitous-language.md
index a4f9771..5b9ae19 100644
--- a/docs/ubiquitous-language.md
+++ b/docs/ubiquitous-language.md
@@ -46,7 +46,7 @@
 
 **PetType**: The species classification of a Pet, chosen from a list the clinic maintains outside the application. Relationships: A PetType classifies zero or more Pets. The seeded list is cat, dog, lizard, snake, bird, and hamster. Avoid: Species, Breed (breed is a finer distinction this system does not make), and bare "Type" — that word is ambiguous in a codebase.
 
-**Visit**: A dated record of one Pet's appointment at the clinic, carrying a short description of what the appointment was for. Relationships: A Visit belongs to exactly one Pet. Seeded descriptions are "rabies shot", "neutered", and "spayed". Avoid: Appointment, Booking, Consultation, Treatment.
+**Visit**: A dated record of one Pet's appointment at the clinic, carrying a short description of what the appointment was for. Relationships: A Visit belongs to exactly one Pet throughout corrections to its date and description. Seeded descriptions are "rabies shot", "neutered", and "spayed". Avoid: Appointment, Booking, Consultation, Treatment.
 
 **Veterinarian**: A clinician the clinic employs, listed publicly with the specialties they hold. Relationships: A Veterinarian holds zero or more Specialties; a Specialty is held by zero or more Veterinarians. A Veterinarian is not linked to a Visit. Avoid: Doctor, Clinician, Surgeon. **"Vet" is the accepted short form in code and page text; "Veterinarian" is the term for prose.**
 
```

</details>

<details>
<summary>Tests added (10)</summary>

- `VisitEditTest.theFormShouldShowTheSelectedVisit`
- `VisitEditTest.theCorrectionShouldUpdateOnlyTheVisitInTheAddress`
- `VisitEditTest.theFormShouldRequireTheDateEvenWhenTheStoredDateIsValid`
- `VisitEditTest.theFormShouldRequireTheDescriptionEvenWhenOneIsStored`
- `VisitEditTest.theEditAddressShouldRefuseAnUnmatchedVisit` (parameterized)
- `VisitEditTest.theFormShouldRejectAnInvalidDescription` (parameterized)
- `VisitEditTest.theFormShouldRejectAnInvalidDate` (parameterized)
- `VisitEditTest.theOwnerPageShouldOmitVisitEditLinks`
- `WhenYouFindAVisitTest.thePetShouldReturnOnlyItsOwnBookedVisit`
- `WhenYouValidateAVisitDateTest.theVisitShouldRequireADateOnOrAfterTheMinimum` (parameterized)

</details>

Full patch: [r1](../runs/v0.8.2/2027-01-01-visit-edit-codex-generalist-r1/README.md), section "Change".

</details>

### Tests against the project's testing principles

The fixture's `testing-principles.md` states how its tests are written. The table holds the tests each side added against the rules a pattern can check.

| Rule | Asks for | Team | Generalist |
|---|---|---|---|
| Tests added per run | no target | 6.3 | 6.9 |
| **Test Naming:** names matching `the{Subject}Should{Outcome}` | higher | 99% | 100% |
| **Data naming:** named constants per test | higher | 0.8 | 0.7 |
| **Data naming:** unnamed string values per test | lower | 3.3 | 3.6 |
| **Data-driven tests:** share of parameterized tests | no target | 46% | 35% |
| **Mocking Policy:** mock set-ups per test | lower | 0.3 | 0.1 |
| **Fluent Assertions:** `assertThat` per test | higher | 1.2 | 1.0 |
| **Four-Phase:** phase comments per run | zero | 0.0 | 0.0 |

- **Runs:** feature and bugfix runs on the 4 tasks every side has run. Each task weighs the same, so a side with more reps or a larger task does not count more.
- **Asks for:** the direction the project's rule points in. `no target` marks a figure the rules do not rank. They call the test count a cost, never a score. A data-driven test fits only where one assertion covers a table of inputs.
- **Rates, not totals:** each figure is per test or per run. A figure describes the tests; it grades none of them.
- **Limits:** a name that matches the school can still name an implementation, and a declared constant can still be meaningless. Request paths and view names are not counted as unnamed values; names of model attributes and form fields are.

<details>
<summary>owners-page-param: the same rules for this task alone (Team, Generalist)</summary>

| Rule | Asks for | Team | Generalist |
|---|---|---|---|
| Tests added per run | no target | 1.0 | 1.7 |
| **Test Naming:** names matching `the{Subject}Should{Outcome}` | higher | 100% | 100% |
| **Data naming:** named constants per test | higher | 0.0 | 0.4 |
| **Data naming:** unnamed string values per test | lower | 3.0 | 2.0 |
| **Data-driven tests:** share of parameterized tests | no target | 100% | 60% |
| **Mocking Policy:** mock set-ups per test | lower | 1.3 | 0.2 |
| **Fluent Assertions:** `assertThat` per test | higher | 1.3 | 0.8 |
| **Four-Phase:** phase comments per run | zero | 0.0 | 0.0 |

</details>

<details>
<summary>specialty-directory: the same rules for this task alone (Team, Generalist)</summary>

| Rule | Asks for | Team | Generalist |
|---|---|---|---|
| Tests added per run | no target | 5.7 | 4.7 |
| **Test Naming:** names matching `the{Subject}Should{Outcome}` | higher | 100% | 100% |
| **Data naming:** named constants per test | higher | 1.5 | 0.7 |
| **Data naming:** unnamed string values per test | lower | 2.5 | 3.9 |
| **Data-driven tests:** share of parameterized tests | no target | 0% | 0% |
| **Mocking Policy:** mock set-ups per test | lower | 0.0 | 0.0 |
| **Fluent Assertions:** `assertThat` per test | higher | 1.4 | 1.4 |
| **Four-Phase:** phase comments per run | zero | 0.0 | 0.0 |

</details>

<details>
<summary>vets-specialty-filter: the same rules for this task alone (Team, Generalist)</summary>

| Rule | Asks for | Team | Generalist |
|---|---|---|---|
| Tests added per run | no target | 9.0 | 8.3 |
| **Test Naming:** names matching `the{Subject}Should{Outcome}` | higher | 100% | 100% |
| **Data naming:** named constants per test | higher | 0.3 | 0.3 |
| **Data naming:** unnamed string values per test | lower | 4.6 | 6.2 |
| **Data-driven tests:** share of parameterized tests | no target | 48% | 48% |
| **Mocking Policy:** mock set-ups per test | lower | 0.0 | 0.0 |
| **Fluent Assertions:** `assertThat` per test | higher | 1.4 | 0.8 |
| **Four-Phase:** phase comments per run | zero | 0.0 | 0.0 |

</details>

<details>
<summary>visit-edit: the same rules for this task alone (Team, Generalist)</summary>

| Rule | Asks for | Team | Generalist |
|---|---|---|---|
| Tests added per run | no target | 9.7 | 13.0 |
| **Test Naming:** names matching `the{Subject}Should{Outcome}` | higher | 97% | 100% |
| **Data naming:** named constants per test | higher | 1.3 | 1.3 |
| **Data naming:** unnamed string values per test | lower | 3.0 | 2.5 |
| **Data-driven tests:** share of parameterized tests | no target | 34% | 33% |
| **Mocking Policy:** mock set-ups per test | lower | 0.0 | 0.0 |
| **Fluent Assertions:** `assertThat` per test | higher | 0.7 | 0.8 |
| **Four-Phase:** phase comments per run | zero | 0.0 | 0.0 |

</details>

<details>
<summary>Team: 1 test name outside the naming school</summary>

- `VisitControllerTests.bookingShouldStillRejectAnUnknownOwnerOrUnrelatedPet (r2, visit-edit)`

</details>
