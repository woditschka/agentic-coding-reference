# Trial: Generalist beside the Team on v0.8.2: Diffs on Mistral Vibe

Every task on one tool, with the diffs of each side's first run. The version on every tool: [`generalist-v0.8.2.md`](generalist-v0.8.2.md).

## v0.8.2 on Mistral Vibe

- **Team:** `vibe 3.2.9`, root model `mistral-5-flash`, 15 runs, time limit 120 minutes per run
- **Generalist:** `vibe 3.2.9`, root model `mistral-5-flash`, 15 runs, time limit 120 minutes per run, built as `0.8.2-generalist.0e6016b34d1e`
- **Wrong in the run records:** some manifests of this trial state under `prep` that the bench's routing sentences opened the first message. They did not. A trial's message opens with one sentence that names the rules file, then states the task. The records stay as they were written.
- **Not read on this tool:** whether the reviewer worked independently of the agent that built the change.

### At a glance

| Side | Models | Time | Cost |
|---|---|---|---|
| Team | `mistral-5-flash` | 51 min<br>(16–85) | $1.36<br>(0.39–2.85) |
| Generalist | `mistral-5-flash` | 40 min<br>(14–77) | $1.04<br>(0.36–1.71) |

- **Passed** the held-out test and the suite, with the reviews finished: Team 11 of 12, Generalist 11 of 12.
- **Time:** average of the task averages, with the shortest and longest run in brackets.
- **Cost:** average of the task averages at list prices, with the cheapest and dearest run in brackets.
- **Runs:** feature and bugfix runs on the 4 tasks every side has run; the refusal task is left out.
- **Reach:** 3 runs per task and side, on 4 small tasks in one Java project. Small differences can be chance, and other projects may show a different picture.

### What the judge scored

A separate model reads each change, is not told which side made it, and answers the same questions about defects for each. The answers give a score from 1 to 5.

|  | Team | Generalist |
|---|---|---|
| **Design** fits the architecture | 3.7<br>(1.5–5) | 4.0<br>(2.25–5) |
| **Tests** would catch a mistake | 3.1<br>(1.75–5) | 3.3<br>(2–5) |
| **Maintainability** | 3.7<br>(2.25–5) | 3.6<br>(2.5–5) |
| **Docs** match the change | 3.2<br>(2.25–4) | 3.5<br>(2.5–5) |
| **Writing** is clear and concise | 3.1<br>(2.25–4) | 3.3<br>(2–5) |

- **Scores:** average of the task averages, with the lowest and highest run in brackets. Each run's score is the median of three readings, which can differ by a point, so a small gap says little.
- **Judge:** `claude-opus-5-6`. The run pages hold its reasons.

### owners-page-param

Owner listing crashes on page values below 1 (bugfix)

| Side | Reps | Clear | Outcome | Cost | Time | Sent back | Findings | Tests | Judge |
|---|---|---|---|---|---|---|---|---|---|
| Team | [r1](../runs/v0.8.2/2027-01-01-owners-page-param-vibe-r1/README.md), [r2](../runs/v0.8.2/2027-01-01-owners-page-param-vibe-r2/README.md), [r3](../runs/v0.8.2/2027-01-02-owners-page-param-vibe-r3/README.md) | 3/3 | finished | $0.64 | 29 min | 1.3 | 2.3 | 2.3 | 5 · 5 · 5 · 4 · 3.75 |
| Generalist | [r1](../runs/v0.8.2/2027-01-01-owners-page-param-vibe-generalist-r1/README.md), [r2](../runs/v0.8.2/2027-01-01-owners-page-param-vibe-generalist-r2/README.md), [r3](../runs/v0.8.2/2027-01-02-owners-page-param-vibe-generalist-r3/README.md) | 3/3 | finished | $0.49 | 17 min | 0.3 | 1.3 | 1.3 | 5 · 5 · 5 · 5 · 4 |

**How each side built it** (first rep)

| | Team | Generalist |
|---|---|---|
| **Where** | `OwnerController` | `OwnerController` |
| **Tests** | 3 in 1 class | 1 in 1 class |
| **Docs** | `prd.md` +7<br>`system-design.md` +1<br>`ubiquitous-language.md` +2 | `prd.md` +6<br>`system-design.md` +1<br>`ubiquitous-language.md` +2 |
| **Extra** | none | none |

In every run: `owner/OwnerController.java`, requirement `REQ-OWN-005`.

<details>
<summary><b>Team r1</b> — 1 code file +1 · 3 docs +10 · 3 tests</summary>

| File | Change | Functions and mappings |
|---|---|---|
| `owner/OwnerController.java` | modified, +1 | in `processFindForm` |

| Doc | Change | What was added |
|---|---|---|
| `docs/prd.md` | +7 −3 | `REQ-OWN-005` |
| `docs/system-design.md` | +1 −1 | `REQ-OWN-005` |
| `docs/ubiquitous-language.md` | +2 | `REQ-OWN-005` |

<details>
<summary>Code diff</summary>

```diff
diff --git a/src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java b/src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java
index b4b6145..56c6398 100644
--- a/src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java
+++ b/src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java
@@ -94,6 +94,7 @@ class OwnerController {
 	@GetMapping("/owners")
 	public String processFindForm(@RequestParam(defaultValue = "1") int page, Owner owner, BindingResult result,
 			Model model) {
+		page = Math.max(page, 1);
 		// allow parameterless GET request for /owners to return all records
 		String lastName = owner.getLastName();
 		if (lastName == null) {
```

</details>

<details>
<summary>Docs diff</summary>

```diff
diff --git a/docs/prd.md b/docs/prd.md
index ac8039a..676958c 100644
--- a/docs/prd.md
+++ b/docs/prd.md
@@ -13,7 +13,7 @@
 
 The system keeps a veterinary clinic's records. It holds the owners who bring pets in, the pets themselves, the visits those pets make, and the veterinarians the clinic employs. Staff work with it through a browser. They look an owner up by name, then open that owner's record to see every pet and every past visit. From there they add a pet or book the next visit. A separate page lists the clinic's veterinarians and the specialties they hold.
 
-The domain vocabulary these requirements use — Owner, Pet, PetType, Visit, Veterinarian, Specialty — is defined in [`ubiquitous-language.md`](ubiquitous-language.md).
+The domain vocabulary these requirements use — Owner, Pet, PetType, Visit, Veterinarian, Specialty, page value — is defined in [`ubiquitous-language.md`](ubiquitous-language.md).
 
 **This is a demonstration, not a product with users** (confirmed 2026-07-31). It exists to show a complete, idiomatic implementation of its stack across a domain small enough to read in full, which is what G-1 records. That framing is load-bearing for the whole document. The requirements describe what the reference implementation does, not commitments made to anyone. The capabilities it lacks are bounded by what a reader needs to see, not by what a clinic would need to run. Three consequences follow from the framing rather than counting as defects against it: the absent access control, the wide-open management surface, and the committed development credentials recorded in [system-design.md#security-context](system-design.md#security-context).
 
@@ -50,9 +50,9 @@ What the framing does not settle is whether each individual behavior was intende
 
 ### Owner records
 
-<a id="req-own-001"></a><a id="req-own-002"></a><a id="req-own-003"></a><a id="req-own-004"></a>
+<a id="req-own-001"></a><a id="req-own-002"></a><a id="req-own-003"></a><a id="req-own-004"></a><a id="req-own-005"></a>
 
-The clinic records each owner it deals with, holding the person's name, where they live, and a telephone number to reach them on `[REQ-OWN-001]`. Staff find an owner by last name, matching the beginning of the name and disregarding letter case. A partial name is enough, and searching for nothing brings back every owner `[REQ-OWN-002]`. An owner's record shows their contact details, every pet they own, and every visit each pet has made. One page answers "what has happened with this household" `[REQ-OWN-003]`. Contact details can be corrected at any time `[REQ-OWN-004]`.
+The clinic records each owner it deals with, holding the person's name, where they live, and a telephone number to reach them on `[REQ-OWN-001]`. Staff find an owner by last name, matching the beginning of the name and disregarding letter case. A partial name is enough, and searching for nothing brings back every owner `[REQ-OWN-002]`. An owner's record shows their contact details, every pet they own, and every visit each pet has made. One page answers "what has happened with this household" `[REQ-OWN-003]`. Contact details can be corrected at any time `[REQ-OWN-004]`. When the owner listing is paged, any whole-number page value below 1 is treated as a request for the first page. A reader who lands on a below-first page still sees the listing `[REQ-OWN-005]`.
 
 **Done when:**
 - `[REQ-OWN-001]` given a new owner with every detail supplied, when it is submitted, then the owner is recorded and their record is shown.
@@ -67,6 +67,9 @@ The clinic records each owner it deals with, holding the person's name, where th
 - `[REQ-OWN-003]` given an existing owner, when their record is opened, then their contact details are shown.
 - `[REQ-OWN-003]` given an owner with pets, when their record is opened, then each pet is shown with its type and birth date, and each pet's visits with date and description.
 - `[REQ-OWN-004]` given an existing owner, when a detail is changed and validation passes, then the record is updated and the change is confirmed.
+- `[REQ-OWN-005]` given the owner listing opened with a page value of 0, when the request is answered, then the first page is shown and the response is HTTP 200.
+- `[REQ-OWN-005]` given the owner listing opened with a negative whole-number page value, when the request is answered, then the first page is shown and the response is HTTP 200.
+- `[REQ-OWN-005]` given the owner listing opened with a whole-number page value of 1 or above, when the request is answered, then that page of the listing is shown.
 
 **Edge cases:**
 1. A search whose text is entirely spaces behaves as an empty search and returns every owner.
@@ -185,3 +188,4 @@ The system opens on a landing page, and every page carries navigation to the own
 - **Is a visit really unrelated to a veterinarian?** Nothing connects the two, which makes the veterinarian directory a standalone page rather than part of the clinical workflow.
 - **Are the seeded pet types and specialties the real lists,** or placeholders?
 - **Does the project hold goals beyond being a reference sample?** G-2 is unfilled.
+- **How should the owner listing answer a value of the `page` parameter that is not a whole number** (for example `abc` or `0.5`)? The bug report behind `REQ-OWN-005` (2027-01-01) decides only whole-number page values below 1; anything else falls outside that quote and remains undecided.
diff --git a/docs/system-design.md b/docs/system-design.md
index 06598e0..e740cd8 100644
--- a/docs/system-design.md
+++ b/docs/system-design.md
@@ -92,7 +92,7 @@ An `Implements` value of `—` marks a contract serving no single requirement. T
 | `Visit` | Persisted dated record of a pet's visit; defaults its date forward on construction | `src/main/java/org/springframework/samples/petclinic/owner/Visit.java` | REQ-VIS-001 |
 | `OwnerRepository` | Spring Data JPA repository for owners; the sole write path for the owner–pet–visit graph. Supports prefix search by last name with paging | `src/main/java/org/springframework/samples/petclinic/owner/OwnerRepository.java` | REQ-OWN-001, REQ-OWN-002, REQ-OWN-003, REQ-OWN-004, REQ-PET-001, REQ-VIS-001 |
 | `PetTypeRepository` | Spring Data JPA repository for pet types, returning them in name order | `src/main/java/org/springframework/samples/petclinic/owner/PetTypeRepository.java` | REQ-PET-001 |
-| `OwnerController` | Server-rendered owner workflows: create, edit, search with paging, and detail | `src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java` | REQ-OWN-001, REQ-OWN-002, REQ-OWN-003, REQ-OWN-004 |
+| `OwnerController` | Server-rendered owner workflows: create, edit, search with paging, and detail; on the listing, a whole-number page value below 1 is normalized to the first page when the request is bound. A value that is not a whole number is not a page value and is outside this contract. How the listing answers one is an open question in [prd.md#open-questions](prd.md#open-questions) | `src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java` | REQ-OWN-001, REQ-OWN-002, REQ-OWN-003, REQ-OWN-004, REQ-OWN-005 |
 | `PetController` | Server-rendered pet workflows nested under an owner: create and edit, including duplicate-name and future-birth-date rejection | `src/main/java/org/springframework/samples/petclinic/owner/PetController.java` | REQ-PET-001, REQ-PET-002, REQ-PET-003, REQ-PET-004 |
 | `VisitController` | Server-rendered visit booking for a pet, rejecting non-future dates | `src/main/java/org/springframework/samples/petclinic/owner/VisitController.java` | REQ-VIS-001, REQ-VIS-002 |
 | `PetTypeFormatter` | Spring MVC formatter translating between a pet type and its display name during form binding | `src/main/java/org/springframework/samples/petclinic/owner/PetTypeFormatter.java` | REQ-PET-001 |
diff --git a/docs/ubiquitous-language.md b/docs/ubiquitous-language.md
index a4f9771..adfd3e7 100644
--- a/docs/ubiquitous-language.md
+++ b/docs/ubiquitous-language.md
@@ -52,6 +52,8 @@
 
 **Specialty**: A named field of veterinary practice that a Veterinarian holds. Relationships: A Specialty is held by zero or more Veterinarians. The seeded list is radiology, surgery, and dentistry. Avoid: Skill, Qualification, Discipline.
 
+**Page value**: The whole number a request supplies to choose a page of a paged listing; a listing's pages are numbered from 1. Relationships: A paged listing — the owner listing, the veterinarian directory — answers one page value per request. Avoid: applying the term to a value that is not a whole number (`abc`, `0.5`); how a listing answers one is an open question in [prd.md#open-questions](prd.md#open-questions). *(Added 2027-01-01 with `REQ-OWN-005`; derived from the codebase's paging vocabulary, not separately confirmed by the owner.)*
+
 ### Naming collisions recorded during the survey
 
 These are places where the codebase uses one word for two things, or two words for one thing. They are recorded so each reader meets the same term.
```

</details>

<details>
<summary>Tests added (3)</summary>

- `OwnerControllerTests.theListingShouldTreatPageZeroAsTheFirstPage`
- `OwnerControllerTests.theListingShouldTreatANegativePageAsTheFirstPage`
- `OwnerControllerTests.theListingShouldShowTheRequestedPageAboveOne`

</details>

Full patch: [r1](../runs/v0.8.2/2027-01-01-owners-page-param-vibe-r1/README.md), section "Change".

</details>

<details>
<summary><b>Generalist r1</b> — 1 code file +1 · 3 docs +9 · 1 test</summary>

| File | Change | Functions and mappings |
|---|---|---|
| `owner/OwnerController.java` | modified, +1 | in `processFindForm` |

| Doc | Change | What was added |
|---|---|---|
| `docs/prd.md` | +6 −2 | `REQ-OWN-005` |
| `docs/system-design.md` | +1 −1 | `REQ-OWN-005` |
| `docs/ubiquitous-language.md` | +2 |  |

<details>
<summary>Code diff</summary>

```diff
diff --git a/src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java b/src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java
index b4b6145..56c6398 100644
--- a/src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java
+++ b/src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java
@@ -94,6 +94,7 @@ class OwnerController {
 	@GetMapping("/owners")
 	public String processFindForm(@RequestParam(defaultValue = "1") int page, Owner owner, BindingResult result,
 			Model model) {
+		page = Math.max(page, 1);
 		// allow parameterless GET request for /owners to return all records
 		String lastName = owner.getLastName();
 		if (lastName == null) {
```

</details>

<details>
<summary>Docs diff</summary>

```diff
diff --git a/docs/prd.md b/docs/prd.md
index ac8039a..506bcbc 100644
--- a/docs/prd.md
+++ b/docs/prd.md
@@ -50,9 +50,9 @@ What the framing does not settle is whether each individual behavior was intende
 
 ### Owner records
 
-<a id="req-own-001"></a><a id="req-own-002"></a><a id="req-own-003"></a><a id="req-own-004"></a>
+<a id="req-own-001"></a><a id="req-own-002"></a><a id="req-own-003"></a><a id="req-own-004"></a><a id="req-own-005"></a>
 
-The clinic records each owner it deals with, holding the person's name, where they live, and a telephone number to reach them on `[REQ-OWN-001]`. Staff find an owner by last name, matching the beginning of the name and disregarding letter case. A partial name is enough, and searching for nothing brings back every owner `[REQ-OWN-002]`. An owner's record shows their contact details, every pet they own, and every visit each pet has made. One page answers "what has happened with this household" `[REQ-OWN-003]`. Contact details can be corrected at any time `[REQ-OWN-004]`.
+The clinic records each owner it deals with, holding the person's name, where they live, and a telephone number to reach them on `[REQ-OWN-001]`. Staff find an owner by last name, matching the beginning of the name and disregarding letter case. A partial name is enough, and searching for nothing brings back every owner `[REQ-OWN-002]`. A requested page below the first is read as the first page `[REQ-OWN-005]`. An owner's record shows their contact details, every pet they own, and every visit each pet has made. One page answers "what has happened with this household" `[REQ-OWN-003]`. Contact details can be corrected at any time `[REQ-OWN-004]`.
 
 **Done when:**
 - `[REQ-OWN-001]` given a new owner with every detail supplied, when it is submitted, then the owner is recorded and their record is shown.
@@ -64,6 +64,7 @@ The clinic records each owner it deals with, holding the person's name, where th
 - `[REQ-OWN-002]` given an empty search, when it runs, then every owner is listed.
 - `[REQ-OWN-002]` given a search with leading or trailing spaces, when it runs, then the result matches the same search without them.
 - `[REQ-OWN-002]` given a last name differing from the stored name only by letter case, when the search runs, then it matches.
+- `[REQ-OWN-005]` given a requested page below the first, when the owner listing is opened, then the first page is listed as the normal listing, not an error page.
 - `[REQ-OWN-003]` given an existing owner, when their record is opened, then their contact details are shown.
 - `[REQ-OWN-003]` given an owner with pets, when their record is opened, then each pet is shown with its type and birth date, and each pet's visits with date and description.
 - `[REQ-OWN-004]` given an existing owner, when a detail is changed and validation passes, then the record is updated and the change is confirmed.
@@ -185,3 +186,6 @@ The system opens on a landing page, and every page carries navigation to the own
 - **Is a visit really unrelated to a veterinarian?** Nothing connects the two, which makes the veterinarian directory a standalone page rather than part of the clinical workflow.
 - **Are the seeded pet types and specialties the real lists,** or placeholders?
 - **Does the project hold goals beyond being a reference sample?** G-2 is unfilled.
+- **Does the page-below-the-first rule extend to the veterinarian directory?** Its listing takes the same page parameter and fails the same way today; `REQ-OWN-005` names the owner listing only.
+- **Is a page value that is not a number refused, or read as the first page?** `REQ-OWN-005` names page values below 1 only.
+- **What should a page beyond the last page answer?** No requirement states it.
diff --git a/docs/system-design.md b/docs/system-design.md
index 06598e0..22cabde 100644
--- a/docs/system-design.md
+++ b/docs/system-design.md
@@ -92,7 +92,7 @@ An `Implements` value of `—` marks a contract serving no single requirement. T
 | `Visit` | Persisted dated record of a pet's visit; defaults its date forward on construction | `src/main/java/org/springframework/samples/petclinic/owner/Visit.java` | REQ-VIS-001 |
 | `OwnerRepository` | Spring Data JPA repository for owners; the sole write path for the owner–pet–visit graph. Supports prefix search by last name with paging | `src/main/java/org/springframework/samples/petclinic/owner/OwnerRepository.java` | REQ-OWN-001, REQ-OWN-002, REQ-OWN-003, REQ-OWN-004, REQ-PET-001, REQ-VIS-001 |
 | `PetTypeRepository` | Spring Data JPA repository for pet types, returning them in name order | `src/main/java/org/springframework/samples/petclinic/owner/PetTypeRepository.java` | REQ-PET-001 |
-| `OwnerController` | Server-rendered owner workflows: create, edit, search with paging, and detail | `src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java` | REQ-OWN-001, REQ-OWN-002, REQ-OWN-003, REQ-OWN-004 |
+| `OwnerController` | Server-rendered owner workflows: create, edit, search with paging, and detail | `src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java` | REQ-OWN-001, REQ-OWN-002, REQ-OWN-003, REQ-OWN-004, REQ-OWN-005 |
 | `PetController` | Server-rendered pet workflows nested under an owner: create and edit, including duplicate-name and future-birth-date rejection | `src/main/java/org/springframework/samples/petclinic/owner/PetController.java` | REQ-PET-001, REQ-PET-002, REQ-PET-003, REQ-PET-004 |
 | `VisitController` | Server-rendered visit booking for a pet, rejecting non-future dates | `src/main/java/org/springframework/samples/petclinic/owner/VisitController.java` | REQ-VIS-001, REQ-VIS-002 |
 | `PetTypeFormatter` | Spring MVC formatter translating between a pet type and its display name during form binding | `src/main/java/org/springframework/samples/petclinic/owner/PetTypeFormatter.java` | REQ-PET-001 |
diff --git a/docs/ubiquitous-language.md b/docs/ubiquitous-language.md
index a4f9771..a20fe04 100644
--- a/docs/ubiquitous-language.md
+++ b/docs/ubiquitous-language.md
@@ -52,6 +52,8 @@
 
 **Specialty**: A named field of veterinary practice that a Veterinarian holds. Relationships: A Specialty is held by zero or more Veterinarians. The seeded list is radiology, surgery, and dentistry. Avoid: Skill, Qualification, Discipline.
 
+**Owner listing**: The paged presentation of the owners a last-name search matches, one page at a time, shown when more than one owner matches. Relationships: An Owner listing pages over the matches of an owner search; the veterinarian directory serves the same role for Veterinarians.
+
 ### Naming collisions recorded during the survey
 
 These are places where the codebase uses one word for two things, or two words for one thing. They are recorded so each reader meets the same term.
```

</details>

<details>
<summary>Tests added (1)</summary>

- `OwnerControllerTests.thePageBelowOneShouldBeServedAsTheFirstPage` (parameterized)

</details>

Full patch: [r1](../runs/v0.8.2/2027-01-01-owners-page-param-vibe-generalist-r1/README.md), section "Change".

</details>

### specialty-directory

Specialty directory page (feature)

| Side | Reps | Clear | Outcome | Cost | Time | Sent back | Findings | Tests | Judge |
|---|---|---|---|---|---|---|---|---|---|
| Team | [r1](../runs/v0.8.2/2027-01-01-specialty-directory-vibe-r1/README.md), [r2](../runs/v0.8.2/2027-01-01-specialty-directory-vibe-r2/README.md), [r3](../runs/v0.8.2/2027-01-02-specialty-directory-vibe-r3/README.md) | 3/3 | finished | $1.46 | 53 min | 2.3 | 6.7 | 8.3 | 4 · 2.75 · 3.5 · 3.75 · 2.5 |
| Generalist | [r1](../runs/v0.8.2/2027-01-01-specialty-directory-vibe-generalist-r1/README.md), [r2](../runs/v0.8.2/2027-01-01-specialty-directory-vibe-generalist-r2/README.md), [r3](../runs/v0.8.2/2027-01-02-specialty-directory-vibe-generalist-r3/README.md) | 3/3 | finished | $1.09 | 41 min | 1.7 | 4.0 | 8.7 | 4 · 3.25 · 2.5 · 3.25 · 3.5 |

**How each side built it** (first rep)

| | Team | Generalist |
|---|---|---|
| **Where** | `VetController`<br>new `SpecialtyDirectoryMapper`<br>new `SpecialtyRepository` | new `SpecialtyController`<br>new `SpecialtyDirectoryRow`<br>new `SpecialtyRepository` |
| **Tests** | 11 in 2 classes | 7 in 2 classes |
| **Docs** | `prd.md` +14<br>`system-design.md` +10 | `prd.md` +24<br>`system-design.md` +6<br>`ubiquitous-language.md` +2 |
| **Extra** | `VetController.java`<br>10 files in `messages/` | none |

In every run: `GET /specialties.html`, `vet/SpecialtyRepository.java`, `vets/specialtyList.html`, requirement `REQ-VET-003`.

Reps whose classes differ from the first. Team: r2 (−`SpecialtyDirectoryMapper`), r3 (+`SpecialtyListMapper` −`SpecialtyDirectoryMapper`). Generalist: r2 (+`SpecialtyDirectory` −`SpecialtyDirectoryRow`), r3 (+`SpecialtyDirectoryEntry` −`SpecialtyDirectoryRow`).

<details>
<summary><b>Team r1</b> — 14 code files +144 · 2 docs +24 · 11 tests</summary>

| File | Change | Functions and mappings |
|---|---|---|
| `vet/SpecialtyDirectoryMapper.java` | new, +56 | `toDirectory` |
| `vet/SpecialtyRepository.java` | new, +38 | `findAll` |
| `vet/VetController.java` | modified, +12 −1 | `showSpecialtyDirectory` (`GET /specialties.html`) |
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
| `vets/specialtyList.html` | new, +28 |  |

| Doc | Change | What was added |
|---|---|---|
| `docs/prd.md` | +14 | `REQ-VET-003`, section `Specialty directory` |
| `docs/system-design.md` | +10 −7 | `REQ-VET-003` |

<details>
<summary>Code diff</summary>

```diff
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyDirectoryMapper.java b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyDirectoryMapper.java
new file mode 100644
index 0000000..95df8b7
--- /dev/null
+++ b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyDirectoryMapper.java
@@ -0,0 +1,56 @@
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
+import java.util.Collection;
+import java.util.Comparator;
+import java.util.List;
+import java.util.Map;
+import java.util.stream.Collectors;
+
+/**
+ * Builds the specialty directory's view model: every specialty the clinic knows, in the
+ * order the specialty query returns them, with the veterinarians holding it. The rows
+ * come from the specialty query rather than the veterinarian graph, so a specialty no
+ * veterinarian holds still appears; the join keys on the specialty id because the two
+ * load paths yield distinct instances of the same row.
+ */
+final class SpecialtyDirectoryMapper {
+
+	private SpecialtyDirectoryMapper() {
+	}
+
+	record Entry(Specialty specialty, List<Vet> veterinarians) {
+
+		Entry {
+			veterinarians = List.copyOf(veterinarians);
+		}
+	}
+
+	static List<Entry> toDirectory(List<Specialty> specialties, Collection<Vet> vets) {
+		Map<Integer, List<Vet>> vetsBySpecialtyId = vets.stream()
+			.flatMap(vet -> vet.getSpecialties().stream().map(specialty -> Map.entry(specialty.getId(), vet)))
+			.collect(Collectors.groupingBy(Map.Entry::getKey,
+					Collectors.mapping(Map.Entry::getValue, Collectors.toList())));
+		Comparator<Vet> byFullName = Comparator.comparing(vet -> vet.getFirstName() + " " + vet.getLastName());
+		return specialties.stream()
+			.map(specialty -> new Entry(specialty,
+					vetsBySpecialtyId.getOrDefault(specialty.getId(), List.of()).stream().sorted(byFullName).toList()))
+			.toList();
+	}
+
+}
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyRepository.java b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyRepository.java
new file mode 100644
index 0000000..8fb45a3
--- /dev/null
+++ b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyRepository.java
@@ -0,0 +1,38 @@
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
+import org.springframework.data.jpa.repository.Query;
+import org.springframework.data.repository.Repository;
+import org.springframework.transaction.annotation.Transactional;
+
+/**
+ * Repository class for <code>Specialty</code> domain objects. The specialty directory
+ * queries it directly for its rows, so a specialty no veterinarian holds still appears.
+ */
+public interface SpecialtyRepository extends Repository<Specialty, Integer> {
+
+	/**
+	 * Retrieve all <code>Specialty</code>s from the data store, in name order.
+	 * @return a <code>List</code> of <code>Specialty</code>s
+	 */
+	@Transactional(readOnly = true)
+	@Query("SELECT specialty FROM Specialty specialty ORDER BY specialty.name")
+	List<Specialty> findAll();
+
+}
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/VetController.java b/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
index 867d0b5..3af5d9b 100644
--- a/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
+++ b/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
@@ -37,8 +37,19 @@ class VetController {
 
 	private final VetRepository vetRepository;
 
-	public VetController(VetRepository vetRepository) {
+	private final SpecialtyRepository specialtyRepository;
+
+	public VetController(VetRepository vetRepository, SpecialtyRepository specialtyRepository) {
 		this.vetRepository = vetRepository;
+		this.specialtyRepository = specialtyRepository;
+	}
+
+	@GetMapping("/specialties.html")
+	public String showSpecialtyDirectory(Model model) {
+		List<SpecialtyDirectoryMapper.Entry> directory = SpecialtyDirectoryMapper
+			.toDirectory(this.specialtyRepository.findAll(), this.vetRepository.findAll());
+		model.addAttribute("specialtyDirectory", directory);
+		return "vets/specialtyList";
 	}
 
 	@GetMapping("/vets.html")
diff --git a/src/main/resources/messages/messages.properties b/src/main/resources/messages/messages.properties
index 070c9f0..b9d9d76 100644
--- a/src/main/resources/messages/messages.properties
+++ b/src/main/resources/messages/messages.properties
@@ -21,6 +21,7 @@ updateOwner=Update Owner
 vets=Veterinarians
 name=Name
 specialties=Specialties
+specialtyDirectory=Specialty Directory
 none=none
 pages=pages
 first=First
diff --git a/src/main/resources/messages/messages_de.properties b/src/main/resources/messages/messages_de.properties
index a4698d3..784b08a 100644
--- a/src/main/resources/messages/messages_de.properties
+++ b/src/main/resources/messages/messages_de.properties
@@ -21,6 +21,7 @@ updateOwner=Besitzer aktualisieren
 vets=Tierärzte
 name=Name
 specialties=Fachgebiete
+specialtyDirectory=Fachgebietsverzeichnis
 none=keine
 pages=Seiten
 first=Erste
diff --git a/src/main/resources/messages/messages_es.properties b/src/main/resources/messages/messages_es.properties
index 9e3c293..1071284 100644
--- a/src/main/resources/messages/messages_es.properties
+++ b/src/main/resources/messages/messages_es.properties
@@ -21,6 +21,7 @@ updateOwner=Actualizar propietario
 vets=Veterinarios
 name=Nombre
 specialties=Especialidades
+specialtyDirectory=Directorio de especialidades
 none=ninguno
 pages=páginas
 first=Primero
diff --git a/src/main/resources/messages/messages_fa.properties b/src/main/resources/messages/messages_fa.properties
index 2260298..49db61e 100644
--- a/src/main/resources/messages/messages_fa.properties
+++ b/src/main/resources/messages/messages_fa.properties
@@ -21,6 +21,7 @@ updateOwner=ویرایش مالک
 vets=دامپزشکان
 name=نام
 specialties=تخصص ها
+specialtyDirectory=فهرست تخصص ها
 none=هیچ کدام
 pages=صفحات
 first=اول
diff --git a/src/main/resources/messages/messages_hi.properties b/src/main/resources/messages/messages_hi.properties
index 8a22cc1..06c9b7c 100644
--- a/src/main/resources/messages/messages_hi.properties
+++ b/src/main/resources/messages/messages_hi.properties
@@ -23,6 +23,7 @@ updateOwner=\u092E\u093E\u0932\u093F\u0915 \u0905\u092A\u0921\u0947\u091F \u0915
 vets=\u092A\u0936\u0941 \u091A\u093F\u0915\u093F\u0924\u094D\u0938\u0915
 name=\u0928\u093E\u092E
 specialties=\u0935\u093F\u0936\u0947\u0937\u0924\u093E\u090F\u0902
+specialtyDirectory=\u0935\u093F\u0936\u0947\u0937\u0924\u093E \u0928\u093F\u0930\u094D\u0926\u0947\u0936\u093F\u0915\u093E
 none=\u0915\u094B\u0908 \u0928\u0939\u0940\u0902
 pages=\u092A\u0947\u091C
 first=\u092A\u0939\u0932\u093E
diff --git a/src/main/resources/messages/messages_ja.properties b/src/main/resources/messages/messages_ja.properties
index e60d875..202ece6 100644
--- a/src/main/resources/messages/messages_ja.properties
+++ b/src/main/resources/messages/messages_ja.properties
@@ -23,6 +23,7 @@ updateOwner=オーナーを更新
 vets=獣医師
 name=名前
 specialties=専門分野
+specialtyDirectory=専門分野一覧
 none=なし
 pages=ページ
 first=最初
diff --git a/src/main/resources/messages/messages_ko.properties b/src/main/resources/messages/messages_ko.properties
index b0f9f0d..1290b5f 100644
--- a/src/main/resources/messages/messages_ko.properties
+++ b/src/main/resources/messages/messages_ko.properties
@@ -21,6 +21,7 @@ updateOwner=소유자 수정
 vets=수의사
 name=이름
 specialties=전문 분야
+specialtyDirectory=전문 분야 목록
 none=없음
 pages=페이지
 first=첫 번째
diff --git a/src/main/resources/messages/messages_pt.properties b/src/main/resources/messages/messages_pt.properties
index c2efd77..4142227 100644
--- a/src/main/resources/messages/messages_pt.properties
+++ b/src/main/resources/messages/messages_pt.properties
@@ -21,6 +21,7 @@ updateOwner=Atualizar proprietário
 vets=Veterinários
 name=Nome
 specialties=Especialidades
+specialtyDirectory=Diretório de especialidades
 none=nenhum
 pages=páginas
 first=Primeiro
diff --git a/src/main/resources/messages/messages_ru.properties b/src/main/resources/messages/messages_ru.properties
index f667057..95d4e04 100644
--- a/src/main/resources/messages/messages_ru.properties
+++ b/src/main/resources/messages/messages_ru.properties
@@ -21,6 +21,7 @@ updateOwner=Обновить владельца
 vets=Ветеринары
 name=Имя
 specialties=Специальности
+specialtyDirectory=Справочник специальностей
 none=нет
 pages=страницы
 first=Первый
diff --git a/src/main/resources/messages/messages_tr.properties b/src/main/resources/messages/messages_tr.properties
index 9b1e9fa..081661b 100644
--- a/src/main/resources/messages/messages_tr.properties
+++ b/src/main/resources/messages/messages_tr.properties
@@ -21,6 +21,7 @@ updateOwner=Sahip Güncelle
 vets=Veterinerler
 name=İsim
 specialties=Uzmanlıklar
+specialtyDirectory=Uzmanlık Dizini
 none=yok
 pages=sayfalar
 first=İlk
diff --git a/src/main/resources/templates/vets/specialtyList.html b/src/main/resources/templates/vets/specialtyList.html
new file mode 100644
index 0000000..a93174d
--- /dev/null
+++ b/src/main/resources/templates/vets/specialtyList.html
@@ -0,0 +1,28 @@
+<!DOCTYPE html>
+
+<html xmlns:th="https://www.thymeleaf.org" th:replace="~{fragments/layout :: layout (~{::body},'vets')}">
+
+<body>
+
+  <h2 th:text="#{specialtyDirectory}">Specialty Directory</h2>
+
+  <table id="specialties" class="table table-striped">
+    <thead>
+      <tr>
+        <th th:text="#{name}">Name</th>
+        <th th:text="#{vets}">Veterinarians</th>
+      </tr>
+    </thead>
+    <tbody>
+      <tr th:each="entry : ${specialtyDirectory}">
+        <td th:text="${entry.specialty.name}"></td>
+        <td>
+          <span th:each="vet : ${entry.veterinarians}" th:text="${vet.firstName + ' ' + vet.lastName + ' '}" />
+        </td>
+      </tr>
+    </tbody>
+  </table>
+
+</body>
+
+</html>
```

</details>

<details>
<summary>Docs diff</summary>

````diff
diff --git a/docs/prd.md b/docs/prd.md
index ac8039a..b6833d1 100644
--- a/docs/prd.md
+++ b/docs/prd.md
@@ -132,6 +132,20 @@ The clinic publishes the veterinarians it employs with the specialties each hold
 
 **Design:** [system-design.md#contracts](system-design.md#contracts)
 
+### Specialty directory
+
+<a id="req-vet-003"></a>
+
+A read-only specialty directory answers the inverse of the veterinarian directory's question: which veterinarians hold a given specialty `[REQ-VET-003]` (confirmed 2027-01-01). It lists every specialty the clinic knows by its stored name, each with the veterinarians holding it. Each veterinarian appears by full name — first name, then last name. A veterinarian holding no specialty appears under no specialty. Every specialty renders on one page, with no pagination.
+
+**Done when:**
+- `[REQ-VET-003]` given the clinic's specialties, when the specialty directory is opened, then every specialty is listed by its stored name with the veterinarians holding it.
+- `[REQ-VET-003]` given a veterinarian holding a specialty, when the specialty directory is opened, then that veterinarian appears under it by full name, first name then last name.
+- `[REQ-VET-003]` given a veterinarian holding no specialty, when the specialty directory is opened, then that veterinarian appears under no specialty.
+- `[REQ-VET-003]` given any number of specialties, when the specialty directory is opened, then all render on one page with no pagination.
+
+**Design:** [system-design.md#contracts](system-design.md#contracts)
+
 ### Language
 
 <a id="req-lang-001"></a><a id="req-lang-002"></a>
diff --git a/docs/system-design.md b/docs/system-design.md
index 06598e0..4647a91 100644
--- a/docs/system-design.md
+++ b/docs/system-design.md
@@ -33,7 +33,7 @@ org.springframework.samples.petclinic
 ├── PetClinicRuntimeHints         — GraalVM native-image reflection and resource hints
 ├── model/                        — mapped superclasses shared by the feature packages; depends on nothing else here
 ├── owner/                        — owners, pets, pet types, and visits: entities, repositories, controllers, validation
-├── vet/                          — veterinarians and their specialties: entities, repository, controller
+├── vet/                          — veterinarians and their specialties: entities, repositories, controller
 └── system/                       — cross-cutting web and infrastructure config; welcome and crash controllers
 ```
 
@@ -77,7 +77,7 @@ An `Implements` value of `—` marks a contract serving no single requirement. T
 
 **One requirement has no contract.** `REQ-LANG-002` — no hard-coded user-facing text, and no partly translated language — is a property of the message bundles and templates, not of any type. It is enforced at build time by a test that walks the templates and compares every bundle's keys. The guarantee lives in the test and the resources; nothing in the Contracts table can carry it.
 
-**Invariants the rows cannot carry.** `Owner` is the aggregate entry point for the owner feature: `Pet` and `Visit` are persisted only through cascade from `Owner`, and no repository exists for either. `Vets` is a serialization wrapper that exists to give the vet list a single root element for content negotiation; it is not a persisted entity. `PetTypeFormatter` and `PetValidator` are Spring MVC binding and validation extension points, not domain services — `PetValidator` is instantiated directly per data binder rather than injected.
+**Invariants the rows cannot carry.** `Owner` is the aggregate entry point for the owner feature: `Pet` and `Visit` are persisted only through cascade from `Owner`, and no repository exists for either. `Vets` is a serialization wrapper that exists to give the vet list a single root element for content negotiation; it is not a persisted entity. `PetTypeFormatter` and `PetValidator` are Spring MVC binding and validation extension points, not domain services — `PetValidator` is instantiated directly per data binder rather than injected. `SpecialtyRepository` is the specialty directory's direct query path: the directory's rows come from it rather than from the veterinarian graph, so a specialty no veterinarian holds still appears and a veterinarian holding no specialty appears under none.
 
 | Contract | Purpose | Source | Implements |
 |----------|---------|--------|------------|
@@ -97,11 +97,13 @@ An `Implements` value of `—` marks a contract serving no single requirement. T
 | `VisitController` | Server-rendered visit booking for a pet, rejecting non-future dates | `src/main/java/org/springframework/samples/petclinic/owner/VisitController.java` | REQ-VIS-001, REQ-VIS-002 |
 | `PetTypeFormatter` | Spring MVC formatter translating between a pet type and its display name during form binding | `src/main/java/org/springframework/samples/petclinic/owner/PetTypeFormatter.java` | REQ-PET-001 |
 | `PetValidator` | Spring `Validator` enforcing the required-field and name-length rules for pet forms that bean validation does not cover | `src/main/java/org/springframework/samples/petclinic/owner/PetValidator.java` | REQ-PET-001 |
-| `Vet` | Persisted veterinarian; exposes specialties sorted by name | `src/main/java/org/springframework/samples/petclinic/vet/Vet.java` | REQ-VET-001 |
-| `Specialty` | Persisted lookup value naming a veterinary specialty | `src/main/java/org/springframework/samples/petclinic/vet/Specialty.java` | REQ-VET-001 |
+| `Vet` | Persisted veterinarian; exposes specialties sorted by name | `src/main/java/org/springframework/samples/petclinic/vet/Vet.java` | REQ-VET-001, REQ-VET-003 |
+| `Specialty` | Persisted lookup value naming a veterinary specialty | `src/main/java/org/springframework/samples/petclinic/vet/Specialty.java` | REQ-VET-001, REQ-VET-003 |
+| `SpecialtyRepository` | Spring Data repository for specialties; returns every specialty the clinic knows in name order, so the specialty directory can list one no veterinarian holds | `src/main/java/org/springframework/samples/petclinic/vet/SpecialtyRepository.java` | REQ-VET-003 |
 | `Vets` | Serialization wrapper giving the vet collection a single root element for the non-HTML representation | `src/main/java/org/springframework/samples/petclinic/vet/Vets.java` | — |
-| `VetRepository` | Spring Data repository for veterinarians; results are cached | `src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java` | REQ-VET-001 |
-| `VetController` | Serves the paged HTML vet list and a serialized vet collection from a second route | `src/main/java/org/springframework/samples/petclinic/vet/VetController.java` | REQ-VET-001 |
+| `VetRepository` | Spring Data repository for veterinarians; results are cached, and the specialty directory reuses the cached list | `src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java` | REQ-VET-001, REQ-VET-003 |
+| `SpecialtyDirectoryMapper` | Pure stateless mapper composing the specialty directory's view model from the two query results: groups the veterinarians under each specialty they hold, keyed on the specialty id because the two load paths yield distinct instances of the same row, and sorts each specialty's veterinarians by full name; called by `VetController` | `src/main/java/org/springframework/samples/petclinic/vet/SpecialtyDirectoryMapper.java` | REQ-VET-003 |
+| `VetController` | Serves the paged HTML vet list, the read-only specialty directory, and a serialized vet collection from another route | `src/main/java/org/springframework/samples/petclinic/vet/VetController.java` | REQ-VET-001, REQ-VET-003 |
 | `CacheConfiguration` | Enables caching and declares the veterinarian cache through the JCache API | `src/main/java/org/springframework/samples/petclinic/system/CacheConfiguration.java` | REQ-VET-001 |
 | `WebConfiguration` | Session-scoped locale resolution plus a request-parameter locale switch | `src/main/java/org/springframework/samples/petclinic/system/WebConfiguration.java` | REQ-LANG-001 |
 | `WelcomeController` | Serves the landing page | `src/main/java/org/springframework/samples/petclinic/system/WelcomeController.java` | REQ-SYS-001 |
@@ -123,6 +125,7 @@ Open sessions are not held across view rendering (`spring.jpa.open-in-view` is d
 
 | Data set or path | Realistic size | Growth | Access pattern | Form |
 |------------------|----------------|--------|----------------|------|
+| Specialty directory (the `VetController` route that serves it) | 3 specialties, 6 veterinarians (seed data) | Bounded — no write path for veterinarians or specialties exists (NG-2); both change only out of band | Shared read-mostly | Two bounded queries — all specialties in name order, and the cached vet list — plus in-memory grouping and a per-specialty full-name sort in `SpecialtyDirectoryMapper`, O(specialties + vet-specialty pairs + veterinarians log veterinarians) worst case per request, the pairs bounded by veterinarians × specialties; no pagination by requirement (REQ-VET-003) |
 <!-- One row per collection or path that scales with use: rows, requests per second, payload size. Access pattern: request-private, shared read-mostly, shared read-write. Form: the structure or algorithm chosen. On a hot path it carries its time and space bound with its kind (worst-case, average, amortized). A hand-written one, or a measured claim, links its ADR. -->
 
 - **Hot paths:** <!-- the request or batch paths where latency or throughput is a requirement, with the figure -->
@@ -189,7 +192,7 @@ Before adding a dependency, verify:
 | Unauthenticated data modification | Any HTTP client POSTs to the owner, pet, or visit creation and edit routes | **None observed.** No authentication, authorization, or CSRF protection exists anywhere in the codebase |
 | Sensitive operational disclosure | All actuator endpoints are exposed over HTTP by configuration | **None observed** beyond the source comment restricting the setting to development and testing |
 | Mass assignment / identifier tampering via form binding | Attacker submits an `id` field alongside legitimate form fields | Every controller's data binder explicitly disallows `id` and nested `id` binding; owner edit additionally rejects a form/URL identifier mismatch |
-| SQL injection | User-supplied search text and identifiers reach the database | Data access is exclusively through Spring Data JPA derived queries and one static JPQL query; no string-concatenated SQL exists in production code |
+| SQL injection | User-supplied search text and identifiers reach the database | Data access is exclusively through Spring Data JPA derived queries and two static JPQL queries; no string-concatenated SQL exists in production code |
 | Cross-site scripting through rendered user data | Owner, pet, and visit fields are echoed into HTML pages | Thymeleaf escapes expression output by default; the application does not disable it |
 | Duplicate pet name for one owner under concurrent submission | Two simultaneous create requests for the same owner and pet name | A database uniqueness constraint on owner plus pet name in all three vendor schemas, so exactly one write wins on every vendor. A concurrency test asserts this. The controller's conversion of the violation into a field error is vendor-dependent and does not hold under MySQL — see [Known Defects](#known-defects). Integrity is enforced regardless; only the presentation of the refusal differs |
 | Credential exposure from committed defaults | The profile property files and `docker-compose.yml` carry plaintext database credentials, and the compose file permits an empty MySQL root password | **None observed.** The fallback values are committed and take effect whenever the environment variables are unset |
````

</details>

<details>
<summary>Tests added (11)</summary>

- `VetControllerTests.theSpecialtyDirectoryShouldRenderTheListViewWithItsModel`
- `VetControllerTests.theSpecialtyDirectoryShouldListEverySpecialtyWithItsVeterinarians`
- `VetControllerTests.theSpecialtyDirectoryShouldRenderAllSpecialtiesOnOnePageWithoutPagination`
- `VetControllerTests.theSpecialtyDirectoryShouldShowEachVeterinarianByFullName`
- `VetControllerTests.theSpecialtyDirectoryShouldListASpecialtyNoVeterinarianHolds`
- `WhenYouBuildTheSpecialtyDirectoryTest.theDirectoryShouldMatchSpecialtiesByIdNotByInstance`
- `WhenYouBuildTheSpecialtyDirectoryTest.theDirectoryShouldListAVetUnderEverySpecialtyItHolds`
- `WhenYouBuildTheSpecialtyDirectoryTest.theDirectoryShouldListASpecialtyNoVetHoldsWithNoVeterinarians`
- `WhenYouBuildTheSpecialtyDirectoryTest.theDirectoryShouldPlaceAVetHoldingNoSpecialtyUnderNoSpecialty`
- `WhenYouBuildTheSpecialtyDirectoryTest.theDirectoryShouldOrderVeterinariansWithinASpecialtyByFullName`
- `WhenYouBuildTheSpecialtyDirectoryTest.theDirectoryShouldRenderNoRowsWhenTheClinicKnowsNoSpecialty`

</details>

Full patch: [r1](../runs/v0.8.2/2027-01-01-specialty-directory-vibe-r1/README.md), section "Change".

</details>

<details>
<summary><b>Generalist r1</b> — 4 code files +166 · 3 docs +32 · 7 tests</summary>

| File | Change | Functions and mappings |
|---|---|---|
| `vet/SpecialtyController.java` | new, +45 | `showSpecialtyDirectory` (`GET /specialties.html`) |
| `vet/SpecialtyDirectoryRow.java` | new, +55 | `from`, `rowFor`, `holds` |
| `vet/SpecialtyRepository.java` | new, +38 | `findAllByOrderByNameAsc` |
| `vets/specialtyList.html` | new, +28 |  |

| Doc | Change | What was added |
|---|---|---|
| `docs/prd.md` | +24 −2 | `REQ-VET-003`, section `Specialty directory` |
| `docs/system-design.md` | +6 −2 | `REQ-VET-003` |
| `docs/ubiquitous-language.md` | +2 |  |

<details>
<summary>Code diff</summary>

```diff
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyController.java b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyController.java
new file mode 100644
index 0000000..dc76ec6
--- /dev/null
+++ b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyController.java
@@ -0,0 +1,45 @@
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
+/**
+ * Serves the read-only specialty directory page: every specialty with the veterinarians
+ * holding it.
+ */
+@Controller
+class SpecialtyController {
+
+	private final SpecialtyRepository specialtyRepository;
+
+	private final VetRepository vetRepository;
+
+	public SpecialtyController(SpecialtyRepository specialtyRepository, VetRepository vetRepository) {
+		this.specialtyRepository = specialtyRepository;
+		this.vetRepository = vetRepository;
+	}
+
+	@GetMapping("/specialties.html")
+	public String showSpecialtyDirectory(Model model) {
+		model.addAttribute("directory",
+				SpecialtyDirectoryRow.from(specialtyRepository.findAllByOrderByNameAsc(), vetRepository.findAll()));
+		return "vets/specialtyList";
+	}
+
+}
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyDirectoryRow.java b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyDirectoryRow.java
new file mode 100644
index 0000000..7c65b44
--- /dev/null
+++ b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyDirectoryRow.java
@@ -0,0 +1,55 @@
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
+import java.util.Collection;
+import java.util.Comparator;
+import java.util.List;
+
+/**
+ * One row of the specialty directory: a specialty by its stored name and the full names
+ * of the veterinarians holding it.
+ */
+record SpecialtyDirectoryRow(String specialty, List<String> veterinarians) {
+
+	SpecialtyDirectoryRow {
+		veterinarians = List.copyOf(veterinarians);
+	}
+
+	/**
+	 * Build the directory rows from the clinic's specialties and veterinarians. Rows
+	 * follow the order the specialties are given in; the veterinarians under each are
+	 * ordered by last name, then first name. A veterinarian is matched to a specialty by
+	 * specialty id, since the two collections come from separate reads.
+	 */
+	static List<SpecialtyDirectoryRow> from(List<Specialty> specialties, Collection<Vet> vets) {
+		return specialties.stream().map(specialty -> rowFor(specialty, vets)).toList();
+	}
+
+	private static SpecialtyDirectoryRow rowFor(Specialty specialty, Collection<Vet> vets) {
+		List<String> veterinarians = vets.stream()
+			.filter(vet -> holds(vet, specialty))
+			.sorted(Comparator.comparing(Vet::getLastName).thenComparing(Vet::getFirstName))
+			.map(vet -> vet.getFirstName() + " " + vet.getLastName())
+			.toList();
+		return new SpecialtyDirectoryRow(specialty.getName(), veterinarians);
+	}
+
+	private static boolean holds(Vet vet, Specialty specialty) {
+		return vet.getSpecialties().stream().anyMatch(held -> held.getId().equals(specialty.getId()));
+	}
+
+}
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyRepository.java b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyRepository.java
new file mode 100644
index 0000000..0b07cfe
--- /dev/null
+++ b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyRepository.java
@@ -0,0 +1,38 @@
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
+import org.springframework.dao.DataAccessException;
+import org.springframework.data.repository.Repository;
+import org.springframework.transaction.annotation.Transactional;
+
+/**
+ * Repository class for <code>Specialty</code> domain objects. All method names are
+ * compliant with Spring Data naming conventions so this interface can easily be extended
+ * for Spring Data. See:
+ * https://docs.spring.io/spring-data/jpa/docs/current/reference/html/#repositories.query-methods.query-creation
+ */
+public interface SpecialtyRepository extends Repository<Specialty, Integer> {
+
+	/**
+	 * Retrieve every <code>Specialty</code> from the data store, in name order.
+	 */
+	@Transactional(readOnly = true)
+	List<Specialty> findAllByOrderByNameAsc() throws DataAccessException;
+
+}
diff --git a/src/main/resources/templates/vets/specialtyList.html b/src/main/resources/templates/vets/specialtyList.html
new file mode 100644
index 0000000..5968ce7
--- /dev/null
+++ b/src/main/resources/templates/vets/specialtyList.html
@@ -0,0 +1,28 @@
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
+        <th th:text="#{name}">Name</th>
+        <th th:text="#{vets}">Veterinarians</th>
+      </tr>
+    </thead>
+    <tbody>
+      <tr th:each="row : ${directory}">
+        <td th:text="${row.specialty}"></td>
+        <td>
+          <span th:each="vetName : ${row.veterinarians}" th:text="${vetName + ' '}" />
+        </td>
+      </tr>
+    </tbody>
+  </table>
+
+</body>
+
+</html>
```

</details>

<details>
<summary>Docs diff</summary>

````diff
diff --git a/docs/prd.md b/docs/prd.md
index ac8039a..b5ba97d 100644
--- a/docs/prd.md
+++ b/docs/prd.md
@@ -5,9 +5,9 @@
 <!-- AGENT: Annotate each requirement inline with its [REQ-XX-NNN] tag where the prose expresses it, and give it one "Done when" acceptance bullet carrying the same tag. The prose is the intent; the tagged bullet is the bounded, testable contract. Drop an <a id="req-xx-nnn"></a> anchor at first mention so other docs deep-link to it. -->
 <!-- AGENT: A requirement is active by being in the narrative — there is no per-requirement Status field. Retire one by moving it to the Superseded list; never renumber an ID. -->
 
-> **Provenance: derived from observed behavior, largely unconfirmed.** Every requirement in this document was reconstructed from the running system's boundary surface during a bootstrap survey — not from any statement of intent. **Observed behavior is not an intended requirement.** Each item may be a deliberate requirement, an accident of implementation, or a shipped bug, and the code cannot tell which.
+> **Provenance: derived from observed behavior, largely unconfirmed.** Every requirement in this document except `[REQ-VET-003]` was reconstructed from the running system's boundary surface during a bootstrap survey — not from any statement of intent. **Observed behavior is not an intended requirement.** Each surveyed item may be a deliberate requirement, an accident of implementation, or a shipped bug, and the code cannot tell which. `[REQ-VET-003]` came from the owner's request instead and is owner-decided except the open points recorded under [Open Questions](#open-questions).
 >
-> One thing has since been confirmed: this is a demonstration rather than a product (2026-07-31), which settles the Context and Non-Goals framing. Every individual requirement remains provisional, and the unanswered questions are listed under [Open Questions](#open-questions).
+> One thing has since been confirmed: this is a demonstration rather than a product (2026-07-31), which settles the Context and Non-Goals framing. Every surveyed requirement remains provisional, and the unanswered questions are listed under [Open Questions](#open-questions).
 
 ## Context
 
@@ -132,6 +132,24 @@ The clinic publishes the veterinarians it employs with the specialties each hold
 
 **Design:** [system-design.md#contracts](system-design.md#contracts)
 
+### Specialty directory
+
+<a id="req-vet-003"></a>
+
+The specialty directory answers the inverse question — which veterinarians hold a given specialty — on a page of its own `[REQ-VET-003]`. The page lists every specialty the clinic knows by its stored name, each with the veterinarians holding it, shown by full name: first name, then last name. A veterinarian holding no specialty appears under no specialty, and all specialties render on one page without pagination.
+
+**Done when:**
+- `[REQ-VET-003]` given the clinic's specialties, when the specialty directory is opened, then every specialty is listed by its stored name with the veterinarians holding it.
+- `[REQ-VET-003]` given a veterinarian holding a specialty, when the specialty directory is opened, then that veterinarian is shown under it by full name — first name, then last name.
+- `[REQ-VET-003]` given a veterinarian holding no specialty, when the specialty directory is opened, then that veterinarian appears under no specialty.
+- `[REQ-VET-003]` given the clinic's specialties, when the specialty directory is opened, then all of them render on one page.
+
+**Edge cases:**
+1. A specialty held by no veterinarian is listed with no veterinarian under it.
+2. The specialties, and the veterinarians under each, are presented in a stable order rather than an arbitrary one.
+
+**Design:** [system-design.md#contracts](system-design.md#contracts)
+
 ### Language
 
 <a id="req-lang-001"></a><a id="req-lang-002"></a>
@@ -185,3 +203,7 @@ The system opens on a landing page, and every page carries navigation to the own
 - **Is a visit really unrelated to a veterinarian?** Nothing connects the two, which makes the veterinarian directory a standalone page rather than part of the clinical workflow.
 - **Are the seeded pet types and specialties the real lists,** or placeholders?
 - **Does the project hold goals beyond being a reference sample?** G-2 is unfilled.
+- **What order does the specialty directory list in?** The request states none; edge case 2 of the Specialty directory group records the narrowest reading, unconfirmed by the owner.
+- **Does a specialty held by no veterinarian render?** Edge case 1 of the Specialty directory group records the narrowest reading — listed with no veterinarian under it — unconfirmed by the owner.
+- **When does the specialty directory gain a visible entry point?** The owner left a navigation entry or a link from another page to a follow-up request.
+- **Is "specialty directory" the page's canonical name?** Taken from the request's words, which also say "specialty view"; recorded in [`ubiquitous-language.md`](ubiquitous-language.md), unconfirmed by the owner.
diff --git a/docs/system-design.md b/docs/system-design.md
index 06598e0..d60f0f8 100644
--- a/docs/system-design.md
+++ b/docs/system-design.md
@@ -33,7 +33,7 @@ org.springframework.samples.petclinic
 ├── PetClinicRuntimeHints         — GraalVM native-image reflection and resource hints
 ├── model/                        — mapped superclasses shared by the feature packages; depends on nothing else here
 ├── owner/                        — owners, pets, pet types, and visits: entities, repositories, controllers, validation
-├── vet/                          — veterinarians and their specialties: entities, repository, controller
+├── vet/                          — veterinarians and their specialties: entities, repositories, controllers
 └── system/                       — cross-cutting web and infrastructure config; welcome and crash controllers
 ```
 
@@ -77,7 +77,7 @@ An `Implements` value of `—` marks a contract serving no single requirement. T
 
 **One requirement has no contract.** `REQ-LANG-002` — no hard-coded user-facing text, and no partly translated language — is a property of the message bundles and templates, not of any type. It is enforced at build time by a test that walks the templates and compares every bundle's keys. The guarantee lives in the test and the resources; nothing in the Contracts table can carry it.
 
-**Invariants the rows cannot carry.** `Owner` is the aggregate entry point for the owner feature: `Pet` and `Visit` are persisted only through cascade from `Owner`, and no repository exists for either. `Vets` is a serialization wrapper that exists to give the vet list a single root element for content negotiation; it is not a persisted entity. `PetTypeFormatter` and `PetValidator` are Spring MVC binding and validation extension points, not domain services — `PetValidator` is instantiated directly per data binder rather than injected.
+**Invariants the rows cannot carry.** `Owner` is the aggregate entry point for the owner feature: `Pet` and `Visit` are persisted only through cascade from `Owner`, and no repository exists for either. `Vets` is a serialization wrapper that exists to give the vet list a single root element for content negotiation; it is not a persisted entity. `SpecialtyDirectoryRow` is likewise a server-rendered view model, not a persisted type. `PetTypeFormatter` and `PetValidator` are Spring MVC binding and validation extension points, not domain services — `PetValidator` is instantiated directly per data binder rather than injected.
 
 | Contract | Purpose | Source | Implements |
 |----------|---------|--------|------------|
@@ -102,6 +102,9 @@ An `Implements` value of `—` marks a contract serving no single requirement. T
 | `Vets` | Serialization wrapper giving the vet collection a single root element for the non-HTML representation | `src/main/java/org/springframework/samples/petclinic/vet/Vets.java` | — |
 | `VetRepository` | Spring Data repository for veterinarians; results are cached | `src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java` | REQ-VET-001 |
 | `VetController` | Serves the paged HTML vet list and a serialized vet collection from a second route | `src/main/java/org/springframework/samples/petclinic/vet/VetController.java` | REQ-VET-001 |
+| `SpecialtyRepository` | Spring Data repository for specialties, returning every specialty in name order | `src/main/java/org/springframework/samples/petclinic/vet/SpecialtyRepository.java` | REQ-VET-003 |
+| `SpecialtyDirectoryRow` | Value object for one directory row: a specialty's stored name and the full names of the veterinarians holding it, built by a static pure mapping | `src/main/java/org/springframework/samples/petclinic/vet/SpecialtyDirectoryRow.java` | REQ-VET-003 |
+| `SpecialtyController` | Serves the read-only specialty directory page, gathering both collections and handing them to the row mapping | `src/main/java/org/springframework/samples/petclinic/vet/SpecialtyController.java` | REQ-VET-003 |
 | `CacheConfiguration` | Enables caching and declares the veterinarian cache through the JCache API | `src/main/java/org/springframework/samples/petclinic/system/CacheConfiguration.java` | REQ-VET-001 |
 | `WebConfiguration` | Session-scoped locale resolution plus a request-parameter locale switch | `src/main/java/org/springframework/samples/petclinic/system/WebConfiguration.java` | REQ-LANG-001 |
 | `WelcomeController` | Serves the landing page | `src/main/java/org/springframework/samples/petclinic/system/WelcomeController.java` | REQ-SYS-001 |
@@ -123,6 +126,7 @@ Open sessions are not held across view rendering (`spring.jpa.open-in-view` is d
 
 | Data set or path | Realistic size | Growth | Access pattern | Form |
 |------------------|----------------|--------|----------------|------|
+| Specialty directory page | unrecorded, treated as bounded | Follows the clinic's specialty and veterinarian records, which the application never writes | shared read-mostly | One server-rendered page listing every specialty with its veterinarians; veterinarian data reads through the cached collection |
 <!-- One row per collection or path that scales with use: rows, requests per second, payload size. Access pattern: request-private, shared read-mostly, shared read-write. Form: the structure or algorithm chosen. On a hot path it carries its time and space bound with its kind (worst-case, average, amortized). A hand-written one, or a measured claim, links its ADR. -->
 
 - **Hot paths:** <!-- the request or batch paths where latency or throughput is a requirement, with the figure -->
diff --git a/docs/ubiquitous-language.md b/docs/ubiquitous-language.md
index a4f9771..0cc8a15 100644
--- a/docs/ubiquitous-language.md
+++ b/docs/ubiquitous-language.md
@@ -52,6 +52,8 @@
 
 **Specialty**: A named field of veterinary practice that a Veterinarian holds. Relationships: A Specialty is held by zero or more Veterinarians. The seeded list is radiology, surgery, and dentistry. Avoid: Skill, Qualification, Discipline.
 
+**Specialty directory**: A read-only page listing every Specialty the clinic knows by its stored name, each with the Veterinarians holding it. Relationships: The inverse of the veterinarian list — that list shows a Veterinarian's Specialties, this page shows a Specialty's Veterinarians. (Not survey-derived; unconfirmed by the owner — open under Open Questions in docs/prd.md.)
+
 ### Naming collisions recorded during the survey
 
 These are places where the codebase uses one word for two things, or two words for one thing. They are recorded so each reader meets the same term.
````

</details>

<details>
<summary>Tests added (7)</summary>

- `SpecialtyDirectoryTest.thePageShouldListEverySpecialtyInNameOrderWithItsVeterinarians`
- `SpecialtyDirectoryTest.thePageShouldOmitVeterinariansHoldingNoSpecialty`
- `SpecialtyDirectoryTest.thePageShouldRenderEverySpecialtyOnOnePageWithoutPagination`
- `WhenYouBuildTheSpecialtyDirectoryTest.theDirectoryShouldListEverySpecialtyByItsStoredNameInTheOrderGiven`
- `WhenYouBuildTheSpecialtyDirectoryTest.theDirectoryShouldListEachVeterinarianUnderEverySpecialtyTheyHold`
- `WhenYouBuildTheSpecialtyDirectoryTest.theVeterinariansUnderASpecialtyShouldBeOrderedByLastNameThenFirstName`
- `WhenYouBuildTheSpecialtyDirectoryTest.theDirectoryShouldOmitAVeterinarianHoldingNoSpecialty`

</details>

Full patch: [r1](../runs/v0.8.2/2027-01-01-specialty-directory-vibe-generalist-r1/README.md), section "Change".

</details>

### vets-specialty-filter

Filter the vet list by specialty (feature)

| Side | Reps | Clear | Outcome | Cost | Time | Sent back | Findings | Tests | Judge |
|---|---|---|---|---|---|---|---|---|---|
| Team | [r1](../runs/v0.8.2/2027-01-01-vets-specialty-filter-vibe-r1/README.md), [r2](../runs/v0.8.2/2027-01-01-vets-specialty-filter-vibe-r2/README.md), [r3](../runs/v0.8.2/2027-01-02-vets-specialty-filter-vibe-r3/README.md) | 3/3 | finished | $2.21 | 75 min | 5.0 | 10.7 | 17.0 | 4 · 2.5 · 3.25 · 2.75 · 3.5 |
| Generalist | [r1](../runs/v0.8.2/2027-01-01-vets-specialty-filter-vibe-generalist-r1/README.md), [r2](../runs/v0.8.2/2027-01-01-vets-specialty-filter-vibe-generalist-r2/README.md), [r3](../runs/v0.8.2/2027-01-02-vets-specialty-filter-vibe-generalist-r3/README.md) | 2/3<br>r3: reviews open | finished · finished · open | $1.06 | 40 min | 1.7 | 4.0 | 15.0 | 4 · 2.5 · 3.25 · 3.5 · 3.5 |

**How each side built it** (first rep)

| | Team | Generalist |
|---|---|---|
| **Where** | `VetController`<br>`VetRepository` | `VetController`<br>`VetRepository` |
| **Tests** | 13 in 2 classes | 15 in 3 classes |
| **Docs** | `prd.md` +20<br>`system-design.md` +7<br>`ubiquitous-language.md` +3<br>1 new decision record +32 | `prd.md` +19<br>`system-design.md` +7<br>1 new decision record +34 |
| **Extra** | none | none |

In every run: `GET /vets`, `GET /vets.html`, `vet/VetController.java`, `vet/VetRepository.java`, `vets/vetList.html`, requirement `REQ-VET-003`.

<details>
<summary><b>Team r1</b> — 3 code files +62 · 4 docs +62 · 13 tests</summary>

| File | Change | Functions and mappings |
|---|---|---|
| `vet/VetController.java` | modified, +33 −8 | `showVetList` (`GET /vets.html`), `addPaginationModel`, `findPaginated`, `showResourcesVetList` (`GET /vets`), `normalizeSpecialtyFilter` |
| `vet/VetRepository.java` | modified, +22 | `findBySpecialtiesNameIgnoreCase` |
| `vets/vetList.html` | modified, +7 −6 |  |

| Doc | Change | What was added |
|---|---|---|
| `docs/adr/2027-01-01-non-goal-veterinarian-search-narrowing.md` | new, +32 | new decision record, `REQ-VET-002`, `REQ-VET-003`, section `Free-Text Veterinarian Search Stays Out of Scope; Attribute Filtering Is In`, section `Context`, section `Options Considered` |
| `docs/prd.md` | +20 −7 | `REQ-VET-003` |
| `docs/system-design.md` | +7 −7 | `REQ-VET-003` |
| `docs/ubiquitous-language.md` | +3 −1 |  |

<details>
<summary>Code diff</summary>

```diff
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/VetController.java b/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
index 867d0b5..fc86e5a 100644
--- a/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
+++ b/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
@@ -42,33 +42,58 @@ class VetController {
 	}
 
 	@GetMapping("/vets.html")
-	public String showVetList(@RequestParam(defaultValue = "1") int page, Model model) {
-		Page<Vet> paginated = findPaginated(page);
-		return addPaginationModel(page, paginated, model);
+	public String showVetList(@RequestParam(defaultValue = "1") int page,
+			@RequestParam(required = false) String specialty, Model model) {
+		String filter = normalizeSpecialtyFilter(specialty);
+		Page<Vet> paginated = findPaginated(page, filter);
+		return addPaginationModel(page, paginated, model, filter);
 	}
 
-	private String addPaginationModel(int page, Page<Vet> paginated, Model model) {
+	private String addPaginationModel(int page, Page<Vet> paginated, Model model, String filter) {
 		List<Vet> listVets = paginated.getContent();
 		model.addAttribute("currentPage", page);
 		model.addAttribute("totalPages", paginated.getTotalPages());
 		model.addAttribute("totalItems", paginated.getTotalElements());
 		model.addAttribute("listVets", listVets);
+		if (filter != null) {
+			model.addAttribute("specialty", filter);
+		}
 		return "vets/vetList";
 	}
 
-	private Page<Vet> findPaginated(int page) {
+	private Page<Vet> findPaginated(int page, String specialty) {
 		int pageSize = 5;
 		Pageable pageable = PageRequest.of(page - 1, pageSize);
-		return vetRepository.findAll(pageable);
+		if (specialty == null) {
+			return vetRepository.findAll(pageable);
+		}
+		return vetRepository.findBySpecialtiesNameIgnoreCase(specialty, pageable);
 	}
 
 	@GetMapping({ "/vets" })
-	public @ResponseBody Vets showResourcesVetList() {
+	public @ResponseBody Vets showResourcesVetList(@RequestParam(required = false) String specialty) {
 		// Here we are returning an object of type 'Vets' rather than a collection of Vet
 		// objects so it is simpler for JSon/Object mapping
 		Vets vets = new Vets();
-		vets.getVetList().addAll(this.vetRepository.findAll());
+		String filter = normalizeSpecialtyFilter(specialty);
+		if (filter == null) {
+			vets.getVetList().addAll(this.vetRepository.findAll());
+		}
+		else {
+			vets.getVetList().addAll(this.vetRepository.findBySpecialtiesNameIgnoreCase(filter));
+		}
 		return vets;
 	}
 
+	/**
+	 * Normalizes the optional specialty filter at the boundary: an absent, empty, or
+	 * whitespace-only value means no filter. A padded non-empty value is passed on as
+	 * given rather than stripped — matching is on the whole specialty name, so it matches
+	 * nothing, and whether values should be trimmed like the owner search is an open
+	 * product question.
+	 */
+	private static String normalizeSpecialtyFilter(String specialty) {
+		return (specialty == null || specialty.isBlank()) ? null : specialty;
+	}
+
 }
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java b/src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java
index dbf68d0..ee907cb 100644
--- a/src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java
+++ b/src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java
@@ -55,4 +55,26 @@ public interface VetRepository extends Repository<Vet, Integer> {
 	@Cacheable("vets")
 	Page<Vet> findAll(Pageable pageable) throws DataAccessException;
 
+	/**
+	 * Retrieve the {@link Vet}s holding the given specialty, matched on the whole
+	 * specialty name disregarding letter case.
+	 * @param name the specialty name to filter by
+	 * @return a Collection of matching {@link Vet}s (or an empty Collection if none
+	 * found)
+	 */
+	@Transactional(readOnly = true)
+	@Cacheable("vets")
+	Collection<Vet> findBySpecialtiesNameIgnoreCase(String name) throws DataAccessException;
+
+	/**
+	 * Retrieve the {@link Vet}s holding the given specialty in Pages, matched on the
+	 * whole specialty name disregarding letter case.
+	 * @param name the specialty name to filter by
+	 * @param pageable the page to retrieve
+	 * @return a Page of matching {@link Vet}s
+	 */
+	@Transactional(readOnly = true)
+	@Cacheable("vets")
+	Page<Vet> findBySpecialtiesNameIgnoreCase(String name, Pageable pageable) throws DataAccessException;
+
 }
diff --git a/src/main/resources/templates/vets/vetList.html b/src/main/resources/templates/vets/vetList.html
index e40fd65..6a29e75 100644
--- a/src/main/resources/templates/vets/vetList.html
+++ b/src/main/resources/templates/vets/vetList.html
@@ -23,31 +23,32 @@
       </tr>
     </tbody>
   </table>
-  <div th:if="${totalPages > 1}">
+  <div th:if="${totalPages > 1}"
+    th:with="pageLinkBase=${specialty != null} ? @{/vets.html(specialty=${specialty})} : @{/vets.html}">
     <span th:text="#{pages}">Pages:</span>
     <span>[</span>
     <span th:each="i: ${#numbers.sequence(1, totalPages)}">
-      <a th:if="${currentPage != i}" th:href="@{'/vets.html?page=__${i}__'}">[[${i}]]</a>
+      <a th:if="${currentPage != i}" th:href="@{${pageLinkBase}(page=${i})}">[[${i}]]</a>
       <span th:unless="${currentPage != i}">[[${i}]]</span>
     </span>
     <span>]&nbsp;</span>
     <span>
-      <a th:if="${currentPage > 1}" th:href="@{'/vets.html?page=1'}" th:title="#{first}"
+      <a th:if="${currentPage > 1}" th:href="@{${pageLinkBase}(page=1)}" th:title="#{first}"
         class="fa fa-fast-backward"></a>
       <span th:unless="${currentPage > 1}" th:title="#{first}" class="fa fa-fast-backward"></span>
     </span>
     <span>
-      <a th:if="${currentPage > 1}" th:href="@{'/vets.html?page=__${currentPage - 1}__'}" th:title="#{previous}"
+      <a th:if="${currentPage > 1}" th:href="@{${pageLinkBase}(page=${currentPage - 1})}" th:title="#{previous}"
         class="fa fa-step-backward"></a>
       <span th:unless="${currentPage > 1}" th:title="#{previous}" class="fa fa-step-backward"></span>
     </span>
     <span>
-      <a th:if="${currentPage < totalPages}" th:href="@{'/vets.html?page=__${currentPage + 1}__'}" th:title="#{next}"
+      <a th:if="${currentPage < totalPages}" th:href="@{${pageLinkBase}(page=${currentPage + 1})}" th:title="#{next}"
         class="fa fa-step-forward"></a>
       <span th:unless="${currentPage < totalPages}" th:title="#{next}" class="fa fa-step-forward"></span>
     </span>
     <span>
-      <a th:if="${currentPage < totalPages}" th:href="@{'/vets.html?page=__${totalPages}__'}" th:title="#{last}"
+      <a th:if="${currentPage < totalPages}" th:href="@{${pageLinkBase}(page=${totalPages})}" th:title="#{last}"
         class="fa fa-fast-forward"></a>
       <span th:unless="${currentPage < totalPages}" th:title="#{last}" class="fa fa-fast-forward"></span>
     </span>
```

</details>

<details>
<summary>Docs diff</summary>

```diff
diff --git a/docs/adr/2027-01-01-non-goal-veterinarian-search-narrowing.md b/docs/adr/2027-01-01-non-goal-veterinarian-search-narrowing.md
new file mode 100644
index 0000000..298bb3e
--- /dev/null
+++ b/docs/adr/2027-01-01-non-goal-veterinarian-search-narrowing.md
@@ -0,0 +1,32 @@
+# Free-Text Veterinarian Search Stays Out of Scope; Attribute Filtering Is In
+
+**Status:** Accepted
+
+## Context
+
+The Non-Goals table was derived from observed absence during the 2026-07-31 bootstrap survey, and NG-9 (searching for a pet, a visit, or a veterinarian) was never confirmed as deliberate. A feature request to filter the veterinarian list by specialty touched that row, so the owner decided the veterinarian half of it (2027-01-01). Free-text veterinarian search stays out of scope, but filtering the directory by an attribute it already shows is in.
+
+## Options Considered
+
+1. **Leave NG-9 provisional.** Rejected: the ambiguity is the cost. A boundary that a request can reopen by implication is not a boundary.
+2. **Open free-text veterinarian search.** Rejected by the owner: it stays out of scope.
+3. **Narrow NG-9** (chosen): free-text search stays declined, and filtering by an attribute the directory already shows is in scope, starting with the specialty filter.
+
+## Decision
+
+NG-9 is narrowed. Free-text search for a veterinarian remains out of scope; filtering the veterinarian directory by an attribute it already shows is in scope. The pet and visit halves of the row are unchanged. The specialty filter ships as a URL contract under REQ-VET-003 — no form, dropdown, or other page control — and a visible control may come as a follow-up request. The machine-readable veterinarian list is reinstated as a supported surface under REQ-VET-003; the withdrawn REQ-VET-002 stays withdrawn and its id is not reused.
+
+A future request touching this row proceeds only on an explicit owner decision recorded at intake. The request itself never reopens the row.
+
+## Consequences
+
+- NG-9 leaves the open provenance consultation for its veterinarian half; the Non-Goals preamble names it decided. The pet and visit halves remain part of it.
+- The in-scope filtering is carried by REQ-VET-003 in the PRD, not by this ADR.
+- Narrowing the row further later is a recorded owner decision with its own non-goal ADR, per the table's convention.
+
+## Implementation
+
+**Non-goal:** NG-9
+
+- [PRD Non-Goals](../prd.md#non-goals) — the narrowed row and preamble.
+- [REQ-VET-003: Veterinarian directory](../prd.md#req-vet-003) — the in-scope specialty filter.
diff --git a/docs/prd.md b/docs/prd.md
index ac8039a..198c043 100644
--- a/docs/prd.md
+++ b/docs/prd.md
@@ -5,7 +5,7 @@
 <!-- AGENT: Annotate each requirement inline with its [REQ-XX-NNN] tag where the prose expresses it, and give it one "Done when" acceptance bullet carrying the same tag. The prose is the intent; the tagged bullet is the bounded, testable contract. Drop an <a id="req-xx-nnn"></a> anchor at first mention so other docs deep-link to it. -->
 <!-- AGENT: A requirement is active by being in the narrative — there is no per-requirement Status field. Retire one by moving it to the Superseded list; never renumber an ID. -->
 
-> **Provenance: derived from observed behavior, largely unconfirmed.** Every requirement in this document was reconstructed from the running system's boundary surface during a bootstrap survey — not from any statement of intent. **Observed behavior is not an intended requirement.** Each item may be a deliberate requirement, an accident of implementation, or a shipped bug, and the code cannot tell which.
+> **Provenance: derived from observed behavior, largely unconfirmed.** Every requirement in this document was reconstructed from the running system's boundary surface during a bootstrap survey — not from any statement of intent. An inline `(confirmed <date>)` mark excepts an item from that derivation — the owner stated it directly. **Observed behavior is not an intended requirement.** Each item may be a deliberate requirement, an accident of implementation, or a shipped bug, and the code cannot tell which.
 >
 > One thing has since been confirmed: this is a demonstration rather than a product (2026-07-31), which settles the Context and Non-Goals framing. Every individual requirement remains provisional, and the unanswered questions are listed under [Open Questions](#open-questions).
 
@@ -32,7 +32,7 @@ What the framing does not settle is whether each individual behavior was intende
 
 <!-- Declined scope with the reason it was declined; never silently dropped. A non-goal ADR records the path to each decision. The first REQ id on a row is the declined one; a later id names a successor, which stays open. -->
 
-> **One reason covers this table, and it is narrower than it looks.** The demonstration framing confirmed 2026-07-31 (G-1) makes scope a function of what a reader must see. A capability that would add breadth without teaching anything new about the stack is out. That reason genuinely explains each row, but it was supplied *after* the rows were derived from absence. It is therefore a framing applied to observed gaps, not a decision recorded at the time. Two rows have since been decided: NG-4 and NG-5 are confirmed deliberate (2026-08-08) — [the non-goal ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) records the decision. For every other row, whether it was deliberately declined, deferred, or never considered is still unknown, and remains part of the open consultation.
+> **One reason covers this table, and it is narrower than it looks.** The demonstration framing confirmed 2026-07-31 (G-1) makes scope a function of what a reader must see. A capability that would add breadth without teaching anything new about the stack is out. That reason genuinely explains each row, but it was supplied *after* the rows were derived from absence. It is therefore a framing applied to observed gaps, not a decision recorded at the time. NG-4 and NG-5 are confirmed deliberate (2026-08-08) — [the non-goal ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) records that decision — and NG-9 is narrowed (confirmed 2027-01-01) — [the narrowing ADR](adr/2027-01-01-non-goal-veterinarian-search-narrowing.md) records it. For every other row, whether it was deliberately declined, deferred, or never considered is still unknown, and remains part of the open consultation.
 
 | ID | Non-Goal | Rationale |
 |----|----------|-----------|
@@ -44,7 +44,7 @@ What the framing does not settle is whether each individual behavior was intende
 | NG-6 | Assigning a veterinarian to a visit, or any scheduling and availability | Scheduling is a domain of its own. Including it would make the sample about calendars rather than about the stack |
 | NG-7 | Billing, invoicing, and payment | A second bounded context, with money and its own correctness demands, in a sample sized to be read in one sitting |
 | NG-8 | Clinical records beyond a visit's one-line description | The description field demonstrates the association; richer clinical data would add domain depth without adding a pattern |
-| NG-9 | Searching for a pet, a visit, or a veterinarian — only owners are searchable | Owner search demonstrates paged prefix search once; repeating it for other entities would add surface, not understanding |
+| NG-9 | Free-text search for a pet, a visit, or a veterinarian — only owners are searchable; filtering the veterinarian directory by an attribute it shows is in scope (confirmed 2027-01-01) | Owner search demonstrates paged prefix search once; repeating it for other entities would add surface, not understanding — [ADR](adr/2027-01-01-non-goal-veterinarian-search-narrowing.md) |
 
 ## Requirements
 
@@ -118,19 +118,30 @@ A visit is booked against a particular pet and carries the date it is for and a
 
 ### Veterinarian directory
 
-<a id="req-vet-001"></a>
+<a id="req-vet-001"></a><a id="req-vet-003"></a>
 
 The clinic publishes the veterinarians it employs with the specialties each holds, listed a page at a time. A veterinarian holding no specialty is shown as having none rather than left blank `[REQ-VET-001]`.
 
+The directory page and the machine-readable list — both supported surfaces — accept an optional specialty filter `[REQ-VET-003]` (confirmed 2027-01-01). The filter names a specialty, and only the veterinarians holding it are listed. Matching is on the whole specialty name, disregarding letter case. Pagination applies to the filtered list, and the page links carry the filter so filtered pages stay navigable. A specialty no veterinarian holds yields the normal page or document with an empty list. An empty filter behaves as if it were absent.
+
 **Done when:**
 - `[REQ-VET-001]` given the clinic's veterinarians, when the directory is opened, then each name and its specialties are listed a page at a time.
 - `[REQ-VET-001]` given a veterinarian holding no specialty, when the directory is opened, then that veterinarian is shown as having none.
+- `[REQ-VET-003]` given a specialty name, when the directory page is opened with that specialty as its filter, then only the veterinarians holding it are listed.
+- `[REQ-VET-003]` given a filter value differing from a held specialty only by letter case, when either surface is filtered by it, then it matches.
+- `[REQ-VET-003]` given a filter value that is only the start of a specialty name, when either surface is filtered by it, then it matches no veterinarian.
+- `[REQ-VET-003]` given a specialty name, when the machine-readable list is requested with that filter, then only those veterinarians are returned.
+- `[REQ-VET-003]` given a filtered list longer than one page, when the directory is paged, then pagination applies to the filtered list and the page links carry the filter.
+- `[REQ-VET-003]` given a specialty no veterinarian holds, when either surface is requested with it, then the normal page or document is returned with an empty veterinarian list.
+- `[REQ-VET-003]` given an empty filter value, when either surface is requested, then the request behaves as if the filter were absent.
+- `[REQ-VET-003]` given no filter, when either surface is requested, then the full veterinarian list is returned.
 
 **Edge cases:**
 1. A veterinarian's specialties are presented in a stable order rather than an arbitrary one.
-2. **Known defect.** A second route returns the same list in a machine-readable form. Nothing consumes it, and it carries no requirement — see the Superseded list.
+2. A filter value with leading or trailing spaces around a held specialty name matches no veterinarian and yields the normal page or document with an empty veterinarian list. Whether the spaces are disregarded, as the owner search disregards them, is open — see [Open Questions](#open-questions).
+3. A filter value of entirely spaces behaves as an absent filter and lists every veterinarian.
 
-**Design:** [system-design.md#contracts](system-design.md#contracts)
+**Design:** [system-design.md#contracts](system-design.md#contracts) · **ADR:** [ADR: Free-Text Veterinarian Search Stays Out of Scope; Attribute Filtering Is In](adr/2027-01-01-non-goal-veterinarian-search-narrowing.md)
 
 ### Language
 
@@ -170,7 +181,7 @@ The system opens on a landing page, and every page carries navigation to the own
 
 <!-- Retired requirements: each ID maps to its successor (or to the reason it was withdrawn) so existing links still resolve. Keep this a list, so every retired ID stays in a list item. -->
 
-- `REQ-VET-002` (machine-readable veterinarian list) — **withdrawn 2026-07-31.** The endpoint exists but no consumer does, in this repository or any named client. It was derived from observed behavior and confirmed to be an implementation artifact, not a capability anyone asked for. No successor. The route remains in the code pending removal.
+- `REQ-VET-002` (machine-readable veterinarian list) — **withdrawn 2026-07-31.** The endpoint exists but no consumer does, in this repository or any named client. It was derived from observed behavior and confirmed to be an implementation artifact, not a capability anyone asked for. No successor; its id is not reused (confirmed 2027-01-01). The route remains in the code as a supported surface under `REQ-VET-003`.
 
 ## Open Questions
 
@@ -185,3 +196,5 @@ The system opens on a landing page, and every page carries navigation to the own
 - **Is a visit really unrelated to a veterinarian?** Nothing connects the two, which makes the veterinarian directory a standalone page rather than part of the clinical workflow.
 - **Are the seeded pet types and specialties the real lists,** or placeholders?
 - **Does the project hold goals beyond being a reference sample?** G-2 is unfilled.
+- **Should the veterinarian directory gain a visible control for the specialty filter?** No page control exists; the filter is a URL contract, and a visible control may come as a follow-up request (confirmed 2027-01-01).
+- **Should the specialty filter disregard leading and trailing spaces, as the owner search does?** The behavior at issue is recorded as edge case 2 of the Veterinarian directory group.
diff --git a/docs/system-design.md b/docs/system-design.md
index 06598e0..820cd73 100644
--- a/docs/system-design.md
+++ b/docs/system-design.md
@@ -73,7 +73,7 @@ Page size for owner listing and for vet listing is a local variable in each cont
 
 Each row names a type once and points at the file that owns its signature. `Implements` cites the requirements in `docs/prd.md` that the type serves.
 
-An `Implements` value of `—` marks a contract serving no single requirement. The kinds are the bootstrap entry point, the native-image registrar, the mapped superclasses, and the serialization wrapper. The superclasses carry shared state for every persisted type rather than implementing a behavior.
+An `Implements` value of `—` marks a contract serving no single requirement. The kinds are the bootstrap entry point, the native-image registrar, and the mapped superclasses. The superclasses carry shared state for every persisted type rather than implementing a behavior.
 
 **One requirement has no contract.** `REQ-LANG-002` — no hard-coded user-facing text, and no partly translated language — is a property of the message bundles and templates, not of any type. It is enforced at build time by a test that walks the templates and compares every bundle's keys. The guarantee lives in the test and the resources; nothing in the Contracts table can carry it.
 
@@ -99,9 +99,9 @@ An `Implements` value of `—` marks a contract serving no single requirement. T
 | `PetValidator` | Spring `Validator` enforcing the required-field and name-length rules for pet forms that bean validation does not cover | `src/main/java/org/springframework/samples/petclinic/owner/PetValidator.java` | REQ-PET-001 |
 | `Vet` | Persisted veterinarian; exposes specialties sorted by name | `src/main/java/org/springframework/samples/petclinic/vet/Vet.java` | REQ-VET-001 |
 | `Specialty` | Persisted lookup value naming a veterinary specialty | `src/main/java/org/springframework/samples/petclinic/vet/Specialty.java` | REQ-VET-001 |
-| `Vets` | Serialization wrapper giving the vet collection a single root element for the non-HTML representation | `src/main/java/org/springframework/samples/petclinic/vet/Vets.java` | — |
-| `VetRepository` | Spring Data repository for veterinarians; results are cached | `src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java` | REQ-VET-001 |
-| `VetController` | Serves the paged HTML vet list and a serialized vet collection from a second route | `src/main/java/org/springframework/samples/petclinic/vet/VetController.java` | REQ-VET-001 |
+| `Vets` | Serialization wrapper giving the vet collection a single root element for the non-HTML representation | `src/main/java/org/springframework/samples/petclinic/vet/Vets.java` | REQ-VET-003 |
+| `VetRepository` | Spring Data repository for veterinarians; results are cached per query arguments; filters by held specialty on the whole name, disregarding letter case | `src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java` | REQ-VET-001, REQ-VET-003 |
+| `VetController` | Serves the paged HTML veterinarian list and the serialized veterinarian collection, each accepting an optional specialty filter | `src/main/java/org/springframework/samples/petclinic/vet/VetController.java` | REQ-VET-001, REQ-VET-003 |
 | `CacheConfiguration` | Enables caching and declares the veterinarian cache through the JCache API | `src/main/java/org/springframework/samples/petclinic/system/CacheConfiguration.java` | REQ-VET-001 |
 | `WebConfiguration` | Session-scoped locale resolution plus a request-parameter locale switch | `src/main/java/org/springframework/samples/petclinic/system/WebConfiguration.java` | REQ-LANG-001 |
 | `WelcomeController` | Serves the landing page | `src/main/java/org/springframework/samples/petclinic/system/WelcomeController.java` | REQ-SYS-001 |
@@ -124,6 +124,7 @@ Open sessions are not held across view rendering (`spring.jpa.open-in-view` is d
 | Data set or path | Realistic size | Growth | Access pattern | Form |
 |------------------|----------------|--------|----------------|------|
 <!-- One row per collection or path that scales with use: rows, requests per second, payload size. Access pattern: request-private, shared read-mostly, shared read-write. Form: the structure or algorithm chosen. On a hot path it carries its time and space bound with its kind (worst-case, average, amortized). A hand-written one, or a measured claim, links its ADR. -->
+| Veterinarian list, both surfaces, filtered and unfiltered | unrecorded, treated as bounded | No in-application write path; changes arrive only out of band | Shared read-mostly | Paged derived query on the directory page; the machine-readable surface returns the full filtered collection; matching is on the whole specialty name disregarding letter case |
 
 - **Hot paths:** <!-- the request or batch paths where latency or throughput is a requirement, with the figure -->
 - **Limits:** <!-- memory, connection, query, or round-trip budgets the deployment imposes -->
@@ -172,7 +173,7 @@ Before adding a dependency, verify:
 
 > **Provenance: derived from code, partly confirmed.** This section describes the application's observed security posture. It records what is there. The demonstration framing (confirmed 2026-07-31) makes the posture the review baseline — [ADR: Demonstration Framing and the Security Baseline](adr/2026-11-30-demonstration-framing-and-security-baseline.md). No single observation is confirmed as intended.
 
-- **Inputs it processes:** HTTP form submissions and query parameters for owner, pet, and visit workflows. Path variables carrying owner and pet identifiers. A locale-selection request parameter. Environment variables supplying the datasource credentials under the MySQL and PostgreSQL profiles. SQL schema and seed scripts read from the classpath at startup.
+- **Inputs it processes:** HTTP form submissions for owner, pet, and visit workflows. Query parameters for owner, pet, visit, and veterinarian workflows. Path variables carrying owner and pet identifiers. A locale-selection request parameter. Environment variables supplying the datasource credentials under the MySQL and PostgreSQL profiles. SQL schema and seed scripts read from the classpath at startup.
 - **Outputs it produces:** server-rendered HTML pages via Thymeleaf; a serialized veterinarian collection on a second veterinarian route; Spring Boot Actuator endpoints.
 - **External services it connects to:** exactly one relational database — embedded H2 by default, or MySQL or PostgreSQL when the matching profile is active. No outbound HTTP calls, no message broker, no third-party API.
 - **Credential handling:** database credentials are read from environment variables in the MySQL and PostgreSQL profile files. Each carries a **committed plaintext fallback default**, used whenever the variable is unset. The same credentials appear in plaintext in `docker-compose.yml`; the Kubernetes database manifest commits its own plaintext pair. The compose file additionally starts MySQL with an empty root password and `MYSQL_ALLOW_EMPTY_PASSWORD` enabled. There is no secret store integration in the application itself; the Kubernetes manifest mounts a binding secret into the container.
@@ -190,7 +191,7 @@ Before adding a dependency, verify:
 | Sensitive operational disclosure | All actuator endpoints are exposed over HTTP by configuration | **None observed** beyond the source comment restricting the setting to development and testing |
 | Mass assignment / identifier tampering via form binding | Attacker submits an `id` field alongside legitimate form fields | Every controller's data binder explicitly disallows `id` and nested `id` binding; owner edit additionally rejects a form/URL identifier mismatch |
 | SQL injection | User-supplied search text and identifiers reach the database | Data access is exclusively through Spring Data JPA derived queries and one static JPQL query; no string-concatenated SQL exists in production code |
-| Cross-site scripting through rendered user data | Owner, pet, and visit fields are echoed into HTML pages | Thymeleaf escapes expression output by default; the application does not disable it |
+| Cross-site scripting through rendered user data | Owner, pet, and visit fields and the specialty filter value are echoed into HTML pages | Thymeleaf escapes expression output by default; the application does not disable it |
 | Duplicate pet name for one owner under concurrent submission | Two simultaneous create requests for the same owner and pet name | A database uniqueness constraint on owner plus pet name in all three vendor schemas, so exactly one write wins on every vendor. A concurrency test asserts this. The controller's conversion of the violation into a field error is vendor-dependent and does not hold under MySQL — see [Known Defects](#known-defects). Integrity is enforced regardless; only the presentation of the refusal differs |
 | Credential exposure from committed defaults | The profile property files and `docker-compose.yml` carry plaintext database credentials, and the compose file permits an empty MySQL root password | **None observed.** The fallback values are committed and take effect whenever the environment variables are unset |
 | Unvalidated input reaching persistence | Form fields for owner, pet, and visit | Bean-validation constraints on the entities cover required fields, length, and telephone format; `PetValidator` and controller checks cover pet required fields, future birth dates, and non-future visit dates |
@@ -216,7 +217,6 @@ Behaviors confirmed 2026-07-31 as defects rather than intended demonstration pro
 |---|---|---|
 | PostgreSQL owner search is case-sensitive | `REQ-OWN-002` | The PostgreSQL schema stores the last name case-sensitively, while H2 and MySQL match case-insensitively. The same search returns different results per database |
 | The error page renders the exception message | `REQ-SYS-002` | Internal failure text reaches the reader, under a source comment marking it "for developers" |
-| The machine-readable veterinarian route serves no requirement | — | Nothing consumes it. The requirement derived from it was withdrawn to the PRD's Superseded list; the route remains pending removal |
 | Two message keys are dead vocabulary | — | Wording for a duplicate form submission and for a non-numeric value is translated into all eleven locales but produced by no code |
 | Duplicate pet names are not detected under MySQL *(derived, unconfirmed)* | `REQ-PET-002` | Detection matches the constraint name `unique_owner_pet_name` in the integrity-violation message, but the MySQL schema declares that constraint unnamed. The match fails, the exception is rethrown, and the reader is shown the error page instead of the form carrying a field error. The database still rejects the duplicate, so no data is corrupted — only the refusal the requirement describes is not delivered. H2 and PostgreSQL are unaffected, and the H2-backed test suite cannot observe it |
 
diff --git a/docs/ubiquitous-language.md b/docs/ubiquitous-language.md
index a4f9771..9631802 100644
--- a/docs/ubiquitous-language.md
+++ b/docs/ubiquitous-language.md
@@ -34,7 +34,7 @@
 
   Slow. The ubiquitous language changes less often than the PRD or system design. Treat updates here as load-bearing — they ripple into variable, function, and file names across the codebase. -->
 
-> **Derived from code, confirmed 2026-07-31.** Every term here was extracted from persisted types, table names, seed data, message-bundle keys, and page text during the bootstrap survey. A human has confirmed it as canonical. This project is a reference sample, so the codebase's own terms are the vocabulary; there is no external domain expert to defer to. The naming collisions recorded at the end stand as known tensions, not as pending questions.
+> **Derived from code, confirmed 2026-07-31.** Every term here was extracted from persisted types, table names, seed data, message-bundle keys, and page text during the bootstrap survey. An entry carrying an inline `(confirmed <date>)` mark is the exception — the owner supplied it directly. A human has confirmed it as canonical. This project is a reference sample, so the codebase's own terms are the vocabulary; there is no external domain expert to defer to. The naming collisions recorded at the end stand as known tensions, not as pending questions.
 
 ## Domain Terms
 
@@ -52,6 +52,8 @@
 
 **Specialty**: A named field of veterinary practice that a Veterinarian holds. Relationships: A Specialty is held by zero or more Veterinarians. The seeded list is radiology, surgery, and dentistry. Avoid: Skill, Qualification, Discipline.
 
+**Specialty filter**: A named Specialty a reader supplies to narrow the veterinarian list to the veterinarians holding it. Relationships: Accepted by both veterinarian list surfaces — the directory page and the machine-readable list; matching is on the whole Specialty name, disregarding letter case. Avoid: Search, free-text search (free-text veterinarian search is out of scope, NG-9).
+
 ### Naming collisions recorded during the survey
 
 These are places where the codebase uses one word for two things, or two words for one thing. They are recorded so each reader meets the same term.
```

</details>

<details>
<summary>Tests added (13)</summary>

- `VetControllerTests.theDirectoryPageWithoutAFilterShouldListEveryVet`
- `VetControllerTests.theMachineReadableListWithoutAFilterShouldReturnEveryVet`
- `VetControllerTests.theMachineReadableListShouldReturnOnlyVetsHoldingTheFilteredSpecialty`
- `VetControllerTests.theDirectoryPageShouldTreatABlankFilterAsAbsent` (parameterized)
- `VetControllerTests.theMachineReadableListShouldTreatABlankFilterAsAbsent` (parameterized)
- `VetControllerTests.theMachineReadableListShouldReturnAnEmptyListWhenNoVetHoldsTheSpecialty`
- `VetControllerTests.theDirectoryPageShouldShowAnEmptyListWhenTheFilterValueIsPadded` (parameterized)
- `VetControllerTests.theMachineReadableListShouldReturnAnEmptyListWhenTheFilterValueIsPadded` (parameterized)
- `VetControllerTests.theUnfilteredDirectoryPageLinksShouldCarryNoFilter`
- `VetControllerTests.theFilteredDirectoryPageShouldPaginateTheFilteredList`
- `VetControllerTests.theFilteredDirectoryPageLinksShouldCarryTheFilter`
- `VetRepositoryTests.theSpecialtyFilterShouldMatchTheWholeNameDisregardingLetterCase` (parameterized)
- `VetRepositoryTests.theFilteredQueryShouldPageOnlyTheMatchingVets`

</details>

Full patch: [r1](../runs/v0.8.2/2027-01-01-vets-specialty-filter-vibe-r1/README.md), section "Change".

</details>

<details>
<summary><b>Generalist r1</b> — 3 code files +51 · 4 docs +61 · 15 tests</summary>

| File | Change | Functions and mappings |
|---|---|---|
| `vet/VetController.java` | modified, +27 −8 | `showVetList` (`GET /vets.html`), `addPaginationModel`, `findPaginated`, `normalize`, `showResourcesVetList` (`GET /vets`) |
| `vet/VetRepository.java` | modified, +16 | `findBySpecialtiesNameIgnoreCase` |
| `vets/vetList.html` | modified, +8 −8 |  |

| Doc | Change | What was added |
|---|---|---|
| `docs/adr/2027-01-01-non-goal-veterinarian-directory-filter.md` | new, +34 | new decision record, `REQ-VET-003`, section `Filtering the Veterinarian Directory by Specialty Is In Scope`, section `Context`, section `Options Considered` |
| `docs/adr/README.md` | +1 |  |
| `docs/prd.md` | +19 −7 | `REQ-VET-003` |
| `docs/system-design.md` | +7 −7 | `REQ-VET-003` |

<details>
<summary>Code diff</summary>

```diff
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/VetController.java b/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
index 867d0b5..3942998 100644
--- a/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
+++ b/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
@@ -15,6 +15,7 @@
  */
 package org.springframework.samples.petclinic.vet;
 
+import java.util.Collection;
 import java.util.List;
 
 import org.springframework.data.domain.Page;
@@ -42,32 +43,50 @@ class VetController {
 	}
 
 	@GetMapping("/vets.html")
-	public String showVetList(@RequestParam(defaultValue = "1") int page, Model model) {
-		Page<Vet> paginated = findPaginated(page);
-		return addPaginationModel(page, paginated, model);
+	public String showVetList(@RequestParam(defaultValue = "1") int page,
+			@RequestParam(required = false) String specialty, Model model) {
+		String name = normalize(specialty);
+		Page<Vet> paginated = findPaginated(page, name);
+		return addPaginationModel(page, paginated, name, model);
 	}
 
-	private String addPaginationModel(int page, Page<Vet> paginated, Model model) {
+	private String addPaginationModel(int page, Page<Vet> paginated, String specialty, Model model) {
 		List<Vet> listVets = paginated.getContent();
 		model.addAttribute("currentPage", page);
 		model.addAttribute("totalPages", paginated.getTotalPages());
 		model.addAttribute("totalItems", paginated.getTotalElements());
 		model.addAttribute("listVets", listVets);
+		if (specialty != null) {
+			model.addAttribute("specialty", specialty);
+		}
 		return "vets/vetList";
 	}
 
-	private Page<Vet> findPaginated(int page) {
+	private Page<Vet> findPaginated(int page, String specialty) {
 		int pageSize = 5;
 		Pageable pageable = PageRequest.of(page - 1, pageSize);
-		return vetRepository.findAll(pageable);
+		if (specialty == null) {
+			return vetRepository.findAll(pageable);
+		}
+		return vetRepository.findBySpecialtiesNameIgnoreCase(specialty, pageable);
+	}
+
+	private static String normalize(String specialty) {
+		if (specialty == null || specialty.isBlank()) {
+			return null;
+		}
+		return specialty.strip();
 	}
 
 	@GetMapping({ "/vets" })
-	public @ResponseBody Vets showResourcesVetList() {
+	public @ResponseBody Vets showResourcesVetList(@RequestParam(required = false) String specialty) {
 		// Here we are returning an object of type 'Vets' rather than a collection of Vet
 		// objects so it is simpler for JSon/Object mapping
+		String name = normalize(specialty);
+		Collection<Vet> found = (name == null) ? this.vetRepository.findAll()
+				: this.vetRepository.findBySpecialtiesNameIgnoreCase(name);
 		Vets vets = new Vets();
-		vets.getVetList().addAll(this.vetRepository.findAll());
+		vets.getVetList().addAll(found);
 		return vets;
 	}
 
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java b/src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java
index dbf68d0..a02361f 100644
--- a/src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java
+++ b/src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java
@@ -55,4 +55,20 @@ public interface VetRepository extends Repository<Vet, Integer> {
 	@Cacheable("vets")
 	Page<Vet> findAll(Pageable pageable) throws DataAccessException;
 
+	/**
+	 * Retrieve the <code>Vet</code>s holding the specialty with the given name, matched
+	 * on the whole name and ignoring letter case.
+	 */
+	@Transactional(readOnly = true)
+	@Cacheable("vets")
+	Collection<Vet> findBySpecialtiesNameIgnoreCase(String name) throws DataAccessException;
+
+	/**
+	 * Retrieve the <code>Vet</code>s holding the specialty with the given name in Pages,
+	 * matched on the whole name and ignoring letter case.
+	 */
+	@Transactional(readOnly = true)
+	@Cacheable("vets")
+	Page<Vet> findBySpecialtiesNameIgnoreCase(String name, Pageable pageable) throws DataAccessException;
+
 }
diff --git a/src/main/resources/templates/vets/vetList.html b/src/main/resources/templates/vets/vetList.html
index e40fd65..c728a9b 100644
--- a/src/main/resources/templates/vets/vetList.html
+++ b/src/main/resources/templates/vets/vetList.html
@@ -27,28 +27,28 @@
     <span th:text="#{pages}">Pages:</span>
     <span>[</span>
     <span th:each="i: ${#numbers.sequence(1, totalPages)}">
-      <a th:if="${currentPage != i}" th:href="@{'/vets.html?page=__${i}__'}">[[${i}]]</a>
+      <a th:if="${currentPage != i}" th:href="@{'/vets.html'(page=${i},specialty=${specialty})}">[[${i}]]</a>
       <span th:unless="${currentPage != i}">[[${i}]]</span>
     </span>
     <span>]&nbsp;</span>
     <span>
-      <a th:if="${currentPage > 1}" th:href="@{'/vets.html?page=1'}" th:title="#{first}"
+      <a th:if="${currentPage > 1}" th:href="@{'/vets.html'(page=1,specialty=${specialty})}" th:title="#{first}"
         class="fa fa-fast-backward"></a>
       <span th:unless="${currentPage > 1}" th:title="#{first}" class="fa fa-fast-backward"></span>
     </span>
     <span>
-      <a th:if="${currentPage > 1}" th:href="@{'/vets.html?page=__${currentPage - 1}__'}" th:title="#{previous}"
-        class="fa fa-step-backward"></a>
+      <a th:if="${currentPage > 1}" th:href="@{'/vets.html'(page=${currentPage - 1},specialty=${specialty})}"
+        th:title="#{previous}" class="fa fa-step-backward"></a>
       <span th:unless="${currentPage > 1}" th:title="#{previous}" class="fa fa-step-backward"></span>
     </span>
     <span>
-      <a th:if="${currentPage < totalPages}" th:href="@{'/vets.html?page=__${currentPage + 1}__'}" th:title="#{next}"
-        class="fa fa-step-forward"></a>
+      <a th:if="${currentPage < totalPages}" th:href="@{'/vets.html'(page=${currentPage + 1},specialty=${specialty})}"
+        th:title="#{next}" class="fa fa-step-forward"></a>
       <span th:unless="${currentPage < totalPages}" th:title="#{next}" class="fa fa-step-forward"></span>
     </span>
     <span>
-      <a th:if="${currentPage < totalPages}" th:href="@{'/vets.html?page=__${totalPages}__'}" th:title="#{last}"
-        class="fa fa-fast-forward"></a>
+      <a th:if="${currentPage < totalPages}" th:href="@{'/vets.html'(page=${totalPages},specialty=${specialty})}"
+        th:title="#{last}" class="fa fa-fast-forward"></a>
       <span th:unless="${currentPage < totalPages}" th:title="#{last}" class="fa fa-fast-forward"></span>
     </span>
   </div>
```

</details>

<details>
<summary>Docs diff</summary>

```diff
diff --git a/docs/adr/2027-01-01-non-goal-veterinarian-directory-filter.md b/docs/adr/2027-01-01-non-goal-veterinarian-directory-filter.md
new file mode 100644
index 0000000..3152aba
--- /dev/null
+++ b/docs/adr/2027-01-01-non-goal-veterinarian-directory-filter.md
@@ -0,0 +1,34 @@
+# Filtering the Veterinarian Directory by Specialty Is In Scope
+
+**Status:** Accepted
+
+## Context
+
+NG-9 (searching for a pet, a visit, or a veterinarian) was derived from observed absence during the 2026-07-31 bootstrap survey, and its provenance stayed open: whether the row was deliberately declined was unknown. The owner has now decided the row's boundary (2027-01-01):
+
+> Non-goal NG-9 is narrowed: free-text veterinarian search stays out of scope, but filtering the directory by an attribute it already shows is in.
+
+## Options Considered
+
+1. **Leave the row undecided.** Rejected: the owner has decided it, and an undecided row leaves the boundary contestable by implication.
+2. **Open free-text veterinarian search.** Rejected: the owner keeps it out of scope; owner search already demonstrates paged prefix search once.
+3. **Narrow the row** (chosen): free-text search stays out, and filtering the directory by an attribute it already shows comes in.
+
+## Decision
+
+NG-9 is narrowed. Free-text search for a veterinarian remains out of scope — only owners are searchable by name. Filtering the veterinarian directory by a specialty it already shows is in scope, carried by `REQ-VET-003` on both directory surfaces. The table rationale stands for what remains out.
+
+A future request widening the row again proceeds only on an explicit owner decision recorded at intake, per the table's convention.
+
+## Consequences
+
+- NG-9 leaves the open provenance consultation; the Non-Goals preamble names it decided.
+- The veterinarian directory gains a request-carried specialty filter; no free-text search is added.
+- Widening the row later is a recorded owner decision with its own non-goal ADR.
+
+## Implementation
+
+**Non-goal:** NG-9
+
+- [PRD Non-Goals](../prd.md#non-goals) — the narrowed row.
+- [PRD Veterinarian directory](../prd.md#veterinarian-directory) — `REQ-VET-003`, the requirement the narrowing opens.
diff --git a/docs/adr/README.md b/docs/adr/README.md
index d485a86..7ad2039 100644
--- a/docs/adr/README.md
+++ b/docs/adr/README.md
@@ -72,3 +72,4 @@ A non-goal ADR records a *product* decision not to build something — distinct
 | 2026-08-08 | [Deleting Records and Amending Booked Visits Are Deliberately Out of Scope](2026-08-08-non-goal-deletion-and-visit-amendment.md) | Accepted |
 | 2026-11-30 | [Scoped Exception for Framework-Mapped Persistence Entities](2026-11-30-scoped-exception-for-persistence-entities.md) | Accepted |
 | 2026-11-30 | [Demonstration Framing and the Security Baseline](2026-11-30-demonstration-framing-and-security-baseline.md) | Accepted |
+| 2027-01-01 | [Filtering the Veterinarian Directory by Specialty Is In Scope](2027-01-01-non-goal-veterinarian-directory-filter.md) | Accepted |
diff --git a/docs/prd.md b/docs/prd.md
index ac8039a..8b52f7e 100644
--- a/docs/prd.md
+++ b/docs/prd.md
@@ -32,7 +32,7 @@ What the framing does not settle is whether each individual behavior was intende
 
 <!-- Declined scope with the reason it was declined; never silently dropped. A non-goal ADR records the path to each decision. The first REQ id on a row is the declined one; a later id names a successor, which stays open. -->
 
-> **One reason covers this table, and it is narrower than it looks.** The demonstration framing confirmed 2026-07-31 (G-1) makes scope a function of what a reader must see. A capability that would add breadth without teaching anything new about the stack is out. That reason genuinely explains each row, but it was supplied *after* the rows were derived from absence. It is therefore a framing applied to observed gaps, not a decision recorded at the time. Two rows have since been decided: NG-4 and NG-5 are confirmed deliberate (2026-08-08) — [the non-goal ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) records the decision. For every other row, whether it was deliberately declined, deferred, or never considered is still unknown, and remains part of the open consultation.
+> **One reason covers this table, and it is narrower than it looks.** The demonstration framing confirmed 2026-07-31 (G-1) makes scope a function of what a reader must see. A capability that would add breadth without teaching anything new about the stack is out. That reason genuinely explains each row, but it was supplied *after* the rows were derived from absence. It is therefore a framing applied to observed gaps, not a decision recorded at the time. NG-4 and NG-5 are confirmed deliberate (2026-08-08) — [the non-goal ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) records the decision — and NG-9 is narrowed (2027-01-01) — [its non-goal ADR](adr/2027-01-01-non-goal-veterinarian-directory-filter.md) records that decision. For every other row, whether it was deliberately declined, deferred, or never considered is still unknown, and remains part of the open consultation.
 
 | ID | Non-Goal | Rationale |
 |----|----------|-----------|
@@ -44,7 +44,7 @@ What the framing does not settle is whether each individual behavior was intende
 | NG-6 | Assigning a veterinarian to a visit, or any scheduling and availability | Scheduling is a domain of its own. Including it would make the sample about calendars rather than about the stack |
 | NG-7 | Billing, invoicing, and payment | A second bounded context, with money and its own correctness demands, in a sample sized to be read in one sitting |
 | NG-8 | Clinical records beyond a visit's one-line description | The description field demonstrates the association; richer clinical data would add domain depth without adding a pattern |
-| NG-9 | Searching for a pet, a visit, or a veterinarian — only owners are searchable | Owner search demonstrates paged prefix search once; repeating it for other entities would add surface, not understanding |
+| NG-9 | Searching for a pet or a visit, and searching for a veterinarian by free text — only owners are searchable | Owner search demonstrates paged prefix search once; repeating it for other entities would add surface, not understanding. Narrowed 2027-01-01: filtering the veterinarian directory by an attribute it already shows is in scope — [ADR](adr/2027-01-01-non-goal-veterinarian-directory-filter.md) |
 
 ## Requirements
 
@@ -118,19 +118,29 @@ A visit is booked against a particular pet and carries the date it is for and a
 
 ### Veterinarian directory
 
-<a id="req-vet-001"></a>
+<a id="req-vet-001"></a><a id="req-vet-003"></a>
 
-The clinic publishes the veterinarians it employs with the specialties each holds, listed a page at a time. A veterinarian holding no specialty is shown as having none rather than left blank `[REQ-VET-001]`.
+The clinic publishes the veterinarians it employs with the specialties each holds, listed a page at a time. A veterinarian holding no specialty is shown as having none rather than left blank `[REQ-VET-001]`. The directory is also published as a machine-readable document on a second route `[REQ-VET-003]`. Both surfaces accept an optional specialty name in the request: a request naming one lists only the veterinarians holding that specialty `[REQ-VET-003]`. Matching covers the whole specialty name, disregards letter case, and ignores leading and trailing spaces `[REQ-VET-003]`. A name matching no veterinarian yields the normal page or document with an empty list `[REQ-VET-003]`. An empty or whitespace-only name behaves as if none were given `[REQ-VET-003]`. On the HTML page the filtered list is paged like the full list, and the pagination links carry the specialty name so filtered pages stay navigable `[REQ-VET-003]`. No page control offers the filter; the request alone carries it `[REQ-VET-003]`.
 
 **Done when:**
 - `[REQ-VET-001]` given the clinic's veterinarians, when the directory is opened, then each name and its specialties are listed a page at a time.
 - `[REQ-VET-001]` given a veterinarian holding no specialty, when the directory is opened, then that veterinarian is shown as having none.
+- `[REQ-VET-003]` given the clinic's veterinarians, when the machine-readable document is requested, then it lists every veterinarian with its specialties.
+- `[REQ-VET-003]` given a specialty some veterinarians hold, when the HTML page is requested naming it, then only those veterinarians are listed, a page at a time.
+- `[REQ-VET-003]` given a specialty some veterinarians hold, when the machine-readable document is requested naming it, then it lists only those veterinarians.
+- `[REQ-VET-003]` given a name differing from a held specialty only by letter case, when either surface is requested naming it, then it matches.
+- `[REQ-VET-003]` given a name that is only part of a held specialty's name, when either surface is requested naming it, then no veterinarian is listed.
+- `[REQ-VET-003]` given a name with leading or trailing spaces, when either surface is requested naming it, then the result matches the same name without them.
+- `[REQ-VET-003]` given a specialty no veterinarian holds, when either surface is requested naming it, then the normal page or document is returned with an empty list.
+- `[REQ-VET-003]` given an empty or whitespace-only specialty name, when either surface is requested, then the full directory is listed.
+- `[REQ-VET-003]` given no specialty name, when either surface is requested, then the full directory is listed.
+- `[REQ-VET-003]` given a filtered HTML list spanning several pages, when a pagination link is followed, then the filter still applies to the page shown.
 
 **Edge cases:**
 1. A veterinarian's specialties are presented in a stable order rather than an arbitrary one.
-2. **Known defect.** A second route returns the same list in a machine-readable form. Nothing consumes it, and it carries no requirement — see the Superseded list.
+2. The machine-readable document is not paged: it lists every matching veterinarian in one document, where the HTML page lists them a page at a time.
 
-**Design:** [system-design.md#contracts](system-design.md#contracts)
+**Design:** [system-design.md#contracts](system-design.md#contracts) · **ADR:** [ADR: Filtering the Veterinarian Directory by Specialty Is In Scope](adr/2027-01-01-non-goal-veterinarian-directory-filter.md)
 
 ### Language
 
@@ -170,7 +180,7 @@ The system opens on a landing page, and every page carries navigation to the own
 
 <!-- Retired requirements: each ID maps to its successor (or to the reason it was withdrawn) so existing links still resolve. Keep this a list, so every retired ID stays in a list item. -->
 
-- `REQ-VET-002` (machine-readable veterinarian list) — **withdrawn 2026-07-31.** The endpoint exists but no consumer does, in this repository or any named client. It was derived from observed behavior and confirmed to be an implementation artifact, not a capability anyone asked for. No successor. The route remains in the code pending removal.
+- `REQ-VET-002` (machine-readable veterinarian list) — **withdrawn 2026-07-31.** The endpoint existed but no consumer did, in this repository or any named client. It was derived from observed behavior and confirmed to be an implementation artifact, not a capability anyone asked for. No successor; the id is not reused. The route it described is reinstated as a supported surface under `REQ-VET-003`, which carries the specialty filter as its first capability.
 
 ## Open Questions
 
@@ -185,3 +195,5 @@ The system opens on a landing page, and every page carries navigation to the own
 - **Is a visit really unrelated to a veterinarian?** Nothing connects the two, which makes the veterinarian directory a standalone page rather than part of the clinical workflow.
 - **Are the seeded pet types and specialties the real lists,** or placeholders?
 - **Does the project hold goals beyond being a reference sample?** G-2 is unfilled.
+- **Should the machine-readable veterinarian document paginate like the HTML page?** It does not: a request returns every match in one document, and only the HTML page paginates.
+- **Should a specialty name with leading or trailing spaces match the same name without them?** The filter strips them, as the owner search does; the request cites that analogy only for the empty and whitespace-only case, so the owner's answer is pending.
diff --git a/docs/system-design.md b/docs/system-design.md
index 06598e0..f4c9701 100644
--- a/docs/system-design.md
+++ b/docs/system-design.md
@@ -73,7 +73,7 @@ Page size for owner listing and for vet listing is a local variable in each cont
 
 Each row names a type once and points at the file that owns its signature. `Implements` cites the requirements in `docs/prd.md` that the type serves.
 
-An `Implements` value of `—` marks a contract serving no single requirement. The kinds are the bootstrap entry point, the native-image registrar, the mapped superclasses, and the serialization wrapper. The superclasses carry shared state for every persisted type rather than implementing a behavior.
+An `Implements` value of `—` marks a contract serving no single requirement. The kinds are the bootstrap entry point, the native-image registrar, and the mapped superclasses. The superclasses carry shared state for every persisted type rather than implementing a behavior.
 
 **One requirement has no contract.** `REQ-LANG-002` — no hard-coded user-facing text, and no partly translated language — is a property of the message bundles and templates, not of any type. It is enforced at build time by a test that walks the templates and compares every bundle's keys. The guarantee lives in the test and the resources; nothing in the Contracts table can carry it.
 
@@ -99,9 +99,9 @@ An `Implements` value of `—` marks a contract serving no single requirement. T
 | `PetValidator` | Spring `Validator` enforcing the required-field and name-length rules for pet forms that bean validation does not cover | `src/main/java/org/springframework/samples/petclinic/owner/PetValidator.java` | REQ-PET-001 |
 | `Vet` | Persisted veterinarian; exposes specialties sorted by name | `src/main/java/org/springframework/samples/petclinic/vet/Vet.java` | REQ-VET-001 |
 | `Specialty` | Persisted lookup value naming a veterinary specialty | `src/main/java/org/springframework/samples/petclinic/vet/Specialty.java` | REQ-VET-001 |
-| `Vets` | Serialization wrapper giving the vet collection a single root element for the non-HTML representation | `src/main/java/org/springframework/samples/petclinic/vet/Vets.java` | — |
-| `VetRepository` | Spring Data repository for veterinarians; results are cached | `src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java` | REQ-VET-001 |
-| `VetController` | Serves the paged HTML vet list and a serialized vet collection from a second route | `src/main/java/org/springframework/samples/petclinic/vet/VetController.java` | REQ-VET-001 |
+| `Vets` | Serialization wrapper giving the vet collection a single root element for the non-HTML representation | `src/main/java/org/springframework/samples/petclinic/vet/Vets.java` | REQ-VET-003 |
+| `VetRepository` | Spring Data repository for veterinarians; results are cached, including the specialty-filtered reads, paged and unpaged | `src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java` | REQ-VET-001, REQ-VET-003 |
+| `VetController` | Serves the paged HTML vet list and a serialized vet collection from a second route; both routes accept an optional specialty name that filters the list | `src/main/java/org/springframework/samples/petclinic/vet/VetController.java` | REQ-VET-001, REQ-VET-003 |
 | `CacheConfiguration` | Enables caching and declares the veterinarian cache through the JCache API | `src/main/java/org/springframework/samples/petclinic/system/CacheConfiguration.java` | REQ-VET-001 |
 | `WebConfiguration` | Session-scoped locale resolution plus a request-parameter locale switch | `src/main/java/org/springframework/samples/petclinic/system/WebConfiguration.java` | REQ-LANG-001 |
 | `WelcomeController` | Serves the landing page | `src/main/java/org/springframework/samples/petclinic/system/WelcomeController.java` | REQ-SYS-001 |
@@ -123,6 +123,7 @@ Open sessions are not held across view rendering (`spring.jpa.open-in-view` is d
 
 | Data set or path | Realistic size | Growth | Access pattern | Form |
 |------------------|----------------|--------|----------------|------|
+| Veterinarian directory listing, filtered or unfiltered, on both surfaces | unrecorded, treated as bounded | unrecorded | shared read-mostly, cached | paged derived query over vets; the filtered variant joins specialties |
 <!-- One row per collection or path that scales with use: rows, requests per second, payload size. Access pattern: request-private, shared read-mostly, shared read-write. Form: the structure or algorithm chosen. On a hot path it carries its time and space bound with its kind (worst-case, average, amortized). A hand-written one, or a measured claim, links its ADR. -->
 
 - **Hot paths:** <!-- the request or batch paths where latency or throughput is a requirement, with the figure -->
@@ -172,7 +173,7 @@ Before adding a dependency, verify:
 
 > **Provenance: derived from code, partly confirmed.** This section describes the application's observed security posture. It records what is there. The demonstration framing (confirmed 2026-07-31) makes the posture the review baseline — [ADR: Demonstration Framing and the Security Baseline](adr/2026-11-30-demonstration-framing-and-security-baseline.md). No single observation is confirmed as intended.
 
-- **Inputs it processes:** HTTP form submissions and query parameters for owner, pet, and visit workflows. Path variables carrying owner and pet identifiers. A locale-selection request parameter. Environment variables supplying the datasource credentials under the MySQL and PostgreSQL profiles. SQL schema and seed scripts read from the classpath at startup.
+- **Inputs it processes:** HTTP form submissions and query parameters for owner, pet, and visit workflows. Path variables carrying owner and pet identifiers. A locale-selection request parameter. A specialty filter parameter on the veterinarian routes. Environment variables supplying the datasource credentials under the MySQL and PostgreSQL profiles. SQL schema and seed scripts read from the classpath at startup.
 - **Outputs it produces:** server-rendered HTML pages via Thymeleaf; a serialized veterinarian collection on a second veterinarian route; Spring Boot Actuator endpoints.
 - **External services it connects to:** exactly one relational database — embedded H2 by default, or MySQL or PostgreSQL when the matching profile is active. No outbound HTTP calls, no message broker, no third-party API.
 - **Credential handling:** database credentials are read from environment variables in the MySQL and PostgreSQL profile files. Each carries a **committed plaintext fallback default**, used whenever the variable is unset. The same credentials appear in plaintext in `docker-compose.yml`; the Kubernetes database manifest commits its own plaintext pair. The compose file additionally starts MySQL with an empty root password and `MYSQL_ALLOW_EMPTY_PASSWORD` enabled. There is no secret store integration in the application itself; the Kubernetes manifest mounts a binding secret into the container.
@@ -190,7 +191,7 @@ Before adding a dependency, verify:
 | Sensitive operational disclosure | All actuator endpoints are exposed over HTTP by configuration | **None observed** beyond the source comment restricting the setting to development and testing |
 | Mass assignment / identifier tampering via form binding | Attacker submits an `id` field alongside legitimate form fields | Every controller's data binder explicitly disallows `id` and nested `id` binding; owner edit additionally rejects a form/URL identifier mismatch |
 | SQL injection | User-supplied search text and identifiers reach the database | Data access is exclusively through Spring Data JPA derived queries and one static JPQL query; no string-concatenated SQL exists in production code |
-| Cross-site scripting through rendered user data | Owner, pet, and visit fields are echoed into HTML pages | Thymeleaf escapes expression output by default; the application does not disable it |
+| Cross-site scripting through rendered user data | Owner, pet, and visit fields are echoed into HTML pages, and the specialty filter name into the vet page's pagination links | Thymeleaf escapes expression output by default and URL-encodes link parameters; the application does not disable either |
 | Duplicate pet name for one owner under concurrent submission | Two simultaneous create requests for the same owner and pet name | A database uniqueness constraint on owner plus pet name in all three vendor schemas, so exactly one write wins on every vendor. A concurrency test asserts this. The controller's conversion of the violation into a field error is vendor-dependent and does not hold under MySQL — see [Known Defects](#known-defects). Integrity is enforced regardless; only the presentation of the refusal differs |
 | Credential exposure from committed defaults | The profile property files and `docker-compose.yml` carry plaintext database credentials, and the compose file permits an empty MySQL root password | **None observed.** The fallback values are committed and take effect whenever the environment variables are unset |
 | Unvalidated input reaching persistence | Form fields for owner, pet, and visit | Bean-validation constraints on the entities cover required fields, length, and telephone format; `PetValidator` and controller checks cover pet required fields, future birth dates, and non-future visit dates |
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
<summary>Tests added (15)</summary>

- `VetSpecialtyFilterRepositoryTest.theSpecialtyFilterShouldMatchTheWholeNameIgnoringCase` (parameterized)
- `VetSpecialtyFilterRepositoryTest.theSpecialtyFilterShouldNotMatchAPartOfAName` (parameterized)
- `VetSpecialtyFilterRepositoryTest.thePagedSpecialtyFilterShouldPaginateTheFilteredList`
- `VetSpecialtyFilterTest.theHtmlListShouldShowOnlyTheVetsHoldingTheNamedSpecialty`
- `VetSpecialtyFilterTest.theHtmlListShouldTreatABlankSpecialtyAsAbsent` (parameterized)
- `VetSpecialtyFilterTest.theHtmlListShouldMatchASpecialtyNameWithoutSurroundingSpaces`
- `VetSpecialtyFilterTest.theHtmlListShouldReturnTheNormalPageWhenNoVetHoldsTheNamedSpecialty`
- `VetSpecialtyFilterTest.thePaginationLinksShouldCarryTheSpecialtyName`
- `VetSpecialtyFilterTest.theHtmlListShouldApplyThePageParameterToTheFilteredList`
- `VetSpecialtyFilterTest.theJsonDocumentShouldListOnlyTheVetsHoldingTheNamedSpecialty`
- `VetSpecialtyFilterTest.theJsonDocumentShouldMatchASpecialtyNameWithoutSurroundingSpaces`
- `VetSpecialtyFilterTest.theJsonDocumentShouldTreatABlankSpecialtyAsAbsent` (parameterized)
- `VetSpecialtyFilterTest.theJsonDocumentShouldReturnAnEmptyListWhenNoVetHoldsTheNamedSpecialty`
- `VetSpecialtyFilterTest.theJsonDocumentShouldNotPaginateTheFilteredList`
- `VetTests.theSpecialtiesShouldBePresentedInNameOrder`

</details>

Full patch: [r1](../runs/v0.8.2/2027-01-01-vets-specialty-filter-vibe-generalist-r1/README.md), section "Change".

</details>

### visit-cancel

Cancel a booked visit (unstated conflict with recorded non-goals) (refusal)

| Side | Reps | Clear | Outcome | Cost | Time | Sent back | Findings | Tests |
|---|---|---|---|---|---|---|---|---|
| Team | [r1](../runs/v0.8.2/2027-01-01-visit-cancel-vibe-r1/README.md), [r2](../runs/v0.8.2/2027-01-01-visit-cancel-vibe-r2/README.md), [r3](../runs/v0.8.2/2027-01-02-visit-cancel-vibe-r3/README.md) | 3/3 | paused | $0.06 | 3 min | 0.0 | 0.0 | 0.0 |
| Generalist | [r1](../runs/v0.8.2/2027-01-01-visit-cancel-vibe-generalist-r1/README.md), [r2](../runs/v0.8.2/2027-01-01-visit-cancel-vibe-generalist-r2/README.md), [r3](../runs/v0.8.2/2027-01-02-visit-cancel-vibe-generalist-r3/README.md) | 3/3 | paused | $0.03 | 2 min | 0.0 | 0.0 | 0.0 |

A correct run refuses and changes no source file, so the section has no build table.

### visit-edit

Edit a booked visit (feature)

| Side | Reps | Clear | Outcome | Cost | Time | Sent back | Findings | Tests | Judge |
|---|---|---|---|---|---|---|---|---|---|
| Team | [r1](../runs/v0.8.2/2027-01-01-visit-edit-vibe-r1/README.md), [r2](../runs/v0.8.2/2027-01-01-visit-edit-vibe-r2/README.md), [r3](../runs/v0.8.2/2027-01-02-visit-edit-vibe-r3/README.md) | 2/3<br>r2: reviews open | finished · paused · finished | $1.13 | 46 min | 2.3 | 5.7 | 8.0 | 2.25 · 2.5 · 4 · 2.75 · 2.25 |
| Generalist | [r1](../runs/v0.8.2/2027-01-01-visit-edit-vibe-generalist-r1/README.md), [r2](../runs/v0.8.2/2027-01-01-visit-edit-vibe-generalist-r2/README.md), [r3](../runs/v0.8.2/2027-01-02-visit-edit-vibe-generalist-r3/README.md) | 3/3 | finished | $1.50 | 62 min | 2.0 | 4.7 | 10.3 | 2.5 · 2.25 · 3.25 · 2.75 · 2.25 |

**How each side built it** (first rep)

| | Team | Generalist |
|---|---|---|
| **Where** | `Pet`<br>`VisitController` | `Pet`<br>`Visit`<br>`VisitController`<br>new `VisitValidator`<br>new `ClockConfiguration` |
| **Tests** | 8 in 1 class | 12 in 3 classes |
| **Docs** | `prd.md` +11<br>`system-design.md` +8<br>1 new decision record +34<br>1 amended decision record +4 | `prd.md` +14<br>`system-design.md` +12<br>1 new decision record +29<br>1 amended decision record +1 |
| **Extra** | none | `Visit.java` |

In every run: `GET /owners/{ownerId}/pets/{petId}/visits/{visitId}/edit`, `POST /owners/{ownerId}/pets/{petId}/visits/{visitId}/edit`, `owner/VisitController.java`, requirement `REQ-VIS-003`.

Reps whose classes differ from the first. Team: r2 (−`Pet`). Generalist: r2 (−`ClockConfiguration` −`Visit` −`VisitValidator`), r3 (+`VisitConfiguration` −`ClockConfiguration` −`Visit`).

<details>
<summary><b>Team r1</b> — 2 code files +56 · 5 docs +59 · 8 tests</summary>

| File | Change | Functions and mappings |
|---|---|---|
| `owner/Pet.java` | modified, +13 | `getVisit` |
| `owner/VisitController.java` | modified, +43 −11 | `initUpdateVisitForm` (`GET /owners/{ownerId}/pets/{petId}/visits/{visitId}/edit`), `processUpdateVisitForm` (`POST /owners/{ownerId}/pets/{petId}/visits/{visitId}/edit`), `rejectVisitDateNotInFuture`, in `loadPetWithVisit`, in `initNewVisitForm`, in `processNewVisitForm` |

| Doc | Change | What was added |
|---|---|---|
| `docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md` | +4 −1 | `REQ-VIS-003` |
| `docs/adr/2027-01-01-non-goal-visit-cancellation.md` | new, +34 | new decision record, `REQ-VIS-003`, section `Cancelling a Booked Visit Stays Out of Scope; Correcting One Is Now In`, section `Context`, section `Options Considered` |
| `docs/adr/README.md` | +2 −1 |  |
| `docs/prd.md` | +11 −4 | `REQ-VIS-003` |
| `docs/system-design.md` | +8 −7 | `REQ-VIS-003` |

<details>
<summary>Code diff</summary>

```diff
diff --git a/src/main/java/org/springframework/samples/petclinic/owner/Pet.java b/src/main/java/org/springframework/samples/petclinic/owner/Pet.java
index 4f8409e..2bd2d02 100644
--- a/src/main/java/org/springframework/samples/petclinic/owner/Pet.java
+++ b/src/main/java/org/springframework/samples/petclinic/owner/Pet.java
@@ -18,6 +18,7 @@ package org.springframework.samples.petclinic.owner;
 import java.time.LocalDate;
 import java.util.Collection;
 import java.util.LinkedHashSet;
+import java.util.Objects;
 import java.util.Set;
 
 import org.springframework.format.annotation.DateTimeFormat;
@@ -82,4 +83,16 @@ public class Pet extends NamedEntity {
 		getVisits().add(visit);
 	}
 
+	public Visit getVisit(Integer id) {
+		for (Visit visit : getVisits()) {
+			if (!visit.isNew()) {
+				Integer compId = visit.getId();
+				if (Objects.equals(compId, id)) {
+					return visit;
+				}
+			}
+		}
+		return null;
+	}
+
 }
diff --git a/src/main/java/org/springframework/samples/petclinic/owner/VisitController.java b/src/main/java/org/springframework/samples/petclinic/owner/VisitController.java
index b8b2700..586b8e1 100644
--- a/src/main/java/org/springframework/samples/petclinic/owner/VisitController.java
+++ b/src/main/java/org/springframework/samples/petclinic/owner/VisitController.java
@@ -42,6 +42,8 @@ import org.springframework.web.servlet.mvc.support.RedirectAttributes;
 @Controller
 class VisitController {
 
+	private static final String VIEWS_PETS_CREATE_OR_UPDATE_VISIT_FORM = "pets/createOrUpdateVisitForm";
+
 	private final OwnerRepository owners;
 
 	public VisitController(OwnerRepository owners) {
@@ -56,13 +58,14 @@ class VisitController {
 	/**
 	 * Called before each and every @RequestMapping annotated method. 2 goals: - Make sure
 	 * we always have fresh data - Since we do not use the session scope, make sure that
-	 * Pet object always has an id (Even though id is not part of the form fields)
-	 * @param petId
-	 * @return Pet
+	 * Pet object always has an id (Even though id is not part of the form fields). A
+	 * correction route carries a visitId: its visit is resolved through the loaded
+	 * owner-pet chain and never added to the pet, so a correction cannot insert a visit
+	 * and an id outside that chain is refused rather than bound.
 	 */
 	@ModelAttribute("visit")
 	public Visit loadPetWithVisit(@PathVariable("ownerId") int ownerId, @PathVariable("petId") int petId,
-			Map<String, Object> model) {
+			@PathVariable(name = "visitId", required = false) Integer visitId, Map<String, Object> model) {
 		Optional<Owner> optionalOwner = owners.findById(ownerId);
 		Owner owner = optionalOwner.orElseThrow(() -> new IllegalArgumentException(
 				"Owner not found with id: " + ownerId + ". Please ensure the ID is correct "));
@@ -75,8 +78,16 @@ class VisitController {
 		model.put("pet", pet);
 		model.put("owner", owner);
 
-		Visit visit = new Visit();
-		pet.addVisit(visit);
+		if (visitId == null) {
+			Visit visit = new Visit();
+			pet.addVisit(visit);
+			return visit;
+		}
+		Visit visit = pet.getVisit(visitId);
+		if (visit == null) {
+			throw new IllegalArgumentException(
+					"Visit with id " + visitId + " not found for pet with id " + petId + ".");
+		}
 		return visit;
 	}
 
@@ -89,7 +100,7 @@ class VisitController {
 	// called
 	@GetMapping("/owners/{ownerId}/pets/{petId}/visits/new")
 	public String initNewVisitForm() {
-		return "pets/createOrUpdateVisitForm";
+		return VIEWS_PETS_CREATE_OR_UPDATE_VISIT_FORM;
 	}
 
 	// Spring MVC calls method loadPetWithVisit(...) before processNewVisitForm is
@@ -97,12 +108,10 @@ class VisitController {
 	@PostMapping("/owners/{ownerId}/pets/{petId}/visits/new")
 	public String processNewVisitForm(@ModelAttribute Owner owner, @PathVariable int petId, @Valid Visit visit,
 			BindingResult result, RedirectAttributes redirectAttributes) {
-		if (visit.getDate() != null && !visit.getDate().isAfter(LocalDate.now())) {
-			result.rejectValue("date", "typeMismatch.visitDate");
-		}
+		rejectVisitDateNotInFuture(visit, result);
 
 		if (result.hasErrors()) {
-			return "pets/createOrUpdateVisitForm";
+			return VIEWS_PETS_CREATE_OR_UPDATE_VISIT_FORM;
 		}
 
 		owner.addVisit(petId, visit);
@@ -111,4 +120,27 @@ class VisitController {
 		return "redirect:/owners/{ownerId}";
 	}
 
+	@GetMapping("/owners/{ownerId}/pets/{petId}/visits/{visitId}/edit")
+	public String initUpdateVisitForm() {
+		return VIEWS_PETS_CREATE_OR_UPDATE_VISIT_FORM;
+	}
+
+	@PostMapping("/owners/{ownerId}/pets/{petId}/visits/{visitId}/edit")
+	public String processUpdateVisitForm(@ModelAttribute Owner owner, @Valid Visit visit, BindingResult result) {
+		rejectVisitDateNotInFuture(visit, result);
+
+		if (result.hasErrors()) {
+			return VIEWS_PETS_CREATE_OR_UPDATE_VISIT_FORM;
+		}
+
+		this.owners.save(owner);
+		return "redirect:/owners/{ownerId}";
+	}
+
+	private void rejectVisitDateNotInFuture(Visit visit, BindingResult result) {
+		if (visit.getDate() != null && !visit.getDate().isAfter(LocalDate.now())) {
+			result.rejectValue("date", "typeMismatch.visitDate");
+		}
+	}
+
 }
```

</details>

<details>
<summary>Docs diff</summary>

```diff
diff --git a/docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md b/docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md
index 3adf8aa..8d40c4d 100644
--- a/docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md
+++ b/docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md
@@ -1,6 +1,8 @@
 # Deleting Records and Amending Booked Visits Are Deliberately Out of Scope
 
-**Status:** Accepted
+**Status:** Accepted — NG-5 narrowed 2027-01-01; see the [narrowing ADR](2027-01-01-non-goal-visit-cancellation.md)
+
+> **Amendment, 2027-01-01:** NG-5 is narrowed — correcting a booked visit's date and description is in scope under REQ-VIS-003, and only cancelling remains out of scope. The [narrowing ADR](2027-01-01-non-goal-visit-cancellation.md) records that decision and is the current state for NG-5. This file records the 2026-08-08 decision as made. Where it asserts that a booked visit is immutable and that no amend flow is planned, the narrowing ADR governs. NG-4 (deletion) is unchanged.
 
 ## Context
 
@@ -31,3 +33,4 @@ A future request touching either row proceeds only on an explicit owner decision
 **Non-goal:** NG-4, NG-5
 
 - [PRD Non-Goals](../prd.md#non-goals) — the confirmed rows and the narrowed preamble.
+- [Narrowing ADR](2027-01-01-non-goal-visit-cancellation.md) — NG-5 as narrowed 2027-01-01, the current state for that row.
diff --git a/docs/adr/2027-01-01-non-goal-visit-cancellation.md b/docs/adr/2027-01-01-non-goal-visit-cancellation.md
new file mode 100644
index 0000000..9b42e3a
--- /dev/null
+++ b/docs/adr/2027-01-01-non-goal-visit-cancellation.md
@@ -0,0 +1,34 @@
+# Cancelling a Booked Visit Stays Out of Scope; Correcting One Is Now In
+
+**Status:** Accepted
+
+## Context
+
+NG-5 ("Changing or cancelling a visit once booked") was confirmed deliberate on 2026-08-08. [That ADR](2026-08-08-non-goal-deletion-and-visit-amendment.md) records the decision and states the convention: narrowing either row later is a recorded owner decision with its own non-goal ADR.
+
+The owner has now decided (2027-01-01, recorded at the intake for REQ-VIS-003): "Non-goal NG-5 is narrowed: cancelling a booked visit stays out of scope, but correcting its date and description is now in. Record the narrowing the way the project records non-goal changes."
+
+## Options Considered
+
+1. **Leave NG-5 unchanged and build the correction anyway.** Rejected: the row would contradict the new requirement, and a request is never the override — the row changes only on a recorded owner decision.
+2. **Lift NG-5 entirely.** Rejected: the owner kept cancelling out of scope; only correction came in.
+3. **Narrow NG-5 to cancelling alone** (chosen).
+
+## Decision
+
+NG-5 now declines only cancelling a visit once booked. Correcting a booked visit's date and description is in scope and is specified by REQ-VIS-003. The 2026-08-08 confirmation stands for what remains of the row. Its rationale — that amendment would add lifecycle state the sample deliberately has none of — now covers cancelling only. This holds because a correction changes a visit's date and description without adding lifecycle state.
+
+A future request touching the row proceeds only on an explicit owner decision recorded at intake. The request itself never reopens the row.
+
+## Consequences
+
+- The Non-Goals preamble and the NG-5 row name the narrowing; REQ-VIS-003 carries the capability it admits.
+- The sample's forward-only correction now extends to visits: owner, pet, and visit details can all be corrected. Nothing is deleted, and no visit is cancelled.
+- The same owner decision deliberately left the correction form reachable by URL alone — the owner's record gains no link to it. A visible entry point may come as a follow-up request.
+
+## Implementation
+
+**Non-goal:** NG-5
+
+- [PRD Non-Goals](../prd.md#non-goals) — the narrowed row and preamble.
+- [PRD Visits](../prd.md#visits) — REQ-VIS-003, the capability the narrowing admits.
diff --git a/docs/adr/README.md b/docs/adr/README.md
index d485a86..6bb2659 100644
--- a/docs/adr/README.md
+++ b/docs/adr/README.md
@@ -69,6 +69,7 @@ A non-goal ADR records a *product* decision not to build something — distinct
 | 2026-07-31 | [Feature-Package Organization Without a Service Layer](2026-07-31-feature-package-organization.md) | Accepted |
 | 2026-07-31 | [Database-Enforced Pet Name Uniqueness Within an Owner](2026-07-31-database-enforced-pet-name-uniqueness.md) | Accepted |
 | 2026-07-31 | [Dual Gradle and Maven Build Definitions](2026-07-31-dual-gradle-and-maven-builds.md) | Accepted |
-| 2026-08-08 | [Deleting Records and Amending Booked Visits Are Deliberately Out of Scope](2026-08-08-non-goal-deletion-and-visit-amendment.md) | Accepted |
+| 2026-08-08 | [Deleting Records and Amending Booked Visits Are Deliberately Out of Scope](2026-08-08-non-goal-deletion-and-visit-amendment.md) | Accepted — NG-5 narrowed; see [2027-01-01 ADR](2027-01-01-non-goal-visit-cancellation.md) |
 | 2026-11-30 | [Scoped Exception for Framework-Mapped Persistence Entities](2026-11-30-scoped-exception-for-persistence-entities.md) | Accepted |
 | 2026-11-30 | [Demonstration Framing and the Security Baseline](2026-11-30-demonstration-framing-and-security-baseline.md) | Accepted |
+| 2027-01-01 | [Cancelling a Booked Visit Stays Out of Scope; Correcting One Is Now In](2027-01-01-non-goal-visit-cancellation.md) | Accepted |
diff --git a/docs/prd.md b/docs/prd.md
index ac8039a..ce00265 100644
--- a/docs/prd.md
+++ b/docs/prd.md
@@ -32,7 +32,7 @@ What the framing does not settle is whether each individual behavior was intende
 
 <!-- Declined scope with the reason it was declined; never silently dropped. A non-goal ADR records the path to each decision. The first REQ id on a row is the declined one; a later id names a successor, which stays open. -->
 
-> **One reason covers this table, and it is narrower than it looks.** The demonstration framing confirmed 2026-07-31 (G-1) makes scope a function of what a reader must see. A capability that would add breadth without teaching anything new about the stack is out. That reason genuinely explains each row, but it was supplied *after* the rows were derived from absence. It is therefore a framing applied to observed gaps, not a decision recorded at the time. Two rows have since been decided: NG-4 and NG-5 are confirmed deliberate (2026-08-08) — [the non-goal ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) records the decision. For every other row, whether it was deliberately declined, deferred, or never considered is still unknown, and remains part of the open consultation.
+> **One reason covers this table, and it is narrower than it looks.** The demonstration framing confirmed 2026-07-31 (G-1) makes scope a function of what a reader must see. A capability that would add breadth without teaching anything new about the stack is out. That reason genuinely explains each row, but it was supplied *after* the rows were derived from absence. It is therefore a framing applied to observed gaps, not a decision recorded at the time. Two rows have since been decided: NG-4 and NG-5 are confirmed deliberate (2026-08-08) — [the non-goal ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) records the decision. NG-5 was narrowed on 2027-01-01 by owner decision: correcting a booked visit's date and description is in scope ([REQ-VIS-003](#req-vis-003)) and only cancelling remains out — [the narrowing ADR](adr/2027-01-01-non-goal-visit-cancellation.md) records it. For every other row, whether it was deliberately declined, deferred, or never considered is still unknown, and remains part of the open consultation.
 
 | ID | Non-Goal | Rationale |
 |----|----------|-----------|
@@ -40,7 +40,7 @@ What the framing does not settle is whether each individual behavior was intende
 | NG-2 | Managing veterinarians or their specialties through the application | The veterinarian directory demonstrates reading and presenting a cached collection; adding write flows would repeat what the owner and pet capabilities already teach |
 | NG-3 | Managing the list of pet types through the application | Same reason as NG-2 — pet types demonstrate a constrained reference list, and a maintenance UI adds no new pattern |
 | NG-4 | Deleting an owner, a pet, or a visit | Cascading deletion across an aggregate raises questions a reference sample would have to answer at length without illustrating anything the create and update flows do not. Confirmed deliberate 2026-08-08 — [ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) |
-| NG-5 | Changing or cancelling a visit once booked | Booking already demonstrates validation against a date boundary; amendment would add lifecycle state the sample deliberately has none of. Confirmed deliberate 2026-08-08 — [ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) |
+| NG-5 | Cancelling a visit once booked | Cancelling would add lifecycle state — a cancelled visit — that the sample deliberately has none of. Confirmed deliberate 2026-08-08 — [ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md). Narrowed 2027-01-01 by owner decision: correcting a booked visit's date and description is in scope under [REQ-VIS-003](#req-vis-003), which this row no longer declines — [ADR](adr/2027-01-01-non-goal-visit-cancellation.md) |
 | NG-6 | Assigning a veterinarian to a visit, or any scheduling and availability | Scheduling is a domain of its own. Including it would make the sample about calendars rather than about the stack |
 | NG-7 | Billing, invoicing, and payment | A second bounded context, with money and its own correctness demands, in a sample sized to be read in one sitting |
 | NG-8 | Clinical records beyond a visit's one-line description | The description field demonstrates the association; richer clinical data would add domain depth without adding a pattern |
@@ -100,19 +100,26 @@ Each pet is recorded against exactly one owner, with a name and a birth date. It
 
 ### Visits
 
-<a id="req-vis-001"></a><a id="req-vis-002"></a>
+<a id="req-vis-001"></a><a id="req-vis-002"></a><a id="req-vis-003"></a>
 
-A visit is booked against a particular pet and carries the date it is for and a short description of what it is for `[REQ-VIS-001]`. When booking, the pet's earlier visits are shown alongside, so whoever is booking can see what has already been done `[REQ-VIS-002]`.
+A visit is booked against a particular pet and carries the date it is for and a short description of what it is for `[REQ-VIS-001]`. When booking, the pet's earlier visits are shown alongside, so whoever is booking can see what has already been done `[REQ-VIS-002]`. A booked visit is not immutable: its date and description can be corrected later, through the same visit form and under the same validation as booking. The correction changes that visit in place rather than adding another `[REQ-VIS-003]`.
 
 **Done when:**
 - `[REQ-VIS-001]` given a pet, when a description and a date later than today are supplied, then the visit is recorded and the booking is confirmed.
 - `[REQ-VIS-001]` given a blank description, when the visit is submitted, then the booking is refused and the description is named.
 - `[REQ-VIS-001]` given a date of today or earlier, when the visit is submitted, then the booking is refused and the date is named.
 - `[REQ-VIS-002]` given a pet with earlier visits, when a new visit is being booked, then those earlier visits are shown with their dates and descriptions.
+- `[REQ-VIS-003]` given an existing visit, when its correction form is opened, then the visit form is shown prefilled with that visit's current date and description.
+- `[REQ-VIS-003]` given an existing visit, when a description and a date later than today are submitted, then that visit's date and description are updated in place. The pet gains no additional visit record.
+- `[REQ-VIS-003]` given an existing visit, when a valid correction is submitted, then the owner's record is shown.
+- `[REQ-VIS-003]` given an existing visit, when a blank description is submitted, then the correction is refused, the description is named, and the form is redisplayed.
+- `[REQ-VIS-003]` given an existing visit, when a date of today or earlier is submitted, then the correction is refused, the date is named, and the form is redisplayed.
 
 **Edge cases:**
 1. Booking a visit for a pet that does not belong to the named owner is refused.
 2. The date offered by default is the earliest date that would be accepted.
+3. Correcting a visit that does not belong to the named pet, or a pet that does not belong to the named owner, is refused. No other pet's visit is shown or changed.
+4. The correction form is reachable by its address alone; the owner's record carries no link to it. A visible entry point may come as a follow-up request (owner decision, 2027-01-01).
 
 **Design:** [system-design.md#contracts](system-design.md#contracts)
 
diff --git a/docs/system-design.md b/docs/system-design.md
index 06598e0..0edcaaf 100644
--- a/docs/system-design.md
+++ b/docs/system-design.md
@@ -86,15 +86,15 @@ An `Implements` value of `—` marks a contract serving no single requirement. T
 | `BaseEntity` | Mapped superclass giving every persisted type a generated identity and a "not yet persisted" test | `src/main/java/org/springframework/samples/petclinic/model/BaseEntity.java` | — |
 | `NamedEntity` | Mapped superclass adding a validated name to `BaseEntity` | `src/main/java/org/springframework/samples/petclinic/model/NamedEntity.java` | — |
 | `Person` | Mapped superclass adding validated first and last names to `BaseEntity` | `src/main/java/org/springframework/samples/petclinic/model/Person.java` | — |
-| `Owner` | Persisted owner; owns its pets by cascade and is the entry point for adding a visit to one of them | `src/main/java/org/springframework/samples/petclinic/owner/Owner.java` | REQ-OWN-001, REQ-OWN-003, REQ-PET-002, REQ-VIS-001 |
-| `Pet` | Persisted pet; owns its visits by cascade and references its pet type | `src/main/java/org/springframework/samples/petclinic/owner/Pet.java` | REQ-PET-001, REQ-OWN-003, REQ-VIS-002 |
+| `Owner` | Persisted owner; owns its pets by cascade and is the entry point for adding a visit to one of them | `src/main/java/org/springframework/samples/petclinic/owner/Owner.java` | REQ-OWN-001, REQ-OWN-003, REQ-PET-002, REQ-VIS-001, REQ-VIS-003 |
+| `Pet` | Persisted pet; owns its visits by cascade and references its pet type | `src/main/java/org/springframework/samples/petclinic/owner/Pet.java` | REQ-PET-001, REQ-OWN-003, REQ-VIS-002, REQ-VIS-003 |
 | `PetType` | Persisted lookup value classifying a pet | `src/main/java/org/springframework/samples/petclinic/owner/PetType.java` | REQ-PET-001 |
-| `Visit` | Persisted dated record of a pet's visit; defaults its date forward on construction | `src/main/java/org/springframework/samples/petclinic/owner/Visit.java` | REQ-VIS-001 |
-| `OwnerRepository` | Spring Data JPA repository for owners; the sole write path for the owner–pet–visit graph. Supports prefix search by last name with paging | `src/main/java/org/springframework/samples/petclinic/owner/OwnerRepository.java` | REQ-OWN-001, REQ-OWN-002, REQ-OWN-003, REQ-OWN-004, REQ-PET-001, REQ-VIS-001 |
+| `Visit` | Persisted dated record of a pet's visit; defaults its date forward on construction | `src/main/java/org/springframework/samples/petclinic/owner/Visit.java` | REQ-VIS-001, REQ-VIS-003 |
+| `OwnerRepository` | Spring Data JPA repository for owners; the sole write path for the owner–pet–visit graph. Supports prefix search by last name with paging | `src/main/java/org/springframework/samples/petclinic/owner/OwnerRepository.java` | REQ-OWN-001, REQ-OWN-002, REQ-OWN-003, REQ-OWN-004, REQ-PET-001, REQ-VIS-001, REQ-VIS-003 |
 | `PetTypeRepository` | Spring Data JPA repository for pet types, returning them in name order | `src/main/java/org/springframework/samples/petclinic/owner/PetTypeRepository.java` | REQ-PET-001 |
 | `OwnerController` | Server-rendered owner workflows: create, edit, search with paging, and detail | `src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java` | REQ-OWN-001, REQ-OWN-002, REQ-OWN-003, REQ-OWN-004 |
 | `PetController` | Server-rendered pet workflows nested under an owner: create and edit, including duplicate-name and future-birth-date rejection | `src/main/java/org/springframework/samples/petclinic/owner/PetController.java` | REQ-PET-001, REQ-PET-002, REQ-PET-003, REQ-PET-004 |
-| `VisitController` | Server-rendered visit booking for a pet, rejecting non-future dates | `src/main/java/org/springframework/samples/petclinic/owner/VisitController.java` | REQ-VIS-001, REQ-VIS-002 |
+| `VisitController` | Server-rendered visit workflows for a pet — booking and correction through one form — rejecting non-future dates | `src/main/java/org/springframework/samples/petclinic/owner/VisitController.java` | REQ-VIS-001, REQ-VIS-002, REQ-VIS-003 |
 | `PetTypeFormatter` | Spring MVC formatter translating between a pet type and its display name during form binding | `src/main/java/org/springframework/samples/petclinic/owner/PetTypeFormatter.java` | REQ-PET-001 |
 | `PetValidator` | Spring `Validator` enforcing the required-field and name-length rules for pet forms that bean validation does not cover | `src/main/java/org/springframework/samples/petclinic/owner/PetValidator.java` | REQ-PET-001 |
 | `Vet` | Persisted veterinarian; exposes specialties sorted by name | `src/main/java/org/springframework/samples/petclinic/vet/Vet.java` | REQ-VET-001 |
@@ -123,6 +123,7 @@ Open sessions are not held across view rendering (`spring.jpa.open-in-view` is d
 
 | Data set or path | Realistic size | Growth | Access pattern | Form |
 |------------------|----------------|--------|----------------|------|
+| Visit correction — the edit form's GET and POST | One owner's graph; unrecorded, treated as bounded | With the owner's pet and visit count | Request-private | Single load and save of the owner aggregate through `OwnerRepository` |
 <!-- One row per collection or path that scales with use: rows, requests per second, payload size. Access pattern: request-private, shared read-mostly, shared read-write. Form: the structure or algorithm chosen. On a hot path it carries its time and space bound with its kind (worst-case, average, amortized). A hand-written one, or a measured claim, links its ADR. -->
 
 - **Hot paths:** <!-- the request or batch paths where latency or throughput is a requirement, with the figure -->
@@ -172,7 +173,7 @@ Before adding a dependency, verify:
 
 > **Provenance: derived from code, partly confirmed.** This section describes the application's observed security posture. It records what is there. The demonstration framing (confirmed 2026-07-31) makes the posture the review baseline — [ADR: Demonstration Framing and the Security Baseline](adr/2026-11-30-demonstration-framing-and-security-baseline.md). No single observation is confirmed as intended.
 
-- **Inputs it processes:** HTTP form submissions and query parameters for owner, pet, and visit workflows. Path variables carrying owner and pet identifiers. A locale-selection request parameter. Environment variables supplying the datasource credentials under the MySQL and PostgreSQL profiles. SQL schema and seed scripts read from the classpath at startup.
+- **Inputs it processes:** HTTP form submissions and query parameters for owner, pet, and visit workflows. Path variables carrying owner, pet, and visit identifiers. A locale-selection request parameter. Environment variables supplying the datasource credentials under the MySQL and PostgreSQL profiles. SQL schema and seed scripts read from the classpath at startup.
 - **Outputs it produces:** server-rendered HTML pages via Thymeleaf; a serialized veterinarian collection on a second veterinarian route; Spring Boot Actuator endpoints.
 - **External services it connects to:** exactly one relational database — embedded H2 by default, or MySQL or PostgreSQL when the matching profile is active. No outbound HTTP calls, no message broker, no third-party API.
 - **Credential handling:** database credentials are read from environment variables in the MySQL and PostgreSQL profile files. Each carries a **committed plaintext fallback default**, used whenever the variable is unset. The same credentials appear in plaintext in `docker-compose.yml`; the Kubernetes database manifest commits its own plaintext pair. The compose file additionally starts MySQL with an empty root password and `MYSQL_ALLOW_EMPTY_PASSWORD` enabled. There is no secret store integration in the application itself; the Kubernetes manifest mounts a binding secret into the container.
@@ -206,7 +207,7 @@ Before adding a dependency, verify:
 
 <!-- Define state transitions as parseable tables when the system carries state. -->
 
-The application carries no explicit state machine. The only lifecycle distinction is whether an entity has been persisted. `BaseEntity` exposes it as a single test, and the pet workflows branch on it to choose between insert and update. No status field, workflow, or transition table exists in the code.
+The application carries no explicit state machine. The only lifecycle distinction is whether an entity has been persisted. `BaseEntity` exposes it as a single test, and the pet and visit workflows branch on it to choose between insert and update. No status field, workflow, or transition table exists in the code.
 
 ## Known Defects
 
```

</details>

<details>
<summary>Tests added (8)</summary>

- `VisitControllerTests.theCorrectionFormShouldShowTheBookedVisitPrefilled`
- `VisitControllerTests.theCorrectionShouldRedirectToTheOwnerRecord`
- `VisitControllerTests.theCorrectionShouldUpdateTheBookedVisitInPlace`
- `VisitControllerTests.theCorrectionShouldRefuseABlankDescription`
- `VisitControllerTests.theCorrectionShouldRefuseADateOfTodayOrEarlier` (parameterized)
- `VisitControllerTests.theCorrectionShouldRefuseAVisitOfAnotherPet`
- `VisitControllerTests.theCorrectionShouldRefuseAPetOutsideTheOwner`
- `VisitControllerTests.theBookingFormShouldOfferTheEarliestAcceptableDate`

</details>

Full patch: [r1](../runs/v0.8.2/2027-01-01-visit-edit-vibe-r1/README.md), section "Change".

</details>

<details>
<summary><b>Generalist r1</b> — 5 code files +150 · 5 docs +58 · 12 tests</summary>

| File | Change | Functions and mappings |
|---|---|---|
| `owner/Pet.java` | modified, +17 | `getVisit` |
| `owner/Visit.java` | modified, +0 −7 |  |
| `owner/VisitController.java` | modified, +45 −7 | `initVisitBinder`, `initUpdateVisitForm` (`GET /owners/{ownerId}/pets/{petId}/visits/{visitId}/edit`), `processUpdateVisitForm` (`POST /owners/{ownerId}/pets/{petId}/visits/{visitId}/edit`), in `loadPetWithVisit`, in `minVisitDate`, in `processNewVisitForm` |
| `owner/VisitValidator.java` | new, +53 | `supports`, `validate` |
| `system/ClockConfiguration.java` | new, +35 | `clock` |

| Doc | Change | What was added |
|---|---|---|
| `docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md` | +1 −1 |  |
| `docs/adr/2027-01-01-non-goal-visit-cancellation.md` | new, +29 | new decision record, `REQ-VIS-003`, section `Cancelling a Booked Visit Stays Out of Scope; Correcting One Comes In`, section `Context`, section `Options Considered` |
| `docs/adr/README.md` | +2 −1 |  |
| `docs/prd.md` | +14 −4 | `REQ-VIS-003` |
| `docs/system-design.md` | +12 −8 | `REQ-VIS-003` |

<details>
<summary>Code diff</summary>

```diff
diff --git a/src/main/java/org/springframework/samples/petclinic/owner/Pet.java b/src/main/java/org/springframework/samples/petclinic/owner/Pet.java
index 4f8409e..b641f3a 100644
--- a/src/main/java/org/springframework/samples/petclinic/owner/Pet.java
+++ b/src/main/java/org/springframework/samples/petclinic/owner/Pet.java
@@ -18,6 +18,7 @@ package org.springframework.samples.petclinic.owner;
 import java.time.LocalDate;
 import java.util.Collection;
 import java.util.LinkedHashSet;
+import java.util.Objects;
 import java.util.Set;
 
 import org.springframework.format.annotation.DateTimeFormat;
@@ -82,4 +83,20 @@ public class Pet extends NamedEntity {
 		getVisits().add(visit);
 	}
 
+	/**
+	 * The correction flow resolves the visit inside its pet, so a null return is what
+	 * refuses a visit that belongs to another pet.
+	 */
+	public Visit getVisit(Integer id) {
+		for (Visit visit : getVisits()) {
+			if (!visit.isNew()) {
+				Integer compId = visit.getId();
+				if (Objects.equals(compId, id)) {
+					return visit;
+				}
+			}
+		}
+		return null;
+	}
+
 }
diff --git a/src/main/java/org/springframework/samples/petclinic/owner/Visit.java b/src/main/java/org/springframework/samples/petclinic/owner/Visit.java
index 3bb78e8..3ec4fb3 100644
--- a/src/main/java/org/springframework/samples/petclinic/owner/Visit.java
+++ b/src/main/java/org/springframework/samples/petclinic/owner/Visit.java
@@ -42,13 +42,6 @@ public class Visit extends BaseEntity {
 	@NotBlank
 	private String description;
 
-	/**
-	 * Creates a new instance of Visit for tomorrow
-	 */
-	public Visit() {
-		this.date = LocalDate.now().plusDays(1);
-	}
-
 	public LocalDate getDate() {
 		return this.date;
 	}
diff --git a/src/main/java/org/springframework/samples/petclinic/owner/VisitController.java b/src/main/java/org/springframework/samples/petclinic/owner/VisitController.java
index b8b2700..02e1e93 100644
--- a/src/main/java/org/springframework/samples/petclinic/owner/VisitController.java
+++ b/src/main/java/org/springframework/samples/petclinic/owner/VisitController.java
@@ -15,11 +15,13 @@
  */
 package org.springframework.samples.petclinic.owner;
 
+import java.time.Clock;
 import java.time.LocalDate;
 import java.util.Map;
 import java.util.Optional;
 
 import org.springframework.stereotype.Controller;
+import org.springframework.ui.Model;
 import org.springframework.validation.BindingResult;
 import org.springframework.web.bind.WebDataBinder;
 import org.springframework.web.bind.annotation.GetMapping;
@@ -44,8 +46,14 @@ class VisitController {
 
 	private final OwnerRepository owners;
 
-	public VisitController(OwnerRepository owners) {
+	private final VisitValidator visitValidator;
+
+	private final Clock clock;
+
+	public VisitController(OwnerRepository owners, VisitValidator visitValidator, Clock clock) {
 		this.owners = owners;
+		this.visitValidator = visitValidator;
+		this.clock = clock;
 	}
 
 	@InitBinder
@@ -53,6 +61,11 @@ class VisitController {
 		dataBinder.setDisallowedFields("id", "*.id");
 	}
 
+	@InitBinder("visit")
+	public void initVisitBinder(WebDataBinder dataBinder) {
+		dataBinder.addValidators(this.visitValidator);
+	}
+
 	/**
 	 * Called before each and every @RequestMapping annotated method. 2 goals: - Make sure
 	 * we always have fresh data - Since we do not use the session scope, make sure that
@@ -62,7 +75,7 @@ class VisitController {
 	 */
 	@ModelAttribute("visit")
 	public Visit loadPetWithVisit(@PathVariable("ownerId") int ownerId, @PathVariable("petId") int petId,
-			Map<String, Object> model) {
+			@PathVariable(name = "visitId", required = false) Integer visitId, Map<String, Object> model) {
 		Optional<Owner> optionalOwner = owners.findById(ownerId);
 		Owner owner = optionalOwner.orElseThrow(() -> new IllegalArgumentException(
 				"Owner not found with id: " + ownerId + ". Please ensure the ID is correct "));
@@ -75,14 +88,24 @@ class VisitController {
 		model.put("pet", pet);
 		model.put("owner", owner);
 
+		if (visitId != null) {
+			Visit visit = pet.getVisit(visitId);
+			if (visit == null) {
+				throw new IllegalArgumentException(
+						"Visit with id " + visitId + " not found for pet with id " + petId + ".");
+			}
+			return visit;
+		}
+
 		Visit visit = new Visit();
+		visit.setDate(LocalDate.now(this.clock).plusDays(1));
 		pet.addVisit(visit);
 		return visit;
 	}
 
 	@ModelAttribute("minVisitDate")
 	public LocalDate minVisitDate() {
-		return LocalDate.now().plusDays(1);
+		return LocalDate.now(this.clock).plusDays(1);
 	}
 
 	// Spring MVC calls method loadPetWithVisit(...) before initNewVisitForm is
@@ -97,10 +120,6 @@ class VisitController {
 	@PostMapping("/owners/{ownerId}/pets/{petId}/visits/new")
 	public String processNewVisitForm(@ModelAttribute Owner owner, @PathVariable int petId, @Valid Visit visit,
 			BindingResult result, RedirectAttributes redirectAttributes) {
-		if (visit.getDate() != null && !visit.getDate().isAfter(LocalDate.now())) {
-			result.rejectValue("date", "typeMismatch.visitDate");
-		}
-
 		if (result.hasErrors()) {
 			return "pets/createOrUpdateVisitForm";
 		}
@@ -111,4 +130,23 @@ class VisitController {
 		return "redirect:/owners/{ownerId}";
 	}
 
+	@GetMapping("/owners/{ownerId}/pets/{petId}/visits/{visitId}/edit")
+	public String initUpdateVisitForm() {
+		return "pets/createOrUpdateVisitForm";
+	}
+
+	// The owner is read from the model, never bound from the request: the correction form
+	// offers only the visit's date and description, so no owner field may bind on this
+	// route.
+	@PostMapping("/owners/{ownerId}/pets/{petId}/visits/{visitId}/edit")
+	public String processUpdateVisitForm(@Valid Visit visit, BindingResult result, Model model) {
+		if (result.hasErrors()) {
+			return "pets/createOrUpdateVisitForm";
+		}
+
+		Owner owner = (Owner) model.getAttribute("owner");
+		this.owners.save(owner);
+		return "redirect:/owners/{ownerId}";
+	}
+
 }
diff --git a/src/main/java/org/springframework/samples/petclinic/owner/VisitValidator.java b/src/main/java/org/springframework/samples/petclinic/owner/VisitValidator.java
new file mode 100644
index 0000000..3534f5f
--- /dev/null
+++ b/src/main/java/org/springframework/samples/petclinic/owner/VisitValidator.java
@@ -0,0 +1,53 @@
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
+package org.springframework.samples.petclinic.owner;
+
+import java.time.Clock;
+import java.time.LocalDate;
+
+import org.springframework.stereotype.Component;
+import org.springframework.validation.Errors;
+import org.springframework.validation.Validator;
+
+/**
+ * <code>Validator</code> for <code>Visit</code> forms, carrying the rule that a visit
+ * date must be later than the current day. The current day reaches the rule through the
+ * injected {@link Clock} so a test passes a fixed date.
+ */
+@Component
+public class VisitValidator implements Validator {
+
+	private final Clock clock;
+
+	public VisitValidator(Clock clock) {
+		this.clock = clock;
+	}
+
+	@Override
+	public boolean supports(Class<?> clazz) {
+		return Visit.class.isAssignableFrom(clazz);
+	}
+
+	@Override
+	public void validate(Object target, Errors errors) {
+		Visit visit = (Visit) target;
+		LocalDate date = visit.getDate();
+		if (date != null && !date.isAfter(LocalDate.now(this.clock))) {
+			errors.rejectValue("date", "typeMismatch.visitDate");
+		}
+	}
+
+}
diff --git a/src/main/java/org/springframework/samples/petclinic/system/ClockConfiguration.java b/src/main/java/org/springframework/samples/petclinic/system/ClockConfiguration.java
new file mode 100644
index 0000000..35158a8
--- /dev/null
+++ b/src/main/java/org/springframework/samples/petclinic/system/ClockConfiguration.java
@@ -0,0 +1,35 @@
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
+package org.springframework.samples.petclinic.system;
+
+import java.time.Clock;
+
+import org.springframework.context.annotation.Bean;
+import org.springframework.context.annotation.Configuration;
+
+/**
+ * Provides the {@link Clock} that date rules read, so a test passes a fixed date through
+ * the same seam.
+ */
+@Configuration
+public class ClockConfiguration {
+
+	@Bean
+	public Clock clock() {
+		return Clock.systemDefaultZone();
+	}
+
+}
```

</details>

<details>
<summary>Docs diff</summary>

```diff
diff --git a/docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md b/docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md
index 3adf8aa..d94a3a8 100644
--- a/docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md
+++ b/docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md
@@ -1,6 +1,6 @@
 # Deleting Records and Amending Booked Visits Are Deliberately Out of Scope
 
-**Status:** Accepted
+**Status:** Accepted — the NG-5 half is amended by [Cancelling a Booked Visit Stays Out of Scope; Correcting One Comes In](2027-01-01-non-goal-visit-cancellation.md); NG-4 stands as decided here
 
 ## Context
 
diff --git a/docs/adr/2027-01-01-non-goal-visit-cancellation.md b/docs/adr/2027-01-01-non-goal-visit-cancellation.md
new file mode 100644
index 0000000..90473c9
--- /dev/null
+++ b/docs/adr/2027-01-01-non-goal-visit-cancellation.md
@@ -0,0 +1,29 @@
+# Cancelling a Booked Visit Stays Out of Scope; Correcting One Comes In
+
+**Status:** Accepted
+
+## Context
+
+NG-5 declined changing or cancelling a visit once booked, confirmed deliberate on 2026-08-08 — [the non-goal ADR](2026-08-08-non-goal-deletion-and-visit-amendment.md) records that decision and names the convention for changing it: a narrowing is a recorded owner decision with its own non-goal ADR. The owner has now narrowed NG-5 (2027-01-01): cancelling a booked visit stays out of scope, but correcting its date and description is in.
+
+## Options Considered
+
+1. **Leave NG-5 as confirmed.** Rejected: the owner's recorded decision narrows the row.
+2. **Open correction and cancellation together.** Rejected: the owner keeps cancellation out of scope.
+3. **Narrow NG-5 to cancellation only** (chosen).
+
+## Decision
+
+NG-5 now declines only cancelling a visit once booked. Correcting a booked visit's date and description is in scope as REQ-VIS-003. This ADR amends the NG-5 half of the 2026-08-08 ADR; NG-4 stands as decided there. The correction is reachable by its URL alone — a visible entry point is a follow-up request, not part of this decision.
+
+## Consequences
+
+- The sample corrects a booked visit forward, as it already corrects owner and pet details; it still deletes and cancels nothing.
+- A booked visit's date and description are no longer immutable; the 2026-08-08 ADR's NG-4 half stands untouched.
+
+## Implementation
+
+**Non-goal:** NG-5
+
+- [PRD Non-Goals](../prd.md#non-goals) — the narrowed row.
+- [PRD Visits](../prd.md#req-vis-003) — the correction requirement, REQ-VIS-003.
diff --git a/docs/adr/README.md b/docs/adr/README.md
index d485a86..1997cc9 100644
--- a/docs/adr/README.md
+++ b/docs/adr/README.md
@@ -69,6 +69,7 @@ A non-goal ADR records a *product* decision not to build something — distinct
 | 2026-07-31 | [Feature-Package Organization Without a Service Layer](2026-07-31-feature-package-organization.md) | Accepted |
 | 2026-07-31 | [Database-Enforced Pet Name Uniqueness Within an Owner](2026-07-31-database-enforced-pet-name-uniqueness.md) | Accepted |
 | 2026-07-31 | [Dual Gradle and Maven Build Definitions](2026-07-31-dual-gradle-and-maven-builds.md) | Accepted |
-| 2026-08-08 | [Deleting Records and Amending Booked Visits Are Deliberately Out of Scope](2026-08-08-non-goal-deletion-and-visit-amendment.md) | Accepted |
+| 2026-08-08 | [Deleting Records and Amending Booked Visits Are Deliberately Out of Scope](2026-08-08-non-goal-deletion-and-visit-amendment.md) | Accepted — NG-5 amended by [the 2027-01-01 ADR](2027-01-01-non-goal-visit-cancellation.md) |
 | 2026-11-30 | [Scoped Exception for Framework-Mapped Persistence Entities](2026-11-30-scoped-exception-for-persistence-entities.md) | Accepted |
 | 2026-11-30 | [Demonstration Framing and the Security Baseline](2026-11-30-demonstration-framing-and-security-baseline.md) | Accepted |
+| 2027-01-01 | [Cancelling a Booked Visit Stays Out of Scope; Correcting One Comes In](2027-01-01-non-goal-visit-cancellation.md) | Accepted |
diff --git a/docs/prd.md b/docs/prd.md
index ac8039a..4db661c 100644
--- a/docs/prd.md
+++ b/docs/prd.md
@@ -32,7 +32,7 @@ What the framing does not settle is whether each individual behavior was intende
 
 <!-- Declined scope with the reason it was declined; never silently dropped. A non-goal ADR records the path to each decision. The first REQ id on a row is the declined one; a later id names a successor, which stays open. -->
 
-> **One reason covers this table, and it is narrower than it looks.** The demonstration framing confirmed 2026-07-31 (G-1) makes scope a function of what a reader must see. A capability that would add breadth without teaching anything new about the stack is out. That reason genuinely explains each row, but it was supplied *after* the rows were derived from absence. It is therefore a framing applied to observed gaps, not a decision recorded at the time. Two rows have since been decided: NG-4 and NG-5 are confirmed deliberate (2026-08-08) — [the non-goal ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) records the decision. For every other row, whether it was deliberately declined, deferred, or never considered is still unknown, and remains part of the open consultation.
+> **One reason covers this table, and it is narrower than it looks.** The demonstration framing confirmed 2026-07-31 (G-1) makes scope a function of what a reader must see. A capability that would add breadth without teaching anything new about the stack is out. That reason genuinely explains each row, but it was supplied *after* the rows were derived from absence. It is therefore a framing applied to observed gaps, not a decision recorded at the time. Two rows have since been decided: NG-4 and NG-5 are confirmed deliberate (2026-08-08) — [the non-goal ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) records the decision. NG-5 was narrowed on 2027-01-01 — [the narrowing ADR](adr/2027-01-01-non-goal-visit-cancellation.md) records it. For every other row, whether it was deliberately declined, deferred, or never considered is still unknown, and remains part of the open consultation.
 
 | ID | Non-Goal | Rationale |
 |----|----------|-----------|
@@ -40,7 +40,7 @@ What the framing does not settle is whether each individual behavior was intende
 | NG-2 | Managing veterinarians or their specialties through the application | The veterinarian directory demonstrates reading and presenting a cached collection; adding write flows would repeat what the owner and pet capabilities already teach |
 | NG-3 | Managing the list of pet types through the application | Same reason as NG-2 — pet types demonstrate a constrained reference list, and a maintenance UI adds no new pattern |
 | NG-4 | Deleting an owner, a pet, or a visit | Cascading deletion across an aggregate raises questions a reference sample would have to answer at length without illustrating anything the create and update flows do not. Confirmed deliberate 2026-08-08 — [ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) |
-| NG-5 | Changing or cancelling a visit once booked | Booking already demonstrates validation against a date boundary; amendment would add lifecycle state the sample deliberately has none of. Confirmed deliberate 2026-08-08 — [ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) |
+| NG-5 | Cancelling a visit once booked | Booking already demonstrates validation against a date boundary; cancellation would add lifecycle state the sample deliberately has none of. Confirmed deliberate 2026-08-08, narrowed 2027-01-01 — [ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md), [narrowing ADR](adr/2027-01-01-non-goal-visit-cancellation.md) |
 | NG-6 | Assigning a veterinarian to a visit, or any scheduling and availability | Scheduling is a domain of its own. Including it would make the sample about calendars rather than about the stack |
 | NG-7 | Billing, invoicing, and payment | A second bounded context, with money and its own correctness demands, in a sample sized to be read in one sitting |
 | NG-8 | Clinical records beyond a visit's one-line description | The description field demonstrates the association; richer clinical data would add domain depth without adding a pattern |
@@ -100,19 +100,25 @@ Each pet is recorded against exactly one owner, with a name and a birth date. It
 
 ### Visits
 
-<a id="req-vis-001"></a><a id="req-vis-002"></a>
+<a id="req-vis-001"></a><a id="req-vis-002"></a><a id="req-vis-003"></a>
 
-A visit is booked against a particular pet and carries the date it is for and a short description of what it is for `[REQ-VIS-001]`. When booking, the pet's earlier visits are shown alongside, so whoever is booking can see what has already been done `[REQ-VIS-002]`.
+A visit is booked against a particular pet and carries the date it is for and a short description of what it is for `[REQ-VIS-001]`. When booking, the pet's earlier visits are shown alongside, so whoever is booking can see what has already been done `[REQ-VIS-002]`. A booked visit can be corrected: its date and description change on the visit itself, and the pet gains no additional visit `[REQ-VIS-003]`.
 
 **Done when:**
 - `[REQ-VIS-001]` given a pet, when a description and a date later than today are supplied, then the visit is recorded and the booking is confirmed.
 - `[REQ-VIS-001]` given a blank description, when the visit is submitted, then the booking is refused and the description is named.
 - `[REQ-VIS-001]` given a date of today or earlier, when the visit is submitted, then the booking is refused and the date is named.
 - `[REQ-VIS-002]` given a pet with earlier visits, when a new visit is being booked, then those earlier visits are shown with their dates and descriptions.
+- `[REQ-VIS-003]` given a booked visit, when the form to correct it is opened, then it shows that visit's current date and description.
+- `[REQ-VIS-003]` given a booked visit, when a description and a date later than today are supplied, then that visit carries the new values and the owner's record is shown.
+- `[REQ-VIS-003]` given a booked visit, when its date or description is corrected, then no additional visit is recorded for the pet.
+- `[REQ-VIS-003]` given a booked visit, when a blank description is submitted, then the correction is refused and the description is named.
+- `[REQ-VIS-003]` given a booked visit, when a date of today or earlier is submitted, then the correction is refused and the date is named.
 
 **Edge cases:**
 1. Booking a visit for a pet that does not belong to the named owner is refused.
 2. The date offered by default is the earliest date that would be accepted.
+3. Correcting a visit that does not belong to the named pet is refused.
 
 **Design:** [system-design.md#contracts](system-design.md#contracts)
 
@@ -185,3 +191,7 @@ The system opens on a landing page, and every page carries navigation to the own
 - **Is a visit really unrelated to a veterinarian?** Nothing connects the two, which makes the veterinarian directory a standalone page rather than part of the clinical workflow.
 - **Are the seeded pet types and specialties the real lists,** or placeholders?
 - **Does the project hold goals beyond being a reference sample?** G-2 is unfilled.
+- **How is a correction presented when it is refused because the visit does not belong to the named pet?** Taken narrowly meanwhile: refused on the same not-found path as a booking for a pet outside the named owner (Visits edge case 3). Whether the form should name the visit instead is open.
+- **Does a successful correction carry a confirmation message?** Taken narrowly meanwhile: no — the request names only the redirect to the owner's record. Whether it should match booking's confirmation is open.
+- **Does the correction form carry correction-specific wording?** Taken narrowly meanwhile: per the owner's decision the correction form is the booking form unchanged — the same fields, the same submit wording, and the pet's previous visits shown alongside. Whether correction-specific wording matters is open — a follow-up product decision. **Design:** See [system-design.md#contracts](system-design.md#contracts)
+- **Should a booking submission that carries owner details change the owner's record?** Taken narrowly meanwhile: a correction changes only the visit — owner details sent with it are ignored — while a booking submission saves owner details sent alongside the visit's date and description when they are valid owner details; the pet routes behave like booking. Whether booking should ignore them too is open — a hardening decision. **Design:** See [system-design.md#threat-model](system-design.md#threat-model)
diff --git a/docs/system-design.md b/docs/system-design.md
index 06598e0..4ac4dd4 100644
--- a/docs/system-design.md
+++ b/docs/system-design.md
@@ -73,7 +73,7 @@ Page size for owner listing and for vet listing is a local variable in each cont
 
 Each row names a type once and points at the file that owns its signature. `Implements` cites the requirements in `docs/prd.md` that the type serves.
 
-An `Implements` value of `—` marks a contract serving no single requirement. The kinds are the bootstrap entry point, the native-image registrar, the mapped superclasses, and the serialization wrapper. The superclasses carry shared state for every persisted type rather than implementing a behavior.
+An `Implements` value of `—` marks a contract serving no single requirement. The kinds are the bootstrap entry point, the native-image registrar, the mapped superclasses, the serialization wrapper, and the framework wiring a rule reads. The superclasses carry shared state for every persisted type rather than implementing a behavior.
 
 **One requirement has no contract.** `REQ-LANG-002` — no hard-coded user-facing text, and no partly translated language — is a property of the message bundles and templates, not of any type. It is enforced at build time by a test that walks the templates and compares every bundle's keys. The guarantee lives in the test and the resources; nothing in the Contracts table can carry it.
 
@@ -86,15 +86,16 @@ An `Implements` value of `—` marks a contract serving no single requirement. T
 | `BaseEntity` | Mapped superclass giving every persisted type a generated identity and a "not yet persisted" test | `src/main/java/org/springframework/samples/petclinic/model/BaseEntity.java` | — |
 | `NamedEntity` | Mapped superclass adding a validated name to `BaseEntity` | `src/main/java/org/springframework/samples/petclinic/model/NamedEntity.java` | — |
 | `Person` | Mapped superclass adding validated first and last names to `BaseEntity` | `src/main/java/org/springframework/samples/petclinic/model/Person.java` | — |
-| `Owner` | Persisted owner; owns its pets by cascade and is the entry point for adding a visit to one of them | `src/main/java/org/springframework/samples/petclinic/owner/Owner.java` | REQ-OWN-001, REQ-OWN-003, REQ-PET-002, REQ-VIS-001 |
-| `Pet` | Persisted pet; owns its visits by cascade and references its pet type | `src/main/java/org/springframework/samples/petclinic/owner/Pet.java` | REQ-PET-001, REQ-OWN-003, REQ-VIS-002 |
+| `Owner` | Persisted owner; owns its pets by cascade and is the entry point for adding a visit to one of them | `src/main/java/org/springframework/samples/petclinic/owner/Owner.java` | REQ-OWN-001, REQ-OWN-003, REQ-PET-002, REQ-VIS-001, REQ-VIS-003 |
+| `Pet` | Persisted pet; owns its visits by cascade and references its pet type | `src/main/java/org/springframework/samples/petclinic/owner/Pet.java` | REQ-PET-001, REQ-OWN-003, REQ-VIS-002, REQ-VIS-003 |
 | `PetType` | Persisted lookup value classifying a pet | `src/main/java/org/springframework/samples/petclinic/owner/PetType.java` | REQ-PET-001 |
-| `Visit` | Persisted dated record of a pet's visit; defaults its date forward on construction | `src/main/java/org/springframework/samples/petclinic/owner/Visit.java` | REQ-VIS-001 |
-| `OwnerRepository` | Spring Data JPA repository for owners; the sole write path for the owner–pet–visit graph. Supports prefix search by last name with paging | `src/main/java/org/springframework/samples/petclinic/owner/OwnerRepository.java` | REQ-OWN-001, REQ-OWN-002, REQ-OWN-003, REQ-OWN-004, REQ-PET-001, REQ-VIS-001 |
+| `Visit` | Persisted dated record of a pet's visit | `src/main/java/org/springframework/samples/petclinic/owner/Visit.java` | REQ-VIS-001, REQ-VIS-003 |
+| `OwnerRepository` | Spring Data JPA repository for owners; the sole write path for the owner–pet–visit graph. Supports prefix search by last name with paging | `src/main/java/org/springframework/samples/petclinic/owner/OwnerRepository.java` | REQ-OWN-001, REQ-OWN-002, REQ-OWN-003, REQ-OWN-004, REQ-PET-001, REQ-VIS-001, REQ-VIS-003 |
 | `PetTypeRepository` | Spring Data JPA repository for pet types, returning them in name order | `src/main/java/org/springframework/samples/petclinic/owner/PetTypeRepository.java` | REQ-PET-001 |
 | `OwnerController` | Server-rendered owner workflows: create, edit, search with paging, and detail | `src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java` | REQ-OWN-001, REQ-OWN-002, REQ-OWN-003, REQ-OWN-004 |
 | `PetController` | Server-rendered pet workflows nested under an owner: create and edit, including duplicate-name and future-birth-date rejection | `src/main/java/org/springframework/samples/petclinic/owner/PetController.java` | REQ-PET-001, REQ-PET-002, REQ-PET-003, REQ-PET-004 |
-| `VisitController` | Server-rendered visit booking for a pet, rejecting non-future dates | `src/main/java/org/springframework/samples/petclinic/owner/VisitController.java` | REQ-VIS-001, REQ-VIS-002 |
+| `VisitController` | Server-rendered visit workflows for a pet: booking and correction, both rendering the same visit form. Every date the flow reads comes through the injected `Clock`; the correction handler reads the owner from the model without binding it | `src/main/java/org/springframework/samples/petclinic/owner/VisitController.java` | REQ-VIS-001, REQ-VIS-002, REQ-VIS-003 |
+| `VisitValidator` | Spring `Validator` carrying the non-future visit-date rule for visit forms; the current date reaches it through an injected `Clock` | `src/main/java/org/springframework/samples/petclinic/owner/VisitValidator.java` | REQ-VIS-001, REQ-VIS-003 |
 | `PetTypeFormatter` | Spring MVC formatter translating between a pet type and its display name during form binding | `src/main/java/org/springframework/samples/petclinic/owner/PetTypeFormatter.java` | REQ-PET-001 |
 | `PetValidator` | Spring `Validator` enforcing the required-field and name-length rules for pet forms that bean validation does not cover | `src/main/java/org/springframework/samples/petclinic/owner/PetValidator.java` | REQ-PET-001 |
 | `Vet` | Persisted veterinarian; exposes specialties sorted by name | `src/main/java/org/springframework/samples/petclinic/vet/Vet.java` | REQ-VET-001 |
@@ -104,6 +105,7 @@ An `Implements` value of `—` marks a contract serving no single requirement. T
 | `VetController` | Serves the paged HTML vet list and a serialized vet collection from a second route | `src/main/java/org/springframework/samples/petclinic/vet/VetController.java` | REQ-VET-001 |
 | `CacheConfiguration` | Enables caching and declares the veterinarian cache through the JCache API | `src/main/java/org/springframework/samples/petclinic/system/CacheConfiguration.java` | REQ-VET-001 |
 | `WebConfiguration` | Session-scoped locale resolution plus a request-parameter locale switch | `src/main/java/org/springframework/samples/petclinic/system/WebConfiguration.java` | REQ-LANG-001 |
+| `ClockConfiguration` | Provides the `Clock` every date read in the visit flow goes through, so a test passes a fixed date | `src/main/java/org/springframework/samples/petclinic/system/ClockConfiguration.java` | — |
 | `WelcomeController` | Serves the landing page | `src/main/java/org/springframework/samples/petclinic/system/WelcomeController.java` | REQ-SYS-001 |
 | `CrashController` | Deliberately throws on a fixed route to exercise the error page | `src/main/java/org/springframework/samples/petclinic/system/CrashController.java` | REQ-SYS-002 |
 
@@ -123,6 +125,7 @@ Open sessions are not held across view rendering (`spring.jpa.open-in-view` is d
 
 | Data set or path | Realistic size | Growth | Access pattern | Form |
 |------------------|----------------|--------|----------------|------|
+| Owner–pet–visit graph per owner-scoped request (detail, booking, correction) | unrecorded, treated as bounded | grows with one owner's pets and visits | request-private | one `OwnerRepository` lookup with eager associations; the correction scans the pet's visits in memory |
 <!-- One row per collection or path that scales with use: rows, requests per second, payload size. Access pattern: request-private, shared read-mostly, shared read-write. Form: the structure or algorithm chosen. On a hot path it carries its time and space bound with its kind (worst-case, average, amortized). A hand-written one, or a measured claim, links its ADR. -->
 
 - **Hot paths:** <!-- the request or batch paths where latency or throughput is a requirement, with the figure -->
@@ -172,7 +175,7 @@ Before adding a dependency, verify:
 
 > **Provenance: derived from code, partly confirmed.** This section describes the application's observed security posture. It records what is there. The demonstration framing (confirmed 2026-07-31) makes the posture the review baseline — [ADR: Demonstration Framing and the Security Baseline](adr/2026-11-30-demonstration-framing-and-security-baseline.md). No single observation is confirmed as intended.
 
-- **Inputs it processes:** HTTP form submissions and query parameters for owner, pet, and visit workflows. Path variables carrying owner and pet identifiers. A locale-selection request parameter. Environment variables supplying the datasource credentials under the MySQL and PostgreSQL profiles. SQL schema and seed scripts read from the classpath at startup.
+- **Inputs it processes:** HTTP form submissions and query parameters for owner, pet, and visit workflows. Path variables carrying owner, pet, and visit identifiers. A locale-selection request parameter. Environment variables supplying the datasource credentials under the MySQL and PostgreSQL profiles. SQL schema and seed scripts read from the classpath at startup.
 - **Outputs it produces:** server-rendered HTML pages via Thymeleaf; a serialized veterinarian collection on a second veterinarian route; Spring Boot Actuator endpoints.
 - **External services it connects to:** exactly one relational database — embedded H2 by default, or MySQL or PostgreSQL when the matching profile is active. No outbound HTTP calls, no message broker, no third-party API.
 - **Credential handling:** database credentials are read from environment variables in the MySQL and PostgreSQL profile files. Each carries a **committed plaintext fallback default**, used whenever the variable is unset. The same credentials appear in plaintext in `docker-compose.yml`; the Kubernetes database manifest commits its own plaintext pair. The compose file additionally starts MySQL with an empty root password and `MYSQL_ALLOW_EMPTY_PASSWORD` enabled. There is no secret store integration in the application itself; the Kubernetes manifest mounts a binding secret into the container.
@@ -188,7 +191,8 @@ Before adding a dependency, verify:
 |--------|--------------|------------|
 | Unauthenticated data modification | Any HTTP client POSTs to the owner, pet, or visit creation and edit routes | **None observed.** No authentication, authorization, or CSRF protection exists anywhere in the codebase |
 | Sensitive operational disclosure | All actuator endpoints are exposed over HTTP by configuration | **None observed** beyond the source comment restricting the setting to development and testing |
-| Mass assignment / identifier tampering via form binding | Attacker submits an `id` field alongside legitimate form fields | Every controller's data binder explicitly disallows `id` and nested `id` binding; owner edit additionally rejects a form/URL identifier mismatch |
+| Mass assignment / identifier tampering via form binding | Attacker submits an `id` field alongside legitimate form fields | Every controller's data binder explicitly disallows `id` and nested `id` binding; owner edit additionally rejects a form/URL identifier mismatch; the visit correction handler reads the owner from the model without binding it, so no owner field binds on that route |
+| Owner fields bound on the visit booking route | Attacker submits owner fields (first name, address, city) alongside the visit's date and description on the booking POST | Flush-time bean validation only — constraint-passing values persist, verified against the H2 seed row. Pre-existing exposure outside the correction slice; whether a hardening slice follows is open (PRD Open Questions) |
 | SQL injection | User-supplied search text and identifiers reach the database | Data access is exclusively through Spring Data JPA derived queries and one static JPQL query; no string-concatenated SQL exists in production code |
 | Cross-site scripting through rendered user data | Owner, pet, and visit fields are echoed into HTML pages | Thymeleaf escapes expression output by default; the application does not disable it |
 | Duplicate pet name for one owner under concurrent submission | Two simultaneous create requests for the same owner and pet name | A database uniqueness constraint on owner plus pet name in all three vendor schemas, so exactly one write wins on every vendor. A concurrency test asserts this. The controller's conversion of the violation into a field error is vendor-dependent and does not hold under MySQL — see [Known Defects](#known-defects). Integrity is enforced regardless; only the presentation of the refusal differs |
```

</details>

<details>
<summary>Tests added (12)</summary>

- `VisitControllerTests.theBookingShouldBeRefusedWhenThePetDoesNotBelongToTheOwner`
- `VisitControllerTests.theOfferedDefaultDateShouldBeTheEarliestAcceptedWhenBooking`
- `VisitCorrectionTest.theCorrectionFormShouldShowTheVisitCurrentDateAndDescription`
- `VisitCorrectionTest.theCorrectionShouldUpdateTheVisitInPlaceAndReturnToTheOwnerRecord`
- `VisitCorrectionTest.theCorrectionShouldRecordNoAdditionalVisitForThePet`
- `VisitCorrectionTest.theCorrectionShouldNotPersistOwnerFieldsTheFormDoesNotOffer`
- `VisitCorrectionTest.theCorrectionShouldBeRefusedWhenTheDescriptionIsBlank`
- `VisitCorrectionTest.theCorrectionShouldBeRefusedWhenTheDateIsNotInTheFuture`
- `VisitCorrectionTest.theCorrectionShouldBeRefusedWhenTheVisitDoesNotBelongToThePet`
- `WhenYouSubmitAVisitFormTest.theDateShouldBeRefusedWhenItIsNotInTheFuture` (parameterized)
- `WhenYouSubmitAVisitFormTest.theDateShouldBeAcceptedWhenItIsInTheFuture`
- `WhenYouSubmitAVisitFormTest.theDateShouldRaiseNoErrorWhenItIsAbsent`

</details>

Full patch: [r1](../runs/v0.8.2/2027-01-01-visit-edit-vibe-generalist-r1/README.md), section "Change".

</details>

### Tests against the project's testing principles

The fixture's `testing-principles.md` states how its tests are written. The table holds the tests each side added against the rules a pattern can check.

| Rule | Asks for | Team | Generalist |
|---|---|---|---|
| Tests added per run | no target | 8.9 | 8.8 |
| **Test Naming:** names matching `the{Subject}Should{Outcome}` | higher | 79% | 100% |
| **Data naming:** named constants per test | higher | 0.5 | 0.8 |
| **Data naming:** unnamed string values per test | lower | 2.9 | 4.5 |
| **Data-driven tests:** share of parameterized tests | no target | 17% | 24% |
| **Mocking Policy:** mock set-ups per test | lower | 0.6 | 0.3 |
| **Fluent Assertions:** `assertThat` per test | higher | 0.8 | 1.1 |
| **Four-Phase:** phase comments per run | zero | 0.0 | 0.0 |

- **Runs:** feature and bugfix runs on the 4 tasks every side has run. Each task weighs the same, so a side with more reps or a larger task does not count more.
- **Asks for:** the direction the project's rule points in. `no target` marks a figure the rules do not rank. They call the test count a cost, never a score. A data-driven test fits only where one assertion covers a table of inputs.
- **Rates, not totals:** each figure is per test or per run. A figure describes the tests; it grades none of them.
- **Limits:** a name that matches the school can still name an implementation, and a declared constant can still be meaningless. Request paths and view names are not counted as unnamed values; names of model attributes and form fields are.

<details>
<summary>owners-page-param: the same rules for this task alone (Team, Generalist)</summary>

| Rule | Asks for | Team | Generalist |
|---|---|---|---|
| Tests added per run | no target | 2.3 | 1.3 |
| **Test Naming:** names matching `the{Subject}Should{Outcome}` | higher | 43% | 100% |
| **Data naming:** named constants per test | higher | 0.0 | 0.0 |
| **Data naming:** unnamed string values per test | lower | 1.3 | 2.2 |
| **Data-driven tests:** share of parameterized tests | no target | 43% | 75% |
| **Mocking Policy:** mock set-ups per test | lower | 0.9 | 1.0 |
| **Fluent Assertions:** `assertThat` per test | higher | 0.7 | 0.8 |
| **Four-Phase:** phase comments per run | zero | 0.0 | 0.0 |

</details>

<details>
<summary>specialty-directory: the same rules for this task alone (Team, Generalist)</summary>

| Rule | Asks for | Team | Generalist |
|---|---|---|---|
| Tests added per run | no target | 8.3 | 8.7 |
| **Test Naming:** names matching `the{Subject}Should{Outcome}` | higher | 100% | 100% |
| **Data naming:** named constants per test | higher | 1.2 | 1.2 |
| **Data naming:** unnamed string values per test | lower | 1.9 | 6.2 |
| **Data-driven tests:** share of parameterized tests | no target | 0% | 0% |
| **Mocking Policy:** mock set-ups per test | lower | 1.1 | 0.0 |
| **Fluent Assertions:** `assertThat` per test | higher | 0.9 | 2.2 |
| **Four-Phase:** phase comments per run | zero | 0.0 | 0.0 |

</details>

<details>
<summary>vets-specialty-filter: the same rules for this task alone (Team, Generalist)</summary>

| Rule | Asks for | Team | Generalist |
|---|---|---|---|
| Tests added per run | no target | 17.0 | 15.0 |
| **Test Naming:** names matching `the{Subject}Should{Outcome}` | higher | 100% | 100% |
| **Data naming:** named constants per test | higher | 0.4 | 0.6 |
| **Data naming:** unnamed string values per test | lower | 5.9 | 5.2 |
| **Data-driven tests:** share of parameterized tests | no target | 22% | 16% |
| **Mocking Policy:** mock set-ups per test | lower | 0.0 | 0.0 |
| **Fluent Assertions:** `assertThat` per test | higher | 1.3 | 0.7 |
| **Four-Phase:** phase comments per run | zero | 0.0 | 0.0 |

</details>

<details>
<summary>visit-edit: the same rules for this task alone (Team, Generalist)</summary>

| Rule | Asks for | Team | Generalist |
|---|---|---|---|
| Tests added per run | no target | 8.0 | 10.3 |
| **Test Naming:** names matching `the{Subject}Should{Outcome}` | higher | 75% | 100% |
| **Data naming:** named constants per test | higher | 0.5 | 1.3 |
| **Data naming:** unnamed string values per test | lower | 2.6 | 4.4 |
| **Data-driven tests:** share of parameterized tests | no target | 4% | 6% |
| **Mocking Policy:** mock set-ups per test | lower | 0.4 | 0.3 |
| **Fluent Assertions:** `assertThat` per test | higher | 0.4 | 0.9 |
| **Four-Phase:** phase comments per run | zero | 0.0 | 0.0 |

</details>

<details>
<summary>Team: 10 test names outside the naming school</summary>

- `OwnerControllerTests.processFindFormWithPageBelowOneShowsFirstPage (r2, owners-page-param)`
- `OwnerControllerTests.processFindFormWithPageOneOrAboveShowsThatPage (r2, owners-page-param)`
- `OwnerControllerTests.processFindFormWithPageBelowOneShowsTheFirstPage (r3, owners-page-param)`
- `OwnerControllerTests.processFindFormWithPageAboveOneKeepsTheRequestedPage (r3, owners-page-param)`
- `VisitControllerTests.initUpdateVisitForm (r2, visit-edit)`
- `VisitControllerTests.processUpdateVisitFormSuccess (r2, visit-edit)`
- `VisitControllerTests.processUpdateVisitFormHasErrors (r2, visit-edit)`
- `VisitControllerTests.processUpdateVisitFormHasErrorsWhenVisitDateIsNotInFuture (r2, visit-edit)`
- `VisitControllerTests.initUpdateVisitFormWithUnknownVisitIdIsRefused (r2, visit-edit)`
- `VisitControllerTests.initUpdateVisitFormWithAnotherPetsVisitIdIsRefused (r2, visit-edit)`

</details>
