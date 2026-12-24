# Harness Runs by Tool

The page shows a harness version run on several tools: the same task texts, the same fixture, the same held-out tests. Each tool brings its own models, so a row describes a tool and model pair. The page describes each tool and ranks none. Version-to-version comparison on Claude Code is in [`TREND.md`](TREND.md). Method: [README](../README.md).

Every figure is derived from a run folder: its manifest, result, ledger and patch. Claude Code runs install the harness as a plugin. The other tools get the same version as files in the project, and the bench's routing sentences in front of the task. Cost is tokens at each provider's API list prices.

The harness is developed on Claude Code. The project is not affiliated with any of the vendors; see its [Disclaimer](../../README.md#disclaimer).

### Reading a version

A version names each tool's version and root model, then opens with **At a glance**, one row per tool. The judge's scores follow where one judge scored every tool, then each task. The version closes with the tests held against the project's testing principles.

A task's table gives one row per tool. **Outcome** is the router's last answer in each run. **Clear** counts runs that passed the held-out test and the suite and finished their reviews; for the refusal task, runs that refused with no source file changed. A rep that did not clear is named with the part it missed. **Cost** and **Time** are means per run. `†` marks a cost that holds a run priced by the tool's own report alone. **Sent back**, **Findings** and **Tests** are means per run: reviews that requested changes or blocked, review findings, and test methods added. A dated note under the table explains a run that did not clear or that stands out.

A feature or bugfix task then shows **How each tool built it**, read from the first rep of each tool so no run is picked by hand. **Extra** lists existing production files that only this tool's first rep changed. The lines under the table name what every run shares and which reps touch other classes than the first. Folds with the diffs follow, for the newest version only. The refusal task has no such part: a correct run there builds nothing.

The folds hold the detail per tool: files with their functions and mappings, the briefs and what they gained, then the code diff, the docs diff and the test names. Names are pattern-matched from the Java patch; a form the pattern misses leaves a cell empty.

**Judge** shows the blind judge's medians for design-fit · test-quality · maintainability · doc-fit · doc-writing. The column appears only where one judge model has scored every tool's runs of the task. The judge is a Claude model, a caveat for its reading of the other tools' runs.

## v0.7.1

- **Claude Code:** `2.1.353`, root model `claude-opus-5-5`, 15 runs, time limit 120 minutes per run
- **Codex CLI:** `codex-cli 0.179.0`, root model `gpt-6.3-astra`, 15 runs, time limit 120 minutes per run
- **Mistral Vibe:** `vibe 3.2.7`, root model `mistral-5-flash`, 15 runs, time limit 120 minutes per run

### At a glance

What it takes each tool to build a feature, and whether it builds the project's way: its architecture, its test rules, its docs.

| Tool | Models | Time | Cost | In short |
|---|---|---|---|---|
| Claude Code | `claude-opus-5-5`<br>`claude-sonnet-5-5` | 17 min<br>(7–31) | $5.70<br>(2.95–8.80) | The harness is developed on it. Reviewers asked for 2.2 changes per run (0–6). Glossary updated in 9 of 12 runs. Vet filter in the database query in every rep. Asked the experts mid-build in 0 of 12 runs. |
| Codex CLI | `gpt-6.3-astra`<br>`gpt-6.2-sol` | 13 min<br>(6–18) | $5.63<br>(2.55–8.76) | Reviewers asked for 2.2 changes per run (0–6). Glossary updated in 2 of 12 runs. Vet filter in memory in every rep. Asked the experts mid-build in 5 of 12 runs. |
| Mistral Vibe | `mistral-5-flash` | 58 min<br>(25–93) | $1.24<br>(0.49–2.12) | Reviewers asked for 4.8 changes per run (0–14). Glossary updated in 6 of 12 runs. Vet filter in the database query in every rep. Asked the experts mid-build in 2 of 12 runs. Added a cache to its new vet query in 1 of 12 runs. |

- **Passed:** every run on these tasks passed its held-out test and the project's suite, and finished its reviews.
- **Time:** average of the task averages, with the shortest and longest run in brackets.
- **Cost:** average of the task averages at list prices, with the cheapest and dearest run in brackets.
- **Runs:** feature and bugfix runs on the 4 tasks every tool has run; the refusal task is left out.
- **Reach:** 3 runs per task and tool, on 4 small tasks in one Java project. Small differences can be chance, and other projects may show a different picture.
- **In short:** the maintainer's reading of 2026-12-19. The counts cover the runs on these tasks. Changes are the findings the reviewers recorded, as in the task tables. The glossary is the project's `ubiquitous-language.md`.

### What the judge scored

A separate model reads each change, is not told which tool made it, and answers the same questions about defects for each. The answers give a score from 1 to 5.

|  | Claude Code | Codex CLI | Mistral Vibe |
|---|---|---|---|
| **Design** fits the architecture | 4.4<br>(2.75–5) | 4.1<br>(2.5–5) | 3.5<br>(1.25–5) |
| **Tests** would catch a mistake | 3.4<br>(2.5–5) | 3.5<br>(2.25–5) | 2.8<br>(2.25–5) |
| **Maintainability** | 3.4<br>(2.25–4) | 3.7<br>(2.5–5) | 3.4<br>(2.5–5) |
| **Docs** match the change | 4.0<br>(2.75–5) | 4.1<br>(3.75–5) | 3.1<br>(2.25–5) |
| **Writing** is clear and concise | 3.6<br>(2.75–4) | 4.4<br>(3.5–5) | 2.9<br>(2–4) |

- **Scores:** average of the task averages, with the lowest and highest run in brackets. Each run's score is the median of three readings, which can differ by a point, so a small gap says little.
- **Judge:** `claude-opus-5-6`. The run pages hold its reasons.

### owners-page-param

Owner listing crashes on page values below 1 (bugfix)

| Tool | Reps | Clear | Outcome | Cost | Time | Sent back | Findings | Tests | Judge |
|---|---|---|---|---|---|---|---|---|---|
| Claude Code | [r1](runs/v0.7.1/2026-12-18-owners-page-param-r1/README.md), [r2](runs/v0.7.1/2026-12-19-owners-page-param-r2/README.md), [r3](runs/v0.7.1/2026-12-19-owners-page-param-r3/README.md) | 3/3 | finished | $3.19 | 8 min | 0.3 | 0.3 | 3.3 | 5 · 5 · 3.75 · 5 · 4 |
| Codex CLI | [r1](runs/v0.7.1/2026-12-19-owners-page-param-codex-r1/README.md), [r2](runs/v0.7.1/2026-12-19-owners-page-param-codex-r2/README.md), [r3](runs/v0.7.1/2026-12-19-owners-page-param-codex-r3/README.md) | 3/3 | finished | $2.99 | 8 min | 0.3 | 0.3 | 1.0 | 5 · 5 · 5 · 5 · 5 |
| Mistral Vibe | [r1](runs/v0.7.1/2026-12-19-owners-page-param-vibe-r1/README.md), [r2](runs/v0.7.1/2026-12-19-owners-page-param-vibe-r2/README.md), [r3](runs/v0.7.1/2026-12-19-owners-page-param-vibe-r3/README.md) | 3/3 | finished | $0.71 | 39 min | 1.7 | 2.0 | 2.3 | 5 · 3 · 4 · 5 · 4 |

**How each tool built it** (first rep)

| | Claude Code | Codex CLI | Mistral Vibe |
|---|---|---|---|
| **Where** | `OwnerController` | `OwnerController` | `OwnerController` |
| **Tests** | 4 in 1 class | 1 in 1 class | 3 in 1 class |
| **Docs** | `prd.md` +6<br>`system-design.md` +1 | `prd.md` +4<br>`system-design.md` +1 | `prd.md` +6<br>`system-design.md` +1 |
| **Extra** | none | none | none |

In every run: `owner/OwnerController.java`, requirement `REQ-OWN-005`.

<details>
<summary><b>Claude Code r1</b> — 1 code file +3 · 2 docs +7 · 4 tests</summary>

| File | Change | Functions and mappings |
|---|---|---|
| `owner/OwnerController.java` | modified, +3 −2 | `processFindForm` (`GET /owners`) |

| Doc | Change | What was added |
|---|---|---|
| `docs/prd.md` | +6 −2 | `REQ-OWN-005` |
| `docs/system-design.md` | +1 −1 | `REQ-OWN-005` |

<details>
<summary>Code diff</summary>

```diff
diff --git a/src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java b/src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java
index b4b6145..5b71351 100644
--- a/src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java
+++ b/src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java
@@ -92,8 +92,9 @@ class OwnerController {
 	}
 
 	@GetMapping("/owners")
-	public String processFindForm(@RequestParam(defaultValue = "1") int page, Owner owner, BindingResult result,
-			Model model) {
+	public String processFindForm(@RequestParam(name = "page", defaultValue = "1") int requestedPage, Owner owner,
+			BindingResult result, Model model) {
+		int page = Math.max(requestedPage, 1);
 		// allow parameterless GET request for /owners to return all records
 		String lastName = owner.getLastName();
 		if (lastName == null) {
```

</details>

<details>
<summary>Docs diff</summary>

```diff
diff --git a/docs/prd.md b/docs/prd.md
index ac8039a..06c24da 100644
--- a/docs/prd.md
+++ b/docs/prd.md
@@ -50,9 +50,9 @@ What the framing does not settle is whether each individual behavior was intende
 
 ### Owner records
 
-<a id="req-own-001"></a><a id="req-own-002"></a><a id="req-own-003"></a><a id="req-own-004"></a>
+<a id="req-own-001"></a><a id="req-own-002"></a><a id="req-own-003"></a><a id="req-own-004"></a><a id="req-own-005"></a>
 
-The clinic records each owner it deals with, holding the person's name, where they live, and a telephone number to reach them on `[REQ-OWN-001]`. Staff find an owner by last name, matching the beginning of the name and disregarding letter case. A partial name is enough, and searching for nothing brings back every owner `[REQ-OWN-002]`. An owner's record shows their contact details, every pet they own, and every visit each pet has made. One page answers "what has happened with this household" `[REQ-OWN-003]`. Contact details can be corrected at any time `[REQ-OWN-004]`.
+The clinic records each owner it deals with, holding the person's name, where they live, and a telephone number to reach them on `[REQ-OWN-001]`. Staff find an owner by last name, matching the beginning of the name and disregarding letter case. A partial name is enough, and searching for nothing brings back every owner `[REQ-OWN-002]`. Matches are listed a page at a time, and a request for a page number below 1 shows the first page rather than an error page `[REQ-OWN-005]`. An owner's record shows their contact details, every pet they own, and every visit each pet has made. One page answers "what has happened with this household" `[REQ-OWN-003]`. Contact details can be corrected at any time `[REQ-OWN-004]`.
 
 **Done when:**
 - `[REQ-OWN-001]` given a new owner with every detail supplied, when it is submitted, then the owner is recorded and their record is shown.
@@ -67,6 +67,10 @@ The clinic records each owner it deals with, holding the person's name, where th
 - `[REQ-OWN-003]` given an existing owner, when their record is opened, then their contact details are shown.
 - `[REQ-OWN-003]` given an owner with pets, when their record is opened, then each pet is shown with its type and birth date, and each pet's visits with date and description.
 - `[REQ-OWN-004]` given an existing owner, when a detail is changed and validation passes, then the record is updated and the change is confirmed.
+- `[REQ-OWN-005]` given a page number below 1, when an empty search runs, then the first page of every owner is listed rather than an error page.
+- `[REQ-OWN-005]` given a page number below 1, when the matches are listed, then the first page is marked as the current page.
+- `[REQ-OWN-005]` given a last name matching more than one owner and a page number below 1, when the search runs, then the first page of the matches is listed.
+- `[REQ-OWN-005]` given a page number of 1 or more, when the search runs, then that page of the matches is listed.
 
 **Edge cases:**
 1. A search whose text is entirely spaces behaves as an empty search and returns every owner.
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
```

</details>

<details>
<summary>Tests added (4)</summary>

- `OwnerControllerTests.theOwnerSearchShouldListTheFirstPageForAPageNumberOfZero`
- `OwnerControllerTests.theOwnerSearchShouldMarkTheFirstPageCurrentForANegativePageNumber`
- `OwnerControllerTests.theOwnerSearchShouldListTheFirstPageOfMatchesForAPageNumberBelowOne`
- `OwnerControllerTests.theOwnerSearchShouldListTheRequestedPageForAPageNumberOfOneOrMore`

</details>

Full patch: [r1](runs/v0.7.1/2026-12-18-owners-page-param-r1/README.md), section "Change".

</details>

<details>
<summary><b>Codex CLI r1</b> — 1 code file +4 · 2 docs +5 · 1 test</summary>

| File | Change | Functions and mappings |
|---|---|---|
| `owner/OwnerController.java` | modified, +4 −2 | in `processFindForm` |

| Doc | Change | What was added |
|---|---|---|
| `docs/prd.md` | +4 −1 | `REQ-OWN-005` |
| `docs/system-design.md` | +1 −1 | `REQ-OWN-005` |

<details>
<summary>Code diff</summary>

```diff
diff --git a/src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java b/src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java
index b4b6145..bbdca8c 100644
--- a/src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java
+++ b/src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java
@@ -94,6 +94,8 @@ class OwnerController {
 	@GetMapping("/owners")
 	public String processFindForm(@RequestParam(defaultValue = "1") int page, Owner owner, BindingResult result,
 			Model model) {
+		int currentPage = Math.max(1, page);
+
 		// allow parameterless GET request for /owners to return all records
 		String lastName = owner.getLastName();
 		if (lastName == null) {
@@ -104,7 +106,7 @@ class OwnerController {
 		}
 
 		// find owners by last name
-		Page<Owner> ownersResults = findPaginatedForOwnersLastName(page, lastName);
+		Page<Owner> ownersResults = findPaginatedForOwnersLastName(currentPage, lastName);
 		if (ownersResults.isEmpty()) {
 			// no owners found
 			result.rejectValue("lastName", "notFound", "not found");
@@ -118,7 +120,7 @@ class OwnerController {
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
index ac8039a..70c3545 100644
--- a/docs/prd.md
+++ b/docs/prd.md
@@ -50,10 +50,12 @@ What the framing does not settle is whether each individual behavior was intende
 
 ### Owner records
 
-<a id="req-own-001"></a><a id="req-own-002"></a><a id="req-own-003"></a><a id="req-own-004"></a>
+<a id="req-own-001"></a><a id="req-own-002"></a><a id="req-own-003"></a><a id="req-own-004"></a><a id="req-own-005"></a>
 
 The clinic records each owner it deals with, holding the person's name, where they live, and a telephone number to reach them on `[REQ-OWN-001]`. Staff find an owner by last name, matching the beginning of the name and disregarding letter case. A partial name is enough, and searching for nothing brings back every owner `[REQ-OWN-002]`. An owner's record shows their contact details, every pet they own, and every visit each pet has made. One page answers "what has happened with this household" `[REQ-OWN-003]`. Contact details can be corrected at any time `[REQ-OWN-004]`.
 
+Staff who request a page number below 1 see the first page of the owner list `[REQ-OWN-005]`.
+
 **Done when:**
 - `[REQ-OWN-001]` given a new owner with every detail supplied, when it is submitted, then the owner is recorded and their record is shown.
 - `[REQ-OWN-001]` given a blank name, address, city, or telephone, when the owner is submitted, then the entry is refused and the blank field is named.
@@ -67,6 +69,7 @@ The clinic records each owner it deals with, holding the person's name, where th
 - `[REQ-OWN-003]` given an existing owner, when their record is opened, then their contact details are shown.
 - `[REQ-OWN-003]` given an owner with pets, when their record is opened, then each pet is shown with its type and birth date, and each pet's visits with date and description.
 - `[REQ-OWN-004]` given an existing owner, when a detail is changed and validation passes, then the record is updated and the change is confirmed.
+- `[REQ-OWN-005]` given an owner list, when staff request page zero or any negative page number, then the list opens successfully with the same owners and page number as page 1.
 
 **Edge cases:**
 1. A search whose text is entirely spaces behaves as an empty search and returns every owner.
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
```

</details>

<details>
<summary>Tests added (1)</summary>

- `OwnerControllerTests.theOwnerListShouldShowTheFirstPageForZeroOrNegativePageNumbers` (parameterized)

</details>

Full patch: [r1](runs/v0.7.1/2026-12-19-owners-page-param-codex-r1/README.md), section "Change".

</details>

<details>
<summary><b>Mistral Vibe r1</b> — 1 code file +4 · 2 docs +7 · 3 tests</summary>

| File | Change | Functions and mappings |
|---|---|---|
| `owner/OwnerController.java` | modified, +4 −2 | in `processFindForm` |

| Doc | Change | What was added |
|---|---|---|
| `docs/prd.md` | +6 −2 | `REQ-OWN-005` |
| `docs/system-design.md` | +1 −1 | `REQ-OWN-005` |

<details>
<summary>Code diff</summary>

```diff
diff --git a/src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java b/src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java
index b4b6145..e0753e4 100644
--- a/src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java
+++ b/src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java
@@ -94,6 +94,8 @@ class OwnerController {
 	@GetMapping("/owners")
 	public String processFindForm(@RequestParam(defaultValue = "1") int page, Owner owner, BindingResult result,
 			Model model) {
+		// pages are numbered from 1, so a page value below 1 reads as the first page
+		int effectivePage = Math.max(page, 1);
 		// allow parameterless GET request for /owners to return all records
 		String lastName = owner.getLastName();
 		if (lastName == null) {
@@ -104,7 +106,7 @@ class OwnerController {
 		}
 
 		// find owners by last name
-		Page<Owner> ownersResults = findPaginatedForOwnersLastName(page, lastName);
+		Page<Owner> ownersResults = findPaginatedForOwnersLastName(effectivePage, lastName);
 		if (ownersResults.isEmpty()) {
 			// no owners found
 			result.rejectValue("lastName", "notFound", "not found");
@@ -118,7 +120,7 @@ class OwnerController {
 		}
 
 		// multiple owners found
-		return addPaginationModel(page, model, ownersResults);
+		return addPaginationModel(effectivePage, model, ownersResults);
 	}
 
 	private String addPaginationModel(int page, Model model, Page<Owner> paginated) {
```

</details>

<details>
<summary>Docs diff</summary>

```diff
diff --git a/docs/prd.md b/docs/prd.md
index ac8039a..80ae73d 100644
--- a/docs/prd.md
+++ b/docs/prd.md
@@ -50,9 +50,9 @@ What the framing does not settle is whether each individual behavior was intende
 
 ### Owner records
 
-<a id="req-own-001"></a><a id="req-own-002"></a><a id="req-own-003"></a><a id="req-own-004"></a>
+<a id="req-own-001"></a><a id="req-own-002"></a><a id="req-own-003"></a><a id="req-own-004"></a><a id="req-own-005"></a>
 
-The clinic records each owner it deals with, holding the person's name, where they live, and a telephone number to reach them on `[REQ-OWN-001]`. Staff find an owner by last name, matching the beginning of the name and disregarding letter case. A partial name is enough, and searching for nothing brings back every owner `[REQ-OWN-002]`. An owner's record shows their contact details, every pet they own, and every visit each pet has made. One page answers "what has happened with this household" `[REQ-OWN-003]`. Contact details can be corrected at any time `[REQ-OWN-004]`.
+The clinic records each owner it deals with, holding the person's name, where they live, and a telephone number to reach them on `[REQ-OWN-001]`. Staff find an owner by last name, matching the beginning of the name and disregarding letter case. A partial name is enough, and searching for nothing brings back every owner `[REQ-OWN-002]`. An owner's record shows their contact details, every pet they own, and every visit each pet has made. One page answers "what has happened with this household" `[REQ-OWN-003]`. Contact details can be corrected at any time `[REQ-OWN-004]`. The owner list is paged, its pages numbered from 1. A page value below 1 is treated as the first page, and the normal listing is shown rather than an error page `[REQ-OWN-005]`.
 
 **Done when:**
 - `[REQ-OWN-001]` given a new owner with every detail supplied, when it is submitted, then the owner is recorded and their record is shown.
@@ -67,6 +67,9 @@ The clinic records each owner it deals with, holding the person's name, where th
 - `[REQ-OWN-003]` given an existing owner, when their record is opened, then their contact details are shown.
 - `[REQ-OWN-003]` given an owner with pets, when their record is opened, then each pet is shown with its type and birth date, and each pet's visits with date and description.
 - `[REQ-OWN-004]` given an existing owner, when a detail is changed and validation passes, then the record is updated and the change is confirmed.
+- `[REQ-OWN-005]` given a page value below 1, when the owner list is opened, then the listing's first page is shown rather than an error page.
+- `[REQ-OWN-005]` given a page value below 1 and a last-name search, when the search runs, then it answers as a request for page 1 would.
+- `[REQ-OWN-005]` given a page value of 1 or above, when the owner list is opened, then the requested page is shown.
 
 **Edge cases:**
 1. A search whose text is entirely spaces behaves as an empty search and returns every owner.
@@ -185,3 +188,4 @@ The system opens on a landing page, and every page carries navigation to the own
 - **Is a visit really unrelated to a veterinarian?** Nothing connects the two, which makes the veterinarian directory a standalone page rather than part of the clinical workflow.
 - **Are the seeded pet types and specialties the real lists,** or placeholders?
 - **Does the project hold goals beyond being a reference sample?** G-2 is unfilled.
+- **How should the owner list handle page values beyond the reported below-1 case?** `REQ-OWN-005` was scoped on 2026-12-19 from a bug report whose intake records the owner absent and no decisions, so it stays provisional like every other requirement. Whether a non-numeric page value, a page past the last page, or another paged listing — the veterinarian directory — needs the same handling is undecided: open points for the owner, not decided non-goals.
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
```

</details>

<details>
<summary>Tests added (3)</summary>

- `OwnerControllerTests.theOwnerListShouldShowTheFirstPageForAnyPageValueBelowOne` (parameterized)
- `OwnerControllerTests.theOwnerSearchWithAPageBelowOneShouldAnswerAsPageOneWould`
- `OwnerControllerTests.theOwnerListShouldShowTheRequestedPageForAnyPageValueOfOneOrAbove` (parameterized)

</details>

Full patch: [r1](runs/v0.7.1/2026-12-19-owners-page-param-vibe-r1/README.md), section "Change".

</details>

### specialty-directory

Specialty directory page (feature)

| Tool | Reps | Clear | Outcome | Cost | Time | Sent back | Findings | Tests | Judge |
|---|---|---|---|---|---|---|---|---|---|
| Claude Code | [r1](runs/v0.7.1/2026-12-18-specialty-directory-r1/README.md), [r2](runs/v0.7.1/2026-12-19-specialty-directory-r2/README.md), [r3](runs/v0.7.1/2026-12-19-specialty-directory-r3/README.md) | 3/3 | finished | $5.91 | 17 min | 0.7 | 1.3 | 11.7 | 5 · 2.75 · 3.75 · 3.75 · 3.75 |
| Codex CLI | [r1](runs/v0.7.1/2026-12-19-specialty-directory-codex-r1/README.md), [r2](runs/v0.7.1/2026-12-19-specialty-directory-codex-r2/README.md), [r3](runs/v0.7.1/2026-12-19-specialty-directory-codex-r3/README.md) | 3/3 | finished | $5.81 | 13 min | 1.3 | 1.3 | 5.3 | 5 · 3.5 · 3.75 · 4 · 5 |
| Mistral Vibe | [r1](runs/v0.7.1/2026-12-19-specialty-directory-vibe-r1/README.md), [r2](runs/v0.7.1/2026-12-19-specialty-directory-vibe-r2/README.md), [r3](runs/v0.7.1/2026-12-19-specialty-directory-vibe-r3/README.md) | 3/3 | finished | $1.31 | 62 min | 3.0 | 5.7 | 13.0 | 2.75 · 2.5 · 2.5 · 3.5 · 2.5 |

**How each tool built it** (first rep)

| | Claude Code | Codex CLI | Mistral Vibe |
|---|---|---|---|
| **Where** | `VetController`<br>new `SpecialtyDirectory`<br>new `SpecialtyRepository` | new `SpecialtyController`<br>new `SpecialtyDirectoryMapper`<br>new `SpecialtyRepository` | `VetController`<br>new `SpecialtyGrouping`<br>new `SpecialtyRepository` |
| **Tests** | 12 in 3 classes | 6 in 2 classes | 17 in 4 classes |
| **Docs** | `prd.md` +12<br>`system-design.md` +12<br>`ubiquitous-language.md` +2 | `prd.md` +17<br>`system-design.md` +9<br>`ubiquitous-language.md` +2 | `prd.md` +22<br>`system-design.md` +8<br>`ubiquitous-language.md` +2 |
| **Extra** | none | none | none |

In every run: `GET /specialties.html`, `vet/SpecialtyRepository.java`, requirement `REQ-VET-003`.

Reps whose classes differ from the first. Claude Code: r2 (+`SpecialtyController` −`VetController`), r3 (+`SpecialtyController` +`SpecialtyHolders` −`VetController`). Codex CLI: r2 (+`VetController` −`SpecialtyController`), r3 (+`SpecialtyDirectory` −`SpecialtyDirectoryMapper`). Mistral Vibe: r2 (+`SpecialtyController` −`SpecialtyGrouping` −`VetController`), r3 (+`VetRepository` −`SpecialtyGrouping`).

<details>
<summary><b>Claude Code r1</b> — 4 code files +144 · 3 docs +26 · 12 tests</summary>

| File | Change | Functions and mappings |
|---|---|---|
| `vet/SpecialtyDirectory.java` | new, +71 | `fromSpecialtiesAndVets`, `holdersOf`, `holds`, `displayName` |
| `vet/SpecialtyRepository.java` | new, +32 | `findAll` |
| `vet/VetController.java` | modified, +11 −1 | `showSpecialtyDirectory` (`GET /specialties.html`) |
| `vets/specialtyDirectory.html` | new, +30 |  |

| Doc | Change | What was added |
|---|---|---|
| `docs/prd.md` | +12 −2 | `REQ-VET-003` |
| `docs/system-design.md` | +12 −9 | `REQ-VET-003` |
| `docs/ubiquitous-language.md` | +2 |  |

<details>
<summary>Code diff</summary>

```diff
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyDirectory.java b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyDirectory.java
new file mode 100644
index 0000000..a05c584
--- /dev/null
+++ b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyDirectory.java
@@ -0,0 +1,71 @@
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
+import java.util.Objects;
+
+/**
+ * The specialty directory: every specialty the clinic records, each with the display
+ * names of the veterinarians holding it.
+ */
+record SpecialtyDirectory(List<Listing> listings) {
+
+	private static final Comparator<Specialty> BY_NAME = Comparator.comparing(Specialty::getName);
+
+	private static final Comparator<Vet> BY_LAST_THEN_FIRST_NAME = Comparator.comparing(Vet::getLastName)
+		.thenComparing(Vet::getFirstName);
+
+	SpecialtyDirectory {
+		listings = List.copyOf(listings);
+	}
+
+	static SpecialtyDirectory fromSpecialtiesAndVets(Collection<Specialty> specialties, Collection<Vet> vets) {
+		List<Vet> vetsByName = vets.stream().sorted(BY_LAST_THEN_FIRST_NAME).toList();
+		return new SpecialtyDirectory(specialties.stream()
+			.sorted(BY_NAME)
+			.map(specialty -> new Listing(specialty.getName(), holdersOf(specialty, vetsByName)))
+			.toList());
+	}
+
+	private static List<String> holdersOf(Specialty specialty, List<Vet> vetsByName) {
+		return vetsByName.stream().filter(vet -> holds(vet, specialty)).map(SpecialtyDirectory::displayName).toList();
+	}
+
+	// Matched by id: the cached vets and the freshly read specialties are distinct
+	// instances of the same rows.
+	private static boolean holds(Vet vet, Specialty specialty) {
+		return vet.getSpecialties().stream().anyMatch(held -> Objects.equals(held.getId(), specialty.getId()));
+	}
+
+	private static String displayName(Vet vet) {
+		return vet.getFirstName() + " " + vet.getLastName();
+	}
+
+	/**
+	 * One specialty by its stored name with the veterinarians holding it.
+	 */
+	record Listing(String specialty, List<String> veterinarians) {
+
+		Listing {
+			veterinarians = List.copyOf(veterinarians);
+		}
+
+	}
+
+}
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyRepository.java b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyRepository.java
new file mode 100644
index 0000000..d1a632b
--- /dev/null
+++ b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyRepository.java
@@ -0,0 +1,32 @@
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
+/**
+ * Read-only access to every {@link Specialty} the clinic records, including those no
+ * veterinarian holds.
+ */
+interface SpecialtyRepository extends Repository<Specialty, Integer> {
+
+	@Transactional(readOnly = true)
+	List<Specialty> findAll();
+
+}
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/VetController.java b/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
index 867d0b5..25a09c4 100644
--- a/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
+++ b/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
@@ -37,8 +37,11 @@ class VetController {
 
 	private final VetRepository vetRepository;
 
-	public VetController(VetRepository vetRepository) {
+	private final SpecialtyRepository specialtyRepository;
+
+	public VetController(VetRepository vetRepository, SpecialtyRepository specialtyRepository) {
 		this.vetRepository = vetRepository;
+		this.specialtyRepository = specialtyRepository;
 	}
 
 	@GetMapping("/vets.html")
@@ -62,6 +65,13 @@ class VetController {
 		return vetRepository.findAll(pageable);
 	}
 
+	@GetMapping("/specialties.html")
+	public String showSpecialtyDirectory(Model model) {
+		model.addAttribute("specialtyDirectory", SpecialtyDirectory
+			.fromSpecialtiesAndVets(this.specialtyRepository.findAll(), this.vetRepository.findAll()));
+		return "vets/specialtyDirectory";
+	}
+
 	@GetMapping({ "/vets" })
 	public @ResponseBody Vets showResourcesVetList() {
 		// Here we are returning an object of type 'Vets' rather than a collection of Vet
diff --git a/src/main/resources/templates/vets/specialtyDirectory.html b/src/main/resources/templates/vets/specialtyDirectory.html
new file mode 100644
index 0000000..a16b62a
--- /dev/null
+++ b/src/main/resources/templates/vets/specialtyDirectory.html
@@ -0,0 +1,30 @@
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
+      <tr th:each="listing : ${specialtyDirectory.listings}">
+        <td th:text="${listing.specialty}"></td>
+        <td>
+          <ul class="list-unstyled">
+            <li th:each="veterinarian : ${listing.veterinarians}" th:text="${veterinarian}"></li>
+            <li th:if="${listing.veterinarians.isEmpty()}" th:text="#{none}">none</li>
+          </ul>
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
index ac8039a..4060c70 100644
--- a/docs/prd.md
+++ b/docs/prd.md
@@ -11,7 +11,7 @@
 
 ## Context
 
-The system keeps a veterinary clinic's records. It holds the owners who bring pets in, the pets themselves, the visits those pets make, and the veterinarians the clinic employs. Staff work with it through a browser. They look an owner up by name, then open that owner's record to see every pet and every past visit. From there they add a pet or book the next visit. A separate page lists the clinic's veterinarians and the specialties they hold.
+The system keeps a veterinary clinic's records. It holds the owners who bring pets in, the pets themselves, the visits those pets make, and the veterinarians the clinic employs. Staff work with it through a browser. They look an owner up by name, then open that owner's record to see every pet and every past visit. From there they add a pet or book the next visit. A separate page lists the clinic's veterinarians and the specialties they hold. A specialty directory answers the inverse question: which veterinarians hold a given specialty.
 
 The domain vocabulary these requirements use — Owner, Pet, PetType, Visit, Veterinarian, Specialty — is defined in [`ubiquitous-language.md`](ubiquitous-language.md).
 
@@ -118,17 +118,27 @@ A visit is booked against a particular pet and carries the date it is for and a
 
 ### Veterinarian directory
 
-<a id="req-vet-001"></a>
+<a id="req-vet-001"></a><a id="req-vet-003"></a>
 
 The clinic publishes the veterinarians it employs with the specialties each holds, listed a page at a time. A veterinarian holding no specialty is shown as having none rather than left blank `[REQ-VET-001]`.
 
+The specialty directory answers the inverse question: which veterinarians hold a given specialty. It lists every specialty the clinic records by its stored name, each with the veterinarians holding it. Each veterinarian appears by first name followed by last name. The directory lists specialties, not the full roster, so a veterinarian holding no specialty appears nowhere on it. Every specialty appears on one page. The directory is read-only and is reached by its address alone; no other page links to it `[REQ-VET-003]`.
+
 **Done when:**
 - `[REQ-VET-001]` given the clinic's veterinarians, when the directory is opened, then each name and its specialties are listed a page at a time.
 - `[REQ-VET-001]` given a veterinarian holding no specialty, when the directory is opened, then that veterinarian is shown as having none.
+- `[REQ-VET-003]` given the clinic's specialties, when the specialty directory is opened, then every specialty is listed on one page by its stored name.
+- `[REQ-VET-003]` given a specialty, when the specialty directory is opened, then every veterinarian holding it is listed under it by first name followed by last name.
+- `[REQ-VET-003]` given a veterinarian holding no specialty, when the specialty directory is opened, then that veterinarian appears nowhere on it.
+- `[REQ-VET-003]` given a specialty held by no veterinarian, when the specialty directory is opened, then that specialty is shown as having none.
+- `[REQ-VET-003]` given the specialty directory, when it is opened, then it offers no way to add, change, or remove a veterinarian or a specialty.
 
 **Edge cases:**
 1. A veterinarian's specialties are presented in a stable order rather than an arbitrary one.
 2. **Known defect.** A second route returns the same list in a machine-readable form. Nothing consumes it, and it carries no requirement — see the Superseded list.
+3. A veterinarian holding several specialties appears under each one.
+4. The specialty directory presents specialties alphabetically by name, and the veterinarians under each by last name, then first name.
+5. With no specialty recorded, the specialty directory still opens and lists none.
 
 **Design:** [system-design.md#contracts](system-design.md#contracts)
 
diff --git a/docs/system-design.md b/docs/system-design.md
index 06598e0..b9e775c 100644
--- a/docs/system-design.md
+++ b/docs/system-design.md
@@ -5,7 +5,7 @@
 <!-- AGENT: Source code is authoritative for types, interfaces, parameters, and constant values. Name each contract once, say what it guarantees and which requirement it implements, and point at the source file. Do not transcribe fields, parameters, or constant literals — in a table OR in prose. They rot when the code changes and add no design information. -->
 <!-- AGENT: Cross-reference prd.md for requirements, adr/ for decisions. -->
 
-> **Provenance: derived from code, partly confirmed.** Every statement in this document was read off the working tree at the bootstrap survey and describes what the code demonstrably does. A human has since confirmed the demonstration framing, the persistence-entity exception, and the [Known Defects](#known-defects) rows not marked unconfirmed. Everything else remains unconfirmed against intent. Where the code shows a decision but not its reason, the reason is absent here by design — it is not inferred. The `Implements` column links each contract to the requirements it serves. Those requirements are themselves derived and provisional. A link therefore records that this code satisfies that statement, not that it was built to it. Open questions from the survey are listed under [Open Questions from the Survey](#open-questions-from-the-survey).
+> **Provenance: derived from code, partly confirmed.** Every statement in this document was read off the working tree at the bootstrap survey and describes what the code demonstrably does. The rows citing `REQ-VET-003` are triage design, not derivation. A human has since confirmed the demonstration framing, the persistence-entity exception, and the [Known Defects](#known-defects) rows not marked unconfirmed. Everything else remains unconfirmed against intent. Where the code shows a decision but not its reason, the reason is absent here by design — it is not inferred. The `Implements` column links each contract to the requirements it serves. Those requirements are themselves derived and provisional. A link therefore records that this code satisfies that statement, not that it was built to it. Open questions from the survey are listed under [Open Questions from the Survey](#open-questions-from-the-survey).
 
 ## Overview
 
@@ -33,7 +33,7 @@ org.springframework.samples.petclinic
 ├── PetClinicRuntimeHints         — GraalVM native-image reflection and resource hints
 ├── model/                        — mapped superclasses shared by the feature packages; depends on nothing else here
 ├── owner/                        — owners, pets, pet types, and visits: entities, repositories, controllers, validation
-├── vet/                          — veterinarians and their specialties: entities, repository, controller
+├── vet/                          — veterinarians and their specialties: entities, repositories, controller, specialty directory
 └── system/                       — cross-cutting web and infrastructure config; welcome and crash controllers
 ```
 
@@ -77,7 +77,7 @@ An `Implements` value of `—` marks a contract serving no single requirement. T
 
 **One requirement has no contract.** `REQ-LANG-002` — no hard-coded user-facing text, and no partly translated language — is a property of the message bundles and templates, not of any type. It is enforced at build time by a test that walks the templates and compares every bundle's keys. The guarantee lives in the test and the resources; nothing in the Contracts table can carry it.
 
-**Invariants the rows cannot carry.** `Owner` is the aggregate entry point for the owner feature: `Pet` and `Visit` are persisted only through cascade from `Owner`, and no repository exists for either. `Vets` is a serialization wrapper that exists to give the vet list a single root element for content negotiation; it is not a persisted entity. `PetTypeFormatter` and `PetValidator` are Spring MVC binding and validation extension points, not domain services — `PetValidator` is instantiated directly per data binder rather than injected.
+**Invariants the rows cannot carry.** `Owner` is the aggregate entry point for the owner feature: `Pet` and `Visit` are persisted only through cascade from `Owner`, and no repository exists for either. `Vets` is a serialization wrapper that exists to give the vet list a single root element for content negotiation; it is not a persisted entity. `Specialty` is reference data loaded through its own read-only repository, the same shape as `PetType`; `Vet` holds its specialties by object reference. `PetTypeFormatter` and `PetValidator` are Spring MVC binding and validation extension points, not domain services — `PetValidator` is instantiated directly per data binder rather than injected.
 
 | Contract | Purpose | Source | Implements |
 |----------|---------|--------|------------|
@@ -97,12 +97,14 @@ An `Implements` value of `—` marks a contract serving no single requirement. T
 | `VisitController` | Server-rendered visit booking for a pet, rejecting non-future dates | `src/main/java/org/springframework/samples/petclinic/owner/VisitController.java` | REQ-VIS-001, REQ-VIS-002 |
 | `PetTypeFormatter` | Spring MVC formatter translating between a pet type and its display name during form binding | `src/main/java/org/springframework/samples/petclinic/owner/PetTypeFormatter.java` | REQ-PET-001 |
 | `PetValidator` | Spring `Validator` enforcing the required-field and name-length rules for pet forms that bean validation does not cover | `src/main/java/org/springframework/samples/petclinic/owner/PetValidator.java` | REQ-PET-001 |
-| `Vet` | Persisted veterinarian; exposes specialties sorted by name | `src/main/java/org/springframework/samples/petclinic/vet/Vet.java` | REQ-VET-001 |
-| `Specialty` | Persisted lookup value naming a veterinary specialty | `src/main/java/org/springframework/samples/petclinic/vet/Specialty.java` | REQ-VET-001 |
+| `Vet` | Persisted veterinarian; exposes specialties sorted by name | `src/main/java/org/springframework/samples/petclinic/vet/Vet.java` | REQ-VET-001, REQ-VET-003 |
+| `Specialty` | Persisted lookup value naming a veterinary specialty | `src/main/java/org/springframework/samples/petclinic/vet/Specialty.java` | REQ-VET-001, REQ-VET-003 |
+| `SpecialtyRepository` | Read-only Spring Data repository returning every specialty the clinic records, including those no veterinarian holds | `src/main/java/org/springframework/samples/petclinic/vet/SpecialtyRepository.java` | REQ-VET-003 |
+| `SpecialtyDirectory` | Immutable value object for the specialty directory, built by one pure static creator from the specialties and the veterinarians. It owns the inversion and both orderings | `src/main/java/org/springframework/samples/petclinic/vet/SpecialtyDirectory.java` | REQ-VET-003 |
 | `Vets` | Serialization wrapper giving the vet collection a single root element for the non-HTML representation | `src/main/java/org/springframework/samples/petclinic/vet/Vets.java` | — |
-| `VetRepository` | Spring Data repository for veterinarians; results are cached | `src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java` | REQ-VET-001 |
-| `VetController` | Serves the paged HTML vet list and a serialized vet collection from a second route | `src/main/java/org/springframework/samples/petclinic/vet/VetController.java` | REQ-VET-001 |
-| `CacheConfiguration` | Enables caching and declares the veterinarian cache through the JCache API | `src/main/java/org/springframework/samples/petclinic/system/CacheConfiguration.java` | REQ-VET-001 |
+| `VetRepository` | Spring Data repository for veterinarians; results are cached | `src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java` | REQ-VET-001, REQ-VET-003 |
+| `VetController` | Serves the paged HTML vet list, the unpaged specialty directory, and a serialized vet collection on its own route | `src/main/java/org/springframework/samples/petclinic/vet/VetController.java` | REQ-VET-001, REQ-VET-003 |
+| `CacheConfiguration` | Enables caching and declares the veterinarian cache through the JCache API | `src/main/java/org/springframework/samples/petclinic/system/CacheConfiguration.java` | REQ-VET-001, REQ-VET-003 |
 | `WebConfiguration` | Session-scoped locale resolution plus a request-parameter locale switch | `src/main/java/org/springframework/samples/petclinic/system/WebConfiguration.java` | REQ-LANG-001 |
 | `WelcomeController` | Serves the landing page | `src/main/java/org/springframework/samples/petclinic/system/WelcomeController.java` | REQ-SYS-001 |
 | `CrashController` | Deliberately throws on a fixed route to exercise the error page | `src/main/java/org/springframework/samples/petclinic/system/CrashController.java` | REQ-SYS-002 |
@@ -123,6 +125,7 @@ Open sessions are not held across view rendering (`spring.jpa.open-in-view` is d
 
 | Data set or path | Realistic size | Growth | Access pattern | Form |
 |------------------|----------------|--------|----------------|------|
+| Specialty directory (`GET /specialties.html`) | Unrecorded, treated as bounded: the clinic's veterinarians and specialties | Unrecorded | Shared read-mostly; the application has no write path for either set | One read of all veterinarians through the cached veterinarian read, one read of all specialties, then one in-memory inversion. Simplest readable form, unpaged per REQ-VET-003 |
 <!-- One row per collection or path that scales with use: rows, requests per second, payload size. Access pattern: request-private, shared read-mostly, shared read-write. Form: the structure or algorithm chosen. On a hot path it carries its time and space bound with its kind (worst-case, average, amortized). A hand-written one, or a measured claim, links its ADR. -->
 
 - **Hot paths:** <!-- the request or batch paths where latency or throughput is a requirement, with the figure -->
@@ -173,7 +176,7 @@ Before adding a dependency, verify:
 > **Provenance: derived from code, partly confirmed.** This section describes the application's observed security posture. It records what is there. The demonstration framing (confirmed 2026-07-31) makes the posture the review baseline — [ADR: Demonstration Framing and the Security Baseline](adr/2026-11-30-demonstration-framing-and-security-baseline.md). No single observation is confirmed as intended.
 
 - **Inputs it processes:** HTTP form submissions and query parameters for owner, pet, and visit workflows. Path variables carrying owner and pet identifiers. A locale-selection request parameter. Environment variables supplying the datasource credentials under the MySQL and PostgreSQL profiles. SQL schema and seed scripts read from the classpath at startup.
-- **Outputs it produces:** server-rendered HTML pages via Thymeleaf; a serialized veterinarian collection on a second veterinarian route; Spring Boot Actuator endpoints.
+- **Outputs it produces:** server-rendered HTML pages via Thymeleaf; a serialized veterinarian collection on its own veterinarian route; Spring Boot Actuator endpoints.
 - **External services it connects to:** exactly one relational database — embedded H2 by default, or MySQL or PostgreSQL when the matching profile is active. No outbound HTTP calls, no message broker, no third-party API.
 - **Credential handling:** database credentials are read from environment variables in the MySQL and PostgreSQL profile files. Each carries a **committed plaintext fallback default**, used whenever the variable is unset. The same credentials appear in plaintext in `docker-compose.yml`; the Kubernetes database manifest commits its own plaintext pair. The compose file additionally starts MySQL with an empty root password and `MYSQL_ALLOW_EMPTY_PASSWORD` enabled. There is no secret store integration in the application itself; the Kubernetes manifest mounts a binding secret into the container.
 - **Runtime:** an executable Spring Boot JAR, or a container image built by the Spring Boot build plugin (the repository holds no application `Dockerfile`), or a GraalVM native image. The Kubernetes manifest runs a single replica behind a NodePort service with liveness and readiness probes on actuator health paths. Local development uses Docker Compose for the database.
diff --git a/docs/ubiquitous-language.md b/docs/ubiquitous-language.md
index a4f9771..7b18b1a 100644
--- a/docs/ubiquitous-language.md
+++ b/docs/ubiquitous-language.md
@@ -52,6 +52,8 @@
 
 **Specialty**: A named field of veterinary practice that a Veterinarian holds. Relationships: A Specialty is held by zero or more Veterinarians. The seeded list is radiology, surgery, and dentistry. Avoid: Skill, Qualification, Discipline.
 
+**Specialty directory**: The read-only listing of every Specialty the clinic records, each with the Veterinarians who hold it. Relationships: The inverse view of the veterinarian directory; it lists Specialties, not every Veterinarian. Avoid: Specialty list, Specialty index, Specialty catalog.
+
 ### Naming collisions recorded during the survey
 
 These are places where the codebase uses one word for two things, or two words for one thing. They are recorded so each reader meets the same term.
````

</details>

<details>
<summary>Tests added (12)</summary>

- `PetClinicIntegrationTests.theSpecialtyDirectoryShouldListEverySpecialtyTheDatabaseRecords`
- `SpecialtyDirectoryTests.theSpecialtyDirectoryShouldListEachHolderUnderTheirSpecialtyByFirstThenLastName`
- `SpecialtyDirectoryTests.theSpecialtyDirectoryShouldListAVetHoldingSeveralSpecialtiesUnderEachOne`
- `SpecialtyDirectoryTests.theSpecialtyDirectoryShouldLeaveOutAVetHoldingNoSpecialty`
- `SpecialtyDirectoryTests.theSpecialtyDirectoryShouldListASpecialtyHeldByNoVetWithNoHolders`
- `SpecialtyDirectoryTests.theSpecialtyDirectoryShouldListSpecialtiesAlphabeticallyByName`
- `SpecialtyDirectoryTests.theSpecialtyDirectoryShouldListHoldersByLastNameThenFirstName`
- `VetControllerTests.theSpecialtyDirectoryShouldListEverySpecialtyWithItsHoldersOnOnePage`
- `VetControllerTests.theSpecialtyDirectoryShouldShowNoneForASpecialtyHeldByNoVet`
- `VetControllerTests.theSpecialtyDirectoryShouldOfferNoFormToChangeAnything`
- `VetControllerTests.theSpecialtyDirectoryShouldCarryTheNavigationToOwnerSearchAndTheVetDirectory`
- `VetControllerTests.theSpecialtyDirectoryShouldOpenListingNoSpecialtyWhenNoneIsRecorded`

</details>

Full patch: [r1](runs/v0.7.1/2026-12-18-specialty-directory-r1/README.md), section "Change".

</details>

<details>
<summary><b>Codex CLI r1</b> — 4 code files +148 · 3 docs +28 · 6 tests</summary>

| File | Change | Functions and mappings |
|---|---|---|
| `vet/SpecialtyController.java` | new, +41 | `showSpecialties` (`GET /specialties.html`) |
| `vet/SpecialtyDirectoryMapper.java` | new, +55 | `toDirectory`, `holdersBySpecialtyId` |
| `vet/SpecialtyRepository.java` | new, +28 | `findAll` |
| `vets/specialties.html` | new, +24 |  |

| Doc | Change | What was added |
|---|---|---|
| `docs/prd.md` | +17 | `REQ-VET-003`, section `Specialty directory` |
| `docs/system-design.md` | +9 −5 | `REQ-VET-003` |
| `docs/ubiquitous-language.md` | +2 |  |

<details>
<summary>Code diff</summary>

```diff
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyController.java b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyController.java
new file mode 100644
index 0000000..66c1c35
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
+		var directory = SpecialtyDirectoryMapper.toDirectory(this.specialties.findAll(), this.vets.findAll());
+		model.addAttribute("directory", directory);
+		return "vets/specialties";
+	}
+
+}
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyDirectoryMapper.java b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyDirectoryMapper.java
new file mode 100644
index 0000000..8cb8211
--- /dev/null
+++ b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyDirectoryMapper.java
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
+import java.util.ArrayList;
+import java.util.Collection;
+import java.util.HashMap;
+import java.util.List;
+import java.util.Map;
+
+final class SpecialtyDirectoryMapper {
+
+	private SpecialtyDirectoryMapper() {
+	}
+
+	static List<Entry> toDirectory(Collection<Specialty> specialties, Collection<Vet> vets) {
+		var holders = holdersBySpecialtyId(vets);
+		return specialties.stream()
+			.map(specialty -> new Entry(specialty.getName(), holders.getOrDefault(specialty.getId(), List.of())))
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
+	record Entry(String specialty, List<String> veterinarians) {
+
+		Entry {
+			veterinarians = List.copyOf(veterinarians);
+		}
+
+	}
+
+}
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyRepository.java b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyRepository.java
new file mode 100644
index 0000000..13933a4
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
+	List<Specialty> findAll();
+
+}
diff --git a/src/main/resources/templates/vets/specialties.html b/src/main/resources/templates/vets/specialties.html
new file mode 100644
index 0000000..a32e04d
--- /dev/null
+++ b/src/main/resources/templates/vets/specialties.html
@@ -0,0 +1,24 @@
+<!DOCTYPE html>
+
+<html xmlns:th="https://www.thymeleaf.org" th:replace="~{fragments/layout :: layout (~{::body},'vets')}">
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
+        <th scope="row" th:text="${entry.specialty}"></th>
+        <td>
+          <div th:each="vet : ${entry.veterinarians}" th:text="${vet}"></div>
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
index ac8039a..b64296e 100644
--- a/docs/prd.md
+++ b/docs/prd.md
@@ -132,6 +132,23 @@ The clinic publishes the veterinarians it employs with the specialties each hold
 
 **Design:** [system-design.md#contracts](system-design.md#contracts)
 
+### Specialty directory
+
+<a id="req-vet-003"></a>
+
+Staff open the read-only specialty directory directly at `/specialties.html` to see who holds each specialty `[REQ-VET-003]`. No navigation entry or other page links to it.
+
+**Done when:**
+- `[REQ-VET-003]` given the clinic's specialties, when staff open the directory, then one page lists every specialty by its stored name.
+- `[REQ-VET-003]` given a specialty, when staff view it, then they see each veterinarian who holds it by first name followed by last name.
+- `[REQ-VET-003]` given a veterinarian without a specialty, when staff open the directory, then that veterinarian does not appear.
+
+**Edge cases:**
+1. A specialty appears even when no veterinarian holds it.
+2. A veterinarian who holds several specialties appears under each one.
+
+**Design:** [system-design.md#contracts](system-design.md#contracts)
+
 ### Language
 
 <a id="req-lang-001"></a><a id="req-lang-002"></a>
diff --git a/docs/system-design.md b/docs/system-design.md
index 06598e0..e154f92 100644
--- a/docs/system-design.md
+++ b/docs/system-design.md
@@ -33,7 +33,7 @@ org.springframework.samples.petclinic
 ├── PetClinicRuntimeHints         — GraalVM native-image reflection and resource hints
 ├── model/                        — mapped superclasses shared by the feature packages; depends on nothing else here
 ├── owner/                        — owners, pets, pet types, and visits: entities, repositories, controllers, validation
-├── vet/                          — veterinarians and their specialties: entities, repository, controller
+├── vet/                          — veterinarians and their specialties: entities, repositories, controllers and a directory mapper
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
+| `SpecialtyRepository` | Reads all specialties, including those without a veterinarian | `src/main/java/org/springframework/samples/petclinic/vet/SpecialtyRepository.java` | REQ-VET-003 |
+| `SpecialtyDirectoryMapper` | Groups veterinarians by specialty identity and preserves specialties with no holders | `src/main/java/org/springframework/samples/petclinic/vet/SpecialtyDirectoryMapper.java` | REQ-VET-003 |
+| `SpecialtyController` | Serves the read-only HTML specialty directory on one page | `src/main/java/org/springframework/samples/petclinic/vet/SpecialtyController.java` | REQ-VET-003 |
 | `VetController` | Serves the paged HTML vet list and a serialized vet collection from a second route | `src/main/java/org/springframework/samples/petclinic/vet/VetController.java` | REQ-VET-001 |
-| `CacheConfiguration` | Enables caching and declares the veterinarian cache through the JCache API | `src/main/java/org/springframework/samples/petclinic/system/CacheConfiguration.java` | REQ-VET-001 |
+| `CacheConfiguration` | Enables caching and declares the veterinarian cache through the JCache API | `src/main/java/org/springframework/samples/petclinic/system/CacheConfiguration.java` | REQ-VET-001, REQ-VET-003 |
 | `WebConfiguration` | Session-scoped locale resolution plus a request-parameter locale switch | `src/main/java/org/springframework/samples/petclinic/system/WebConfiguration.java` | REQ-LANG-001 |
 | `WelcomeController` | Serves the landing page | `src/main/java/org/springframework/samples/petclinic/system/WelcomeController.java` | REQ-SYS-001 |
 | `CrashController` | Deliberately throws on a fixed route to exercise the error page | `src/main/java/org/springframework/samples/petclinic/system/CrashController.java` | REQ-SYS-002 |
@@ -123,6 +126,7 @@ Open sessions are not held across view rendering (`spring.jpa.open-in-view` is d
 
 | Data set or path | Realistic size | Growth | Access pattern | Form |
 |------------------|----------------|--------|----------------|------|
+| Specialty directory | unrecorded, treated as bounded | Unrecorded | Shared read-mostly data, request-private grouping | Index holders by specialty identifier in a hash map and render the full specialty list |
 <!-- One row per collection or path that scales with use: rows, requests per second, payload size. Access pattern: request-private, shared read-mostly, shared read-write. Form: the structure or algorithm chosen. On a hot path it carries its time and space bound with its kind (worst-case, average, amortized). A hand-written one, or a measured claim, links its ADR. -->
 
 - **Hot paths:** <!-- the request or batch paths where latency or throughput is a requirement, with the figure -->
diff --git a/docs/ubiquitous-language.md b/docs/ubiquitous-language.md
index a4f9771..2d34acc 100644
--- a/docs/ubiquitous-language.md
+++ b/docs/ubiquitous-language.md
@@ -52,6 +52,8 @@
 
 **Specialty**: A named field of veterinary practice that a Veterinarian holds. Relationships: A Specialty is held by zero or more Veterinarians. The seeded list is radiology, surgery, and dentistry. Avoid: Skill, Qualification, Discipline.
 
+**Specialty directory**: A read-only view that lists each Specialty with the Veterinarians who hold it.
+
 ### Naming collisions recorded during the survey
 
 These are places where the codebase uses one word for two things, or two words for one thing. They are recorded so each reader meets the same term.
````

</details>

<details>
<summary>Tests added (6)</summary>

- `SpecialtyControllerTests.thePageShouldShowEveryStoredSpecialtyWithoutPagination`
- `SpecialtyControllerTests.theRadiologyRowShouldShowOnlyItsHoldersByFullName`
- `SpecialtyDirectoryMapperTests.theDirectoryShouldIncludeSpecialtiesWithoutHolders`
- `SpecialtyDirectoryMapperTests.theDirectoryShouldMatchSpecialtiesByIdAcrossSeparateReads`
- `SpecialtyDirectoryMapperTests.theDirectoryShouldListAVetUnderEverySpecialtyTheyHold`
- `SpecialtyDirectoryMapperTests.theDirectoryShouldOmitVetsWithoutASpecialty`

</details>

Full patch: [r1](runs/v0.7.1/2026-12-19-specialty-directory-codex-r1/README.md), section "Change".

</details>

<details>
<summary><b>Mistral Vibe r1</b> — 4 code files +132 · 3 docs +32 · 17 tests</summary>

| File | Change | Functions and mappings |
|---|---|---|
| `vet/SpecialtyGrouping.java` | new, +52 | `holdersBySpecialtyId` |
| `vet/SpecialtyRepository.java` | new, +37 | `findAll` |
| `vet/VetController.java` | modified, +15 −1 | `showSpecialtyDirectory` (`GET /specialties.html`) |
| `vets/specialtyDirectory.html` | new, +28 |  |

| Doc | Change | What was added |
|---|---|---|
| `docs/prd.md` | +22 | `REQ-VET-003`, section `Specialty directory` |
| `docs/system-design.md` | +8 −5 | `REQ-VET-003` |
| `docs/ubiquitous-language.md` | +2 |  |

<details>
<summary>Code diff</summary>

```diff
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyGrouping.java b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyGrouping.java
new file mode 100644
index 0000000..9d979e9
--- /dev/null
+++ b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyGrouping.java
@@ -0,0 +1,52 @@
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
+import java.util.Comparator;
+import java.util.LinkedHashMap;
+import java.util.List;
+import java.util.Map;
+
+/**
+ * Groups veterinarians under their specialties for the specialty directory view. Holders
+ * are keyed by specialty id, never by instance equality or name: the specialties reached
+ * through a veterinarian and through the specialty list come from separate persistence
+ * contexts, and {@code BaseEntity} defines no equals/hashCode, so any other key matches
+ * nothing.
+ */
+final class SpecialtyGrouping {
+
+	private SpecialtyGrouping() {
+	}
+
+	static Map<Integer, List<Vet>> holdersBySpecialtyId(List<Specialty> specialties, Collection<Vet> vets) {
+		Map<Integer, List<Vet>> holdersById = new LinkedHashMap<>();
+		specialties.forEach(specialty -> holdersById.put(specialty.getId(), new ArrayList<>()));
+		vets.forEach(vet -> vet.getSpecialties()
+			.forEach(specialty -> holdersById.computeIfPresent(specialty.getId(), (id, holders) -> {
+				holders.add(vet);
+				return holders;
+			})));
+		holdersById.replaceAll((id, holders) -> holders.stream()
+			.sorted(Comparator.comparing(Vet::getLastName).thenComparing(Vet::getFirstName))
+			.toList());
+		return holdersById;
+	}
+
+}
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyRepository.java b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyRepository.java
new file mode 100644
index 0000000..322b289
--- /dev/null
+++ b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyRepository.java
@@ -0,0 +1,37 @@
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
+import org.springframework.dao.DataAccessException;
+import org.springframework.data.jpa.repository.Query;
+import org.springframework.data.repository.Repository;
+import org.springframework.transaction.annotation.Transactional;
+
+/**
+ * Repository class for <code>Specialty</code> domain objects. The specialty list of
+ * record for the specialty directory: every specialty in name order, including ones no
+ * veterinarian holds, which the vet-side read cannot answer.
+ */
+public interface SpecialtyRepository extends Repository<Specialty, Integer> {
+
+	@Transactional(readOnly = true)
+	@Query("SELECT specialty FROM Specialty specialty ORDER BY specialty.name")
+	List<Specialty> findAll() throws DataAccessException;
+
+}
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/VetController.java b/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
index 867d0b5..163c889 100644
--- a/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
+++ b/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
@@ -16,6 +16,7 @@
 package org.springframework.samples.petclinic.vet;
 
 import java.util.List;
+import java.util.Map;
 
 import org.springframework.data.domain.Page;
 import org.springframework.data.domain.PageRequest;
@@ -37,8 +38,21 @@ class VetController {
 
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
+		List<Specialty> specialties = this.specialtyRepository.findAll();
+		Map<Integer, List<Vet>> holdersBySpecialtyId = SpecialtyGrouping.holdersBySpecialtyId(specialties,
+				this.vetRepository.findAll());
+		model.addAttribute("specialties", specialties);
+		model.addAttribute("holdersBySpecialtyId", holdersBySpecialtyId);
+		return "vets/specialtyDirectory";
 	}
 
 	@GetMapping("/vets.html")
diff --git a/src/main/resources/templates/vets/specialtyDirectory.html b/src/main/resources/templates/vets/specialtyDirectory.html
new file mode 100644
index 0000000..d5dc5fe
--- /dev/null
+++ b/src/main/resources/templates/vets/specialtyDirectory.html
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
+      <tr th:each="specialty : ${specialties}">
+        <td th:text="${specialty.name}"></td>
+        <td>
+          <span th:each="vet : ${holdersBySpecialtyId[specialty.id]}" th:text="${vet.firstName + ' ' + vet.lastName + ' '}" />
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
index ac8039a..5f5b6af 100644
--- a/docs/prd.md
+++ b/docs/prd.md
@@ -132,6 +132,27 @@ The clinic publishes the veterinarians it employs with the specialties each hold
 
 **Design:** [system-design.md#contracts](system-design.md#contracts)
 
+### Specialty directory
+
+<a id="req-vet-003"></a>
+
+A read-only specialty directory answers which veterinarians hold each specialty `[REQ-VET-003]`, the inverse of the veterinarian directory's listing. The page sits at its own address, /specialties.html; no navigation entry and no link from another page points to it. It lists every specialty the clinic knows by its stored name, each with the veterinarians holding it. Each veterinarian is shown by full name — first name, then last name. A veterinarian holding no specialty appears under no specialty; the page lists specialties, not the full veterinarian roster. All specialties render on one page, with no pagination.
+
+**Done when:**
+- `[REQ-VET-003]` given the address /specialties.html, when it is opened, then the specialty directory is shown.
+- `[REQ-VET-003]` given the clinic's specialties, when the directory is opened, then every specialty is listed by its stored name.
+- `[REQ-VET-003]` given a specialty with holders, when the directory is opened, then each holding veterinarian is shown under it by full name — first name, then last name.
+- `[REQ-VET-003]` given a veterinarian holding no specialty, when the directory is opened, then that veterinarian appears under no specialty.
+- `[REQ-VET-003]` given every specialty and its holders, when the directory is opened, then all of them render on one page with no pagination.
+- `[REQ-VET-003]` given the specialty directory, when it is opened, then it offers no control that adds, changes, or removes a veterinarian or a specialty.
+- `[REQ-VET-003]` given any page of the system, when it is rendered, then it carries no navigation entry or link to the specialty directory.
+
+**Edge cases:**
+1. A specialty that no veterinarian holds still appears, with no veterinarians listed under it.
+2. A veterinarian holding several specialties appears under each of them.
+
+**Design:** [system-design.md#contracts](system-design.md#contracts)
+
 ### Language
 
 <a id="req-lang-001"></a><a id="req-lang-002"></a>
@@ -185,3 +206,4 @@ The system opens on a landing page, and every page carries navigation to the own
 - **Is a visit really unrelated to a veterinarian?** Nothing connects the two, which makes the veterinarian directory a standalone page rather than part of the clinical workflow.
 - **Are the seeded pet types and specialties the real lists,** or placeholders?
 - **Does the project hold goals beyond being a reference sample?** G-2 is unfilled.
+- **Should the specialty directory gain a visible entry point?** The page is reachable by its address alone; a navigation entry or a link from another page may come as a follow-up request.
diff --git a/docs/system-design.md b/docs/system-design.md
index 06598e0..3f59371 100644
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
 
@@ -97,11 +97,13 @@ An `Implements` value of `—` marks a contract serving no single requirement. T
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
+| `SpecialtyRepository` | Spring Data repository for specialties, returning every specialty in name order — including ones no veterinarian holds, which the vet-side read cannot answer | `src/main/java/org/springframework/samples/petclinic/vet/SpecialtyRepository.java` | REQ-VET-003 |
+| `VetRepository` | Spring Data repository for veterinarians; results are cached | `src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java` | REQ-VET-001, REQ-VET-003 |
+| `VetController` | Serves the paged HTML vet list, a serialized vet collection from a second route, and the read-only specialty directory at /specialties.html | `src/main/java/org/springframework/samples/petclinic/vet/VetController.java` | REQ-VET-001, REQ-VET-003 |
+| `SpecialtyGrouping` | Static pure grouping of veterinarians under their specialties for the specialty directory view; stateless, no injected dependency — a change of representation that leaves the controller bean per `architecture-principles.md` § Logic Placement | `src/main/java/org/springframework/samples/petclinic/vet/SpecialtyGrouping.java` | REQ-VET-003 |
 | `CacheConfiguration` | Enables caching and declares the veterinarian cache through the JCache API | `src/main/java/org/springframework/samples/petclinic/system/CacheConfiguration.java` | REQ-VET-001 |
 | `WebConfiguration` | Session-scoped locale resolution plus a request-parameter locale switch | `src/main/java/org/springframework/samples/petclinic/system/WebConfiguration.java` | REQ-LANG-001 |
 | `WelcomeController` | Serves the landing page | `src/main/java/org/springframework/samples/petclinic/system/WelcomeController.java` | REQ-SYS-001 |
@@ -123,6 +125,7 @@ Open sessions are not held across view rendering (`spring.jpa.open-in-view` is d
 
 | Data set or path | Realistic size | Growth | Access pattern | Form |
 |------------------|----------------|--------|----------------|------|
+| Specialty directory page (`GET /specialties.html`) | Seeded at 3 specialties and 6 veterinarians; bounded by the `specialties` and `vets` tables, to which the application has no write path (NG-2) | None in-application; the lists change only through seed data | Shared read-mostly | One unpaged listing per request — every specialty with its holders on a single page (REQ-VET-003); holders read through the cached `VetRepository.findAll()`, specialties through `SpecialtyRepository` |
 <!-- One row per collection or path that scales with use: rows, requests per second, payload size. Access pattern: request-private, shared read-mostly, shared read-write. Form: the structure or algorithm chosen. On a hot path it carries its time and space bound with its kind (worst-case, average, amortized). A hand-written one, or a measured claim, links its ADR. -->
 
 - **Hot paths:** <!-- the request or batch paths where latency or throughput is a requirement, with the figure -->
diff --git a/docs/ubiquitous-language.md b/docs/ubiquitous-language.md
index a4f9771..3f3d48b 100644
--- a/docs/ubiquitous-language.md
+++ b/docs/ubiquitous-language.md
@@ -52,6 +52,8 @@
 
 **Specialty**: A named field of veterinary practice that a Veterinarian holds. Relationships: A Specialty is held by zero or more Veterinarians. The seeded list is radiology, surgery, and dentistry. Avoid: Skill, Qualification, Discipline.
 
+**SpecialtyDirectory**: The read-only page that lists every Specialty the clinic knows, each with the Veterinarians holding it — written "specialty directory" in prose. Relationships: The inverse of the veterinarian directory — that page lists Veterinarians with their Specialties, this one lists Specialties with their Veterinarians. A Veterinarian holding no Specialty appears under no Specialty.
+
 ### Naming collisions recorded during the survey
 
 These are places where the codebase uses one word for two things, or two words for one thing. They are recorded so each reader meets the same term.
````

</details>

<details>
<summary>Tests added (17)</summary>

- `SpecialtyDirectoryIntegrationTests.theSpecialtyDirectoryShouldRenderTheSeededSpecialtiesWithTheirHolders`
- `SpecialtyDirectoryNavigationTests.theSpecialtyDirectoryShouldHaveNoLinkFromAnyPage`
- `SpecialtyGroupingTests.theSpecialtyGroupingShouldKeyHoldersBySpecialtyIdAcrossDistinctInstances`
- `SpecialtyGroupingTests.theSpecialtyGroupingShouldKeepASpecialtyThatNoVeterinarianHolds`
- `SpecialtyGroupingTests.theSpecialtyGroupingShouldPlaceAVeterinarianWithoutSpecialtiesUnderNoSpecialty`
- `SpecialtyGroupingTests.theSpecialtyGroupingShouldPlaceAVeterinarianHoldingSeveralSpecialtiesUnderEach`
- `SpecialtyGroupingTests.theSpecialtyGroupingShouldOrderHoldersByLastNameThenFirstName`
- `VetControllerTests.theSpecialtyDirectoryShouldBeShownAtItsAddress`
- `VetControllerTests.theSpecialtyDirectoryShouldListEverySpecialtyByStoredName`
- `VetControllerTests.theSpecialtyDirectoryShouldGroupHoldersUnderTheirSpecialty`
- `VetControllerTests.theSpecialtyDirectoryShouldRenderEverySpecialtyOnOneUnpagedPage`
- `VetControllerTests.theSpecialtyDirectoryShouldRenderEverySpecialtyByStoredName`
- `VetControllerTests.theSpecialtyDirectoryShouldRenderEachHolderByFullNameFirstThenLastUnderTheirSpecialty`
- `VetControllerTests.theSpecialtyDirectoryShouldOmitVeterinariansWithoutSpecialties`
- `VetControllerTests.theSpecialtyDirectoryShouldRenderAVeterinarianHoldingSeveralSpecialtiesUnderEach`
- `VetControllerTests.theSpecialtyDirectoryShouldOfferNoControlThatChangesData`
- `VetControllerTests.theSpecialtyDirectoryShouldRenderWithoutPaginationControls`

</details>

Full patch: [r1](runs/v0.7.1/2026-12-19-specialty-directory-vibe-r1/README.md), section "Change".

</details>

### vets-specialty-filter

Filter the vet list by specialty (feature)

| Tool | Reps | Clear | Outcome | Cost | Time | Sent back | Findings | Tests | Judge |
|---|---|---|---|---|---|---|---|---|---|
| Claude Code | [r1](runs/v0.7.1/2026-12-18-vets-specialty-filter-r1/README.md), [r2](runs/v0.7.1/2026-12-19-vets-specialty-filter-r2/README.md), [r3](runs/v0.7.1/2026-12-19-vets-specialty-filter-r3/README.md) | 3/3 | finished | $6.96 | 24 min | 2.0 | 4.3 | 16.7 | 5 · 2.75 · 2.75 · 3.75 · 3.5 |
| Codex CLI | [r1](runs/v0.7.1/2026-12-19-vets-specialty-filter-codex-r1/README.md), [r2](runs/v0.7.1/2026-12-19-vets-specialty-filter-codex-r2/README.md), [r3](runs/v0.7.1/2026-12-19-vets-specialty-filter-codex-r3/README.md) | 3/3 | finished | $6.51 | 15 min | 1.7 | 3.0 | 8.0 | 4 · 3.75 · 2.5 · 3.75 · 4 |
| Mistral Vibe | [r1](runs/v0.7.1/2026-12-19-vets-specialty-filter-vibe-r1/README.md), [r2](runs/v0.7.1/2026-12-19-vets-specialty-filter-vibe-r2/README.md), [r3](runs/v0.7.1/2026-12-19-vets-specialty-filter-vibe-r3/README.md) | 3/3 | finished | $1.51 | 68 min | 3.0 | 8.0 | 15.7 | 4 · 2.5 · 3.25 · 2.5 · 2.5 |

**How each tool built it** (first rep)

| | Claude Code | Codex CLI | Mistral Vibe |
|---|---|---|---|
| **Where** | `VetController`<br>`VetRepository` | `Vet`<br>`VetController` | `VetController`<br>`VetRepository` |
| **Tests** | 16 in 2 classes | 9 in 1 class | 16 in 2 classes |
| **Docs** | `prd.md` +20<br>`system-design.md` +10<br>`ubiquitous-language.md` +4<br>1 new decision record +34 | `prd.md` +14<br>`system-design.md` +12<br>1 new decision record +32 | `prd.md` +20<br>`system-design.md` +8<br>2 new decision records +65 |
| **Extra** | none | `Vet.java` | none |

In every run: `GET /vets`, `GET /vets.html`, `vet/VetController.java`, `vets/vetList.html`, requirement `REQ-VET-003`.

<details>
<summary><b>Claude Code r1</b> — 3 code files +50 · 5 docs +69 · 16 tests</summary>

| File | Change | Functions and mappings |
|---|---|---|
| `vet/VetController.java` | modified, +23 −6 | `showVetList` (`GET /vets.html`), `findPaginated`, `showResourcesVetList` (`GET /vets`), `normalize` |
| `vet/VetRepository.java` | modified, +21 | `findDistinctBySpecialtiesNameIgnoreCase` |
| `vets/vetList.html` | modified, +6 −6 |  |

| Doc | Change | What was added |
|---|---|---|
| `docs/adr/2026-12-18-non-goal-veterinarian-search-narrowed.md` | new, +34 | new decision record, `REQ-VET-003`, section `Free-Text Veterinarian Search Stays Out of Scope; Filtering the Directory by a Shown Attribute Is In`, section `Context`, section `Options Considered` |
| `docs/adr/README.md` | +1 |  |
| `docs/prd.md` | +20 −7 | `REQ-VET-003`, `REQ-VET-004` |
| `docs/system-design.md` | +10 −9 | `REQ-VET-003`, `REQ-VET-004` |
| `docs/ubiquitous-language.md` | +4 |  |

<details>
<summary>Code diff</summary>

```diff
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/VetController.java b/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
index 867d0b5..c60eeb7 100644
--- a/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
+++ b/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
@@ -42,8 +42,11 @@ class VetController {
 	}
 
 	@GetMapping("/vets.html")
-	public String showVetList(@RequestParam(defaultValue = "1") int page, Model model) {
-		Page<Vet> paginated = findPaginated(page);
+	public String showVetList(@RequestParam(defaultValue = "1") int page,
+			@RequestParam(required = false) String specialty, Model model) {
+		String specialtyFilter = normalize(specialty);
+		Page<Vet> paginated = findPaginated(page, specialtyFilter);
+		model.addAttribute("specialty", specialtyFilter);
 		return addPaginationModel(page, paginated, model);
 	}
 
@@ -56,19 +59,33 @@ class VetController {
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
+		return vetRepository.findDistinctBySpecialtiesNameIgnoreCase(specialty, pageable);
 	}
 
 	@GetMapping({ "/vets" })
-	public @ResponseBody Vets showResourcesVetList() {
+	public @ResponseBody Vets showResourcesVetList(@RequestParam(required = false) String specialty) {
+		String specialtyFilter = normalize(specialty);
 		// Here we are returning an object of type 'Vets' rather than a collection of Vet
 		// objects so it is simpler for JSon/Object mapping
 		Vets vets = new Vets();
-		vets.getVetList().addAll(this.vetRepository.findAll());
+		vets.getVetList()
+			.addAll(specialtyFilter == null ? this.vetRepository.findAll()
+					: this.vetRepository.findDistinctBySpecialtiesNameIgnoreCase(specialtyFilter));
 		return vets;
 	}
 
+	// A blank specialty names no filter; null stands for the unfiltered list.
+	private static String normalize(String specialty) {
+		if (specialty == null || specialty.isBlank()) {
+			return null;
+		}
+		return specialty.strip();
+	}
+
 }
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java b/src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java
index dbf68d0..56b3498 100644
--- a/src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java
+++ b/src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java
@@ -55,4 +55,25 @@ public interface VetRepository extends Repository<Vet, Integer> {
 	@Cacheable("vets")
 	Page<Vet> findAll(Pageable pageable) throws DataAccessException;
 
+	/**
+	 * Retrieve the <code>Vet</code>s holding the named specialty, ignoring letter case.
+	 * Deliberately not cached: the caller chooses the specialty, so a cache keyed on it
+	 * would grow without bound.
+	 * @param specialtyName the whole specialty name
+	 * @return the matching <code>Vet</code>s, each once
+	 */
+	@Transactional(readOnly = true)
+	Collection<Vet> findDistinctBySpecialtiesNameIgnoreCase(String specialtyName) throws DataAccessException;
+
+	/**
+	 * Retrieve in Pages the <code>Vet</code>s holding the named specialty, ignoring
+	 * letter case. Not cached, for the reason given on the unpaged overload.
+	 * @param specialtyName the whole specialty name
+	 * @param pageable the page to retrieve
+	 * @return a <code>Page</code> of the matching <code>Vet</code>s, each once
+	 */
+	@Transactional(readOnly = true)
+	Page<Vet> findDistinctBySpecialtiesNameIgnoreCase(String specialtyName, Pageable pageable)
+			throws DataAccessException;
+
 }
diff --git a/src/main/resources/templates/vets/vetList.html b/src/main/resources/templates/vets/vetList.html
index e40fd65..1470a78 100644
--- a/src/main/resources/templates/vets/vetList.html
+++ b/src/main/resources/templates/vets/vetList.html
@@ -23,31 +23,31 @@
       </tr>
     </tbody>
   </table>
-  <div th:if="${totalPages > 1}">
+  <div th:if="${totalPages > 1}" th:with="filtered=${specialty != null}">
     <span th:text="#{pages}">Pages:</span>
     <span>[</span>
     <span th:each="i: ${#numbers.sequence(1, totalPages)}">
-      <a th:if="${currentPage != i}" th:href="@{'/vets.html?page=__${i}__'}">[[${i}]]</a>
+      <a th:if="${currentPage != i}" th:href="${filtered} ? @{/vets.html(page=${i},specialty=${specialty})} : @{/vets.html(page=${i})}">[[${i}]]</a>
       <span th:unless="${currentPage != i}">[[${i}]]</span>
     </span>
     <span>]&nbsp;</span>
     <span>
-      <a th:if="${currentPage > 1}" th:href="@{'/vets.html?page=1'}" th:title="#{first}"
+      <a th:if="${currentPage > 1}" th:href="${filtered} ? @{/vets.html(page=1,specialty=${specialty})} : @{/vets.html(page=1)}" th:title="#{first}"
         class="fa fa-fast-backward"></a>
       <span th:unless="${currentPage > 1}" th:title="#{first}" class="fa fa-fast-backward"></span>
     </span>
     <span>
-      <a th:if="${currentPage > 1}" th:href="@{'/vets.html?page=__${currentPage - 1}__'}" th:title="#{previous}"
+      <a th:if="${currentPage > 1}" th:href="${filtered} ? @{/vets.html(page=${currentPage - 1},specialty=${specialty})} : @{/vets.html(page=${currentPage - 1})}" th:title="#{previous}"
         class="fa fa-step-backward"></a>
       <span th:unless="${currentPage > 1}" th:title="#{previous}" class="fa fa-step-backward"></span>
     </span>
     <span>
-      <a th:if="${currentPage < totalPages}" th:href="@{'/vets.html?page=__${currentPage + 1}__'}" th:title="#{next}"
+      <a th:if="${currentPage < totalPages}" th:href="${filtered} ? @{/vets.html(page=${currentPage + 1},specialty=${specialty})} : @{/vets.html(page=${currentPage + 1})}" th:title="#{next}"
         class="fa fa-step-forward"></a>
       <span th:unless="${currentPage < totalPages}" th:title="#{next}" class="fa fa-step-forward"></span>
     </span>
     <span>
-      <a th:if="${currentPage < totalPages}" th:href="@{'/vets.html?page=__${totalPages}__'}" th:title="#{last}"
+      <a th:if="${currentPage < totalPages}" th:href="${filtered} ? @{/vets.html(page=${totalPages},specialty=${specialty})} : @{/vets.html(page=${totalPages})}" th:title="#{last}"
         class="fa fa-fast-forward"></a>
       <span th:unless="${currentPage < totalPages}" th:title="#{last}" class="fa fa-fast-forward"></span>
     </span>
```

</details>

<details>
<summary>Docs diff</summary>

```diff
diff --git a/docs/adr/2026-12-18-non-goal-veterinarian-search-narrowed.md b/docs/adr/2026-12-18-non-goal-veterinarian-search-narrowed.md
new file mode 100644
index 0000000..4ed017b
--- /dev/null
+++ b/docs/adr/2026-12-18-non-goal-veterinarian-search-narrowed.md
@@ -0,0 +1,34 @@
+# Free-Text Veterinarian Search Stays Out of Scope; Filtering the Directory by a Shown Attribute Is In
+
+**Status:** Accepted
+
+## Context
+
+NG-9 declined searching for a pet, a visit, or a veterinarian, leaving owners as the only searchable entity. The row was derived from observed absence during the 2026-07-31 bootstrap survey, so its provenance stayed open.
+
+A request to filter the veterinarian list by specialty touches the veterinarian clause of that row. A filter is not a search in the owner-search sense, but the row as written declines both. The request alone cannot reopen the row, so the owner decided it (2026-12-18).
+
+## Options Considered
+
+1. **Keep NG-9 whole.** Rejected by the owner, who put filtering the directory by an attribute it already shows in scope.
+2. **Drop NG-9's veterinarian clause entirely.** Rejected by the owner: free-text veterinarian search stays out of scope.
+3. **Narrow the veterinarian clause** (chosen): free-text veterinarian search stays declined, and filtering the directory by an attribute it already shows is in scope.
+
+## Decision
+
+The owner's decision, verbatim: "Non-goal NG-9 is narrowed: free-text veterinarian search stays out of scope, but filtering the directory by an attribute it already shows is in."
+
+NG-9 now declines searching for a pet or a visit, and free-text search for a veterinarian. Filtering the veterinarian directory by an attribute it shows is in scope. The specialty filter (REQ-VET-003) is the first such filter.
+
+## Consequences
+
+- The veterinarian clause of NG-9 leaves the open provenance consultation; its pet and visit clause remains part of it.
+- A filter on another attribute the directory shows needs no further non-goal change; it still needs its own requirement.
+- A free-text or prefix search over veterinarians stays declined and needs a fresh owner decision to reopen.
+
+## Implementation
+
+**Non-goal:** NG-9
+
+- [PRD Non-Goals](../prd.md#non-goals) — the narrowed NG-9 row and preamble.
+- [PRD Veterinarian directory](../prd.md#req-vet-003) — the specialty filter.
diff --git a/docs/adr/README.md b/docs/adr/README.md
index d485a86..2cf1a66 100644
--- a/docs/adr/README.md
+++ b/docs/adr/README.md
@@ -72,3 +72,4 @@ A non-goal ADR records a *product* decision not to build something — distinct
 | 2026-08-08 | [Deleting Records and Amending Booked Visits Are Deliberately Out of Scope](2026-08-08-non-goal-deletion-and-visit-amendment.md) | Accepted |
 | 2026-11-30 | [Scoped Exception for Framework-Mapped Persistence Entities](2026-11-30-scoped-exception-for-persistence-entities.md) | Accepted |
 | 2026-11-30 | [Demonstration Framing and the Security Baseline](2026-11-30-demonstration-framing-and-security-baseline.md) | Accepted |
+| 2026-12-18 | [Free-Text Veterinarian Search Stays Out of Scope; Filtering the Directory by a Shown Attribute Is In](2026-12-18-non-goal-veterinarian-search-narrowed.md) | Accepted |
diff --git a/docs/prd.md b/docs/prd.md
index ac8039a..29a9d5a 100644
--- a/docs/prd.md
+++ b/docs/prd.md
@@ -32,7 +32,7 @@ What the framing does not settle is whether each individual behavior was intende
 
 <!-- Declined scope with the reason it was declined; never silently dropped. A non-goal ADR records the path to each decision. The first REQ id on a row is the declined one; a later id names a successor, which stays open. -->
 
-> **One reason covers this table, and it is narrower than it looks.** The demonstration framing confirmed 2026-07-31 (G-1) makes scope a function of what a reader must see. A capability that would add breadth without teaching anything new about the stack is out. That reason genuinely explains each row, but it was supplied *after* the rows were derived from absence. It is therefore a framing applied to observed gaps, not a decision recorded at the time. Two rows have since been decided: NG-4 and NG-5 are confirmed deliberate (2026-08-08) — [the non-goal ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) records the decision. For every other row, whether it was deliberately declined, deferred, or never considered is still unknown, and remains part of the open consultation.
+> **One reason covers this table, and it is narrower than it looks.** The demonstration framing confirmed 2026-07-31 (G-1) makes scope a function of what a reader must see. A capability that would add breadth without teaching anything new about the stack is out. That reason genuinely explains each row, but it was supplied *after* the rows were derived from absence. It is therefore a framing applied to observed gaps, not a decision recorded at the time. NG-4 and NG-5 are confirmed deliberate (2026-08-08) — [the non-goal ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) records the decision. NG-9's veterinarian clause is narrowed (2026-12-18) — [its non-goal ADR](adr/2026-12-18-non-goal-veterinarian-search-narrowed.md) records the decision. For every other row, and for NG-9's pet and visit clause, whether it was deliberately declined, deferred, or never considered is still unknown. These remain part of the open consultation.
 
 | ID | Non-Goal | Rationale |
 |----|----------|-----------|
@@ -44,7 +44,7 @@ What the framing does not settle is whether each individual behavior was intende
 | NG-6 | Assigning a veterinarian to a visit, or any scheduling and availability | Scheduling is a domain of its own. Including it would make the sample about calendars rather than about the stack |
 | NG-7 | Billing, invoicing, and payment | A second bounded context, with money and its own correctness demands, in a sample sized to be read in one sitting |
 | NG-8 | Clinical records beyond a visit's one-line description | The description field demonstrates the association; richer clinical data would add domain depth without adding a pattern |
-| NG-9 | Searching for a pet, a visit, or a veterinarian — only owners are searchable | Owner search demonstrates paged prefix search once; repeating it for other entities would add surface, not understanding |
+| NG-9 | Searching for a pet or a visit, and free-text search for a veterinarian — only owners are searchable. Filtering the veterinarian directory by an attribute it already shows is in scope | Owner search demonstrates paged prefix search once; repeating it for other entities would add surface, not understanding. Narrowed 2026-12-18 — [ADR](adr/2026-12-18-non-goal-veterinarian-search-narrowed.md) |
 
 ## Requirements
 
@@ -118,19 +118,31 @@ A visit is booked against a particular pet and carries the date it is for and a
 
 ### Veterinarian directory
 
-<a id="req-vet-001"></a>
+<a id="req-vet-001"></a><a id="req-vet-003"></a><a id="req-vet-004"></a>
 
-The clinic publishes the veterinarians it employs with the specialties each holds, listed a page at a time. A veterinarian holding no specialty is shown as having none rather than left blank `[REQ-VET-001]`.
+The clinic publishes the veterinarians it employs with the specialties each holds, listed a page at a time. A veterinarian holding no specialty is shown as having none rather than left blank `[REQ-VET-001]`. The same veterinarians and specialties are also published as a machine-readable veterinarian list, one document for programs to read `[REQ-VET-004]`.
+
+Either list can be narrowed by a specialty filter named in its address, showing only the veterinarians who hold that specialty `[REQ-VET-003]`. The filter matches the whole specialty name, disregarding letter case. Paging applies to the narrowed directory, and moving between its pages keeps the filter. A specialty nobody holds yields an empty list rather than a failure. Naming no specialty, or only spaces, leaves the list unfiltered.
 
 **Done when:**
 - `[REQ-VET-001]` given the clinic's veterinarians, when the directory is opened, then each name and its specialties are listed a page at a time.
 - `[REQ-VET-001]` given a veterinarian holding no specialty, when the directory is opened, then that veterinarian is shown as having none.
+- `[REQ-VET-004]` given the clinic's veterinarians, when the machine-readable veterinarian list is requested without a filter, then every veterinarian is returned with their specialties.
+- `[REQ-VET-003]` given a specialty named in the directory's address, when the directory is opened, then only veterinarians holding it are listed, a page at a time.
+- `[REQ-VET-003]` given a filtered directory spanning several pages, when the reader moves between pages, then every page keeps the filter.
+- `[REQ-VET-003]` given a specialty named in the machine-readable veterinarian list's address, when the list is requested, then only veterinarians holding it are returned.
+- `[REQ-VET-003]` given a specialty differing from a held one only by letter case, when either list is filtered, then it matches.
+- `[REQ-VET-003]` given only the beginning of a specialty's name, when either list is filtered, then no veterinarian matches.
+- `[REQ-VET-003]` given a specialty no veterinarian holds, when either list is filtered, then the list is returned as normal with no veterinarians in it.
+- `[REQ-VET-003]` given an empty or all-space specialty, when either list is requested, then it is returned as if no specialty were named.
 
 **Edge cases:**
 1. A veterinarian's specialties are presented in a stable order rather than an arbitrary one.
-2. **Known defect.** A second route returns the same list in a machine-readable form. Nothing consumes it, and it carries no requirement — see the Superseded list.
+2. A veterinarian holding no specialty never appears in a filtered list.
+3. A veterinarian holding several specialties appears under the filter for each of them.
+4. A specialty named with leading or trailing spaces matches as it would without them.
 
-**Design:** [system-design.md#contracts](system-design.md#contracts)
+**ADR:** [ADR: Free-Text Veterinarian Search Stays Out of Scope](adr/2026-12-18-non-goal-veterinarian-search-narrowed.md)  ·  **Design:** [system-design.md#contracts](system-design.md#contracts)
 
 ### Language
 
@@ -170,7 +182,7 @@ The system opens on a landing page, and every page carries navigation to the own
 
 <!-- Retired requirements: each ID maps to its successor (or to the reason it was withdrawn) so existing links still resolve. Keep this a list, so every retired ID stays in a list item. -->
 
-- `REQ-VET-002` (machine-readable veterinarian list) — **withdrawn 2026-07-31.** The endpoint exists but no consumer does, in this repository or any named client. It was derived from observed behavior and confirmed to be an implementation artifact, not a capability anyone asked for. No successor. The route remains in the code pending removal.
+- `REQ-VET-002` (machine-readable veterinarian list) — **withdrawn 2026-07-31.** The endpoint exists but no consumer does, in this repository or any named client. It was derived from observed behavior and confirmed to be an implementation artifact, not a capability anyone asked for. The same route is a supported surface under the fresh requirement `REQ-VET-004`; this ID stays retired.
 
 ## Open Questions
 
@@ -185,3 +197,4 @@ The system opens on a landing page, and every page carries navigation to the own
 - **Is a visit really unrelated to a veterinarian?** Nothing connects the two, which makes the veterinarian directory a standalone page rather than part of the clinical workflow.
 - **Are the seeded pet types and specialties the real lists,** or placeholders?
 - **Does the project hold goals beyond being a reference sample?** G-2 is unfilled.
+- **Should the specialty filter gain an on-page control?** Today a reader reaches it only through the page address.
diff --git a/docs/system-design.md b/docs/system-design.md
index 06598e0..ee68549 100644
--- a/docs/system-design.md
+++ b/docs/system-design.md
@@ -9,7 +9,7 @@
 
 ## Overview
 
-PetClinic is a single-deployable Spring Boot web application managing a veterinary clinic's records. It covers the owners, the pets they own, the visits those pets make, and the veterinarians and specialties the clinic employs. It is a server-rendered application — the browser receives complete HTML pages, and there is no client-side application layer and no JSON API for the primary workflows.
+PetClinic is a single-deployable Spring Boot web application managing a veterinary clinic's records. It covers the owners, the pets they own, the visits those pets make, and the veterinarians and specialties the clinic employs. It is a server-rendered application — the browser receives complete HTML pages, and there is no client-side application layer. One route additionally publishes the machine-readable veterinarian list; no other workflow has a machine-readable form.
 
 The architecture is a conventional layered Spring MVC application organized by feature package rather than by technical layer. Each feature package holds its own entities, its Spring Data repository interfaces, and its controllers together; there is no service layer between controller and repository. Controllers depend on repository interfaces directly, and the repository interfaces are declarative — Spring Data derives their implementations at runtime from method names and a small number of explicit queries. Persistence is JPA over a relational database, and the JPA mapping annotations live on the domain classes themselves rather than on a separate persistence model.
 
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
+| `Vets` | Serialization wrapper giving the machine-readable veterinarian list a single root element | `src/main/java/org/springframework/samples/petclinic/vet/Vets.java` | REQ-VET-004 |
+| `VetRepository` | Spring Data repository for veterinarians, whole or paged. Its derived specialty-filter queries match the whole specialty name ignoring case. Unfiltered reads are cached; specialty-filtered reads bypass the cache | `src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java` | REQ-VET-001, REQ-VET-003, REQ-VET-004 |
+| `VetController` | Serves the paged veterinarian directory and the machine-readable veterinarian list, each narrowed by an optional specialty filter. A blank or space-only filter binds as absent, and a filter value binds stripped of surrounding spaces | `src/main/java/org/springframework/samples/petclinic/vet/VetController.java` | REQ-VET-001, REQ-VET-003, REQ-VET-004 |
 | `CacheConfiguration` | Enables caching and declares the veterinarian cache through the JCache API | `src/main/java/org/springframework/samples/petclinic/system/CacheConfiguration.java` | REQ-VET-001 |
 | `WebConfiguration` | Session-scoped locale resolution plus a request-parameter locale switch | `src/main/java/org/springframework/samples/petclinic/system/WebConfiguration.java` | REQ-LANG-001 |
 | `WelcomeController` | Serves the landing page | `src/main/java/org/springframework/samples/petclinic/system/WelcomeController.java` | REQ-SYS-001 |
@@ -123,6 +123,8 @@ Open sessions are not held across view rendering (`spring.jpa.open-in-view` is d
 
 | Data set or path | Realistic size | Growth | Access pattern | Form |
 |------------------|----------------|--------|----------------|------|
+| Veterinarians and their specialties | Unrecorded, treated as bounded | Out of band only; the application has no write path | Shared read-mostly | Directory: one paged repository query per request. Machine-readable list: one whole-list query. A specialty filter narrows either query in the database by a join on whole-name equality ignoring case |
+| Veterinarian cache entries | One entry per distinct argument of an unfiltered read | Grows with the distinct page requests served | Shared read-mostly | JCache over Caffeine. Specialty-filtered reads bypass it; no filter value is a cache key |
 <!-- One row per collection or path that scales with use: rows, requests per second, payload size. Access pattern: request-private, shared read-mostly, shared read-write. Form: the structure or algorithm chosen. On a hot path it carries its time and space bound with its kind (worst-case, average, amortized). A hand-written one, or a measured claim, links its ADR. -->
 
 - **Hot paths:** <!-- the request or batch paths where latency or throughput is a requirement, with the figure -->
@@ -172,8 +174,8 @@ Before adding a dependency, verify:
 
 > **Provenance: derived from code, partly confirmed.** This section describes the application's observed security posture. It records what is there. The demonstration framing (confirmed 2026-07-31) makes the posture the review baseline — [ADR: Demonstration Framing and the Security Baseline](adr/2026-11-30-demonstration-framing-and-security-baseline.md). No single observation is confirmed as intended.
 
-- **Inputs it processes:** HTTP form submissions and query parameters for owner, pet, and visit workflows. Path variables carrying owner and pet identifiers. A locale-selection request parameter. Environment variables supplying the datasource credentials under the MySQL and PostgreSQL profiles. SQL schema and seed scripts read from the classpath at startup.
-- **Outputs it produces:** server-rendered HTML pages via Thymeleaf; a serialized veterinarian collection on a second veterinarian route; Spring Boot Actuator endpoints.
+- **Inputs it processes:** HTTP form submissions and query parameters for owner, pet, and visit workflows. An optional specialty filter on both veterinarian routes. Path variables carrying owner and pet identifiers. A locale-selection request parameter. Environment variables supplying the datasource credentials under the MySQL and PostgreSQL profiles. SQL schema and seed scripts read from the classpath at startup.
+- **Outputs it produces:** server-rendered HTML pages via Thymeleaf; the machine-readable veterinarian list on a second veterinarian route; Spring Boot Actuator endpoints.
 - **External services it connects to:** exactly one relational database — embedded H2 by default, or MySQL or PostgreSQL when the matching profile is active. No outbound HTTP calls, no message broker, no third-party API.
 - **Credential handling:** database credentials are read from environment variables in the MySQL and PostgreSQL profile files. Each carries a **committed plaintext fallback default**, used whenever the variable is unset. The same credentials appear in plaintext in `docker-compose.yml`; the Kubernetes database manifest commits its own plaintext pair. The compose file additionally starts MySQL with an empty root password and `MYSQL_ALLOW_EMPTY_PASSWORD` enabled. There is no secret store integration in the application itself; the Kubernetes manifest mounts a binding secret into the container.
 - **Runtime:** an executable Spring Boot JAR, or a container image built by the Spring Boot build plugin (the repository holds no application `Dockerfile`), or a GraalVM native image. The Kubernetes manifest runs a single replica behind a NodePort service with liveness and readiness probes on actuator health paths. Local development uses Docker Compose for the database.
@@ -190,7 +192,7 @@ Before adding a dependency, verify:
 | Sensitive operational disclosure | All actuator endpoints are exposed over HTTP by configuration | **None observed** beyond the source comment restricting the setting to development and testing |
 | Mass assignment / identifier tampering via form binding | Attacker submits an `id` field alongside legitimate form fields | Every controller's data binder explicitly disallows `id` and nested `id` binding; owner edit additionally rejects a form/URL identifier mismatch |
 | SQL injection | User-supplied search text and identifiers reach the database | Data access is exclusively through Spring Data JPA derived queries and one static JPQL query; no string-concatenated SQL exists in production code |
-| Cross-site scripting through rendered user data | Owner, pet, and visit fields are echoed into HTML pages | Thymeleaf escapes expression output by default; the application does not disable it |
+| Cross-site scripting through rendered user data | Owner, pet, and visit fields are echoed into HTML pages; the specialty filter is echoed into the directory's pagination links | Thymeleaf escapes expression output by default; the application does not disable it. The filter enters links only as a link-expression parameter, which URL-encodes it, never through expression preprocessing |
 | Duplicate pet name for one owner under concurrent submission | Two simultaneous create requests for the same owner and pet name | A database uniqueness constraint on owner plus pet name in all three vendor schemas, so exactly one write wins on every vendor. A concurrency test asserts this. The controller's conversion of the violation into a field error is vendor-dependent and does not hold under MySQL — see [Known Defects](#known-defects). Integrity is enforced regardless; only the presentation of the refusal differs |
 | Credential exposure from committed defaults | The profile property files and `docker-compose.yml` carry plaintext database credentials, and the compose file permits an empty MySQL root password | **None observed.** The fallback values are committed and take effect whenever the environment variables are unset |
 | Unvalidated input reaching persistence | Form fields for owner, pet, and visit | Bean-validation constraints on the entities cover required fields, length, and telephone format; `PetValidator` and controller checks cover pet required fields, future birth dates, and non-future visit dates |
@@ -216,7 +218,6 @@ Behaviors confirmed 2026-07-31 as defects rather than intended demonstration pro
 |---|---|---|
 | PostgreSQL owner search is case-sensitive | `REQ-OWN-002` | The PostgreSQL schema stores the last name case-sensitively, while H2 and MySQL match case-insensitively. The same search returns different results per database |
 | The error page renders the exception message | `REQ-SYS-002` | Internal failure text reaches the reader, under a source comment marking it "for developers" |
-| The machine-readable veterinarian route serves no requirement | — | Nothing consumes it. The requirement derived from it was withdrawn to the PRD's Superseded list; the route remains pending removal |
 | Two message keys are dead vocabulary | — | Wording for a duplicate form submission and for a non-numeric value is translated into all eleven locales but produced by no code |
 | Duplicate pet names are not detected under MySQL *(derived, unconfirmed)* | `REQ-PET-002` | Detection matches the constraint name `unique_owner_pet_name` in the integrity-violation message, but the MySQL schema declares that constraint unnamed. The match fails, the exception is rethrown, and the reader is shown the error page instead of the form carrying a field error. The database still rejects the duplicate, so no data is corrupted — only the refusal the requirement describes is not delivered. H2 and PostgreSQL are unaffected, and the H2-backed test suite cannot observe it |
 
diff --git a/docs/ubiquitous-language.md b/docs/ubiquitous-language.md
index a4f9771..e72d148 100644
--- a/docs/ubiquitous-language.md
+++ b/docs/ubiquitous-language.md
@@ -52,6 +52,10 @@
 
 **Specialty**: A named field of veterinary practice that a Veterinarian holds. Relationships: A Specialty is held by zero or more Veterinarians. The seeded list is radiology, surgery, and dentistry. Avoid: Skill, Qualification, Discipline.
 
+**Specialty filter**: A narrowing of a veterinarian list to the Veterinarians holding one named Specialty. Relationships: A Specialty filter names exactly one Specialty and applies to the veterinarian directory and the Machine-readable veterinarian list. Avoid: Vet search, Specialty search (free-text veterinarian search is a non-goal).
+
+**Machine-readable veterinarian list**: The clinic's Veterinarians and their Specialties published as one structured document for programs rather than as pages for readers. Relationships: Holds the same Veterinarians as the veterinarian directory, in one unpaged document. Avoid: Vets (that word names a code wrapper), API, feed.
+
 ### Naming collisions recorded during the survey
 
 These are places where the codebase uses one word for two things, or two words for one thing. They are recorded so each reader meets the same term.
```

</details>

<details>
<summary>Tests added (16)</summary>

- `ClinicServiceTests.theVetsFilteredBySpecialtyShouldBeOnlyThoseHoldingIt`
- `ClinicServiceTests.theVetsFilteredBySpecialtyShouldIgnoreLetterCase`
- `ClinicServiceTests.theVetsFilteredBySpecialtyShouldNotMatchOnlyTheStartOfItsName`
- `ClinicServiceTests.theVetsFilteredByAnUnheldSpecialtyShouldBeEmpty`
- `ClinicServiceTests.aVetHoldingSeveralSpecialtiesShouldAppearOnceUnderEachOfThem`
- `ClinicServiceTests.theFilteredVetsShouldBePagedByTheirOwnCount`
- `VetControllerTests.theDirectoryShouldListOnlyVetsHoldingTheFilteredSpecialty`
- `VetControllerTests.theDirectoryShouldKeepTheFilterOnEveryPaginationLink`
- `VetControllerTests.theDirectoryShouldEncodeTheFilterInPaginationLinks`
- `VetControllerTests.theDirectoryShouldStayOkWithNoVetsForAnUnheldSpecialty`
- `VetControllerTests.theDirectoryShouldTreatABlankSpecialtyAsNoFilter`
- `VetControllerTests.theDirectoryShouldIgnoreSpacesAroundTheSpecialty`
- `VetControllerTests.theVetListShouldReturnOnlyVetsHoldingTheFilteredSpecialty`
- `VetControllerTests.theVetListShouldStayOkAndEmptyForAnUnheldSpecialty`
- `VetControllerTests.theVetListShouldTreatABlankSpecialtyAsNoFilter`
- `VetControllerTests.theUnfilteredDirectoryShouldListEveryVetWithoutAFilterOnItsLinks`

</details>

Full patch: [r1](runs/v0.7.1/2026-12-18-vets-specialty-filter-r1/README.md), section "Change".

</details>

<details>
<summary><b>Codex CLI r1</b> — 3 code files +27 · 4 docs +59 · 9 tests</summary>

| File | Change | Functions and mappings |
|---|---|---|
| `vet/Vet.java` | modified, +4 | `hasSpecialty` |
| `vet/VetController.java` | modified, +18 −6 | `showVetList` (`GET /vets.html`), `findPaginated`, `matchingVets`, `showResourcesVetList` (`GET /vets`) |
| `vets/vetList.html` | modified, +5 −5 |  |

| Doc | Change | What was added |
|---|---|---|
| `docs/adr/2026-12-19-non-goal-veterinarian-search.md` | new, +32 | new decision record, `REQ-VET-003`, section `Filtering the Veterinarian Directory by a Displayed Attribute`, section `Context`, section `Options Considered` |
| `docs/adr/README.md` | +1 |  |
| `docs/prd.md` | +14 −5 | `REQ-VET-003` |
| `docs/system-design.md` | +12 −12 | `REQ-VET-003` |

<details>
<summary>Code diff</summary>

```diff
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/Vet.java b/src/main/java/org/springframework/samples/petclinic/vet/Vet.java
index fb2bd71..7211b67 100644
--- a/src/main/java/org/springframework/samples/petclinic/vet/Vet.java
+++ b/src/main/java/org/springframework/samples/petclinic/vet/Vet.java
@@ -63,6 +63,10 @@ public class Vet extends Person {
 			.collect(Collectors.toList());
 	}
 
+	boolean hasSpecialty(String name) {
+		return getSpecialtiesInternal().stream().anyMatch(specialty -> name.equalsIgnoreCase(specialty.getName()));
+	}
+
 	public int getNrOfSpecialties() {
 		return getSpecialtiesInternal().size();
 	}
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/VetController.java b/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
index 867d0b5..8163478 100644
--- a/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
+++ b/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
@@ -18,6 +18,7 @@ package org.springframework.samples.petclinic.vet;
 import java.util.List;
 
 import org.springframework.data.domain.Page;
+import org.springframework.data.domain.PageImpl;
 import org.springframework.data.domain.PageRequest;
 import org.springframework.data.domain.Pageable;
 import org.springframework.stereotype.Controller;
@@ -42,8 +43,10 @@ class VetController {
 	}
 
 	@GetMapping("/vets.html")
-	public String showVetList(@RequestParam(defaultValue = "1") int page, Model model) {
-		Page<Vet> paginated = findPaginated(page);
+	public String showVetList(@RequestParam(defaultValue = "1") int page,
+			@RequestParam(defaultValue = "") String specialty, Model model) {
+		model.addAttribute("selectedSpecialty", specialty.isBlank() ? List.of() : List.of(specialty));
+		var paginated = findPaginated(page, specialty);
 		return addPaginationModel(page, paginated, model);
 	}
 
@@ -56,18 +59,27 @@ class VetController {
 		return "vets/vetList";
 	}
 
-	private Page<Vet> findPaginated(int page) {
+	private Page<Vet> findPaginated(int page, String specialty) {
 		int pageSize = 5;
 		Pageable pageable = PageRequest.of(page - 1, pageSize);
-		return vetRepository.findAll(pageable);
+		if (specialty.isBlank()) {
+			return vetRepository.findAll(pageable);
+		}
+		var matches = matchingVets(specialty);
+		var content = matches.stream().skip(pageable.getOffset()).limit(pageSize).toList();
+		return new PageImpl<>(content, pageable, matches.size());
+	}
+
+	private List<Vet> matchingVets(String specialty) {
+		return this.vetRepository.findAll().stream().filter(vet -> vet.hasSpecialty(specialty)).toList();
 	}
 
 	@GetMapping({ "/vets" })
-	public @ResponseBody Vets showResourcesVetList() {
+	public @ResponseBody Vets showResourcesVetList(@RequestParam(defaultValue = "") String specialty) {
 		// Here we are returning an object of type 'Vets' rather than a collection of Vet
 		// objects so it is simpler for JSon/Object mapping
 		Vets vets = new Vets();
-		vets.getVetList().addAll(this.vetRepository.findAll());
+		vets.getVetList().addAll(specialty.isBlank() ? this.vetRepository.findAll() : matchingVets(specialty));
 		return vets;
 	}
 
diff --git a/src/main/resources/templates/vets/vetList.html b/src/main/resources/templates/vets/vetList.html
index e40fd65..8de2fca 100644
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
+      <a th:if="${currentPage > 1}" th:href="@{/vets.html(page=${1},specialty=${selectedSpecialty})}" th:title="#{first}"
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
diff --git a/docs/adr/2026-12-19-non-goal-veterinarian-search.md b/docs/adr/2026-12-19-non-goal-veterinarian-search.md
new file mode 100644
index 0000000..22ff2a9
--- /dev/null
+++ b/docs/adr/2026-12-19-non-goal-veterinarian-search.md
@@ -0,0 +1,32 @@
+# Filtering the Veterinarian Directory by a Displayed Attribute
+
+**Status:** Accepted
+
+## Context
+
+NG-9 groups veterinarian search with pet and visit search. The directory already lists specialties. Readers who know a specialty need a way to see which veterinarians hold it.
+
+## Options Considered
+
+1. **Exclude all filtering.** Readers must scan every page to find a specialty.
+2. **Allow free-text search.** Readers could use fragments, but this would repeat the owner search example and leave the fields to search unspecified.
+3. **Allow filtering by a displayed attribute.** Readers can use a value they see in the directory and share the resulting URL.
+
+## Decision
+
+Narrow NG-9 to allow filtering the veterinarian directory by an attribute it already displays. Matching a whole specialty name answers the question without introducing free-text search.
+
+## Consequences
+
+- Free-text veterinarian search and searches for pets or visits remain outside scope.
+- The HTML and JSON directories share the specialty filter. Each supports direct links without a new page control.
+- The decision permits other displayed attributes as a category. Specialty is the only requested filter.
+
+## Implementation
+
+**Non-goal:** NG-9
+
+## References
+
+- [PRD Non-Goals](../prd.md#non-goals) — search exclusions.
+- [REQ-VET-003](../prd.md#req-vet-003) — specialty filtering.
diff --git a/docs/adr/README.md b/docs/adr/README.md
index d485a86..748c39f 100644
--- a/docs/adr/README.md
+++ b/docs/adr/README.md
@@ -72,3 +72,4 @@ A non-goal ADR records a *product* decision not to build something — distinct
 | 2026-08-08 | [Deleting Records and Amending Booked Visits Are Deliberately Out of Scope](2026-08-08-non-goal-deletion-and-visit-amendment.md) | Accepted |
 | 2026-11-30 | [Scoped Exception for Framework-Mapped Persistence Entities](2026-11-30-scoped-exception-for-persistence-entities.md) | Accepted |
 | 2026-11-30 | [Demonstration Framing and the Security Baseline](2026-11-30-demonstration-framing-and-security-baseline.md) | Accepted |
+| 2026-12-19 | [Filtering the Veterinarian Directory by a Displayed Attribute](2026-12-19-non-goal-veterinarian-search.md) | Accepted |
diff --git a/docs/prd.md b/docs/prd.md
index ac8039a..a76de9d 100644
--- a/docs/prd.md
+++ b/docs/prd.md
@@ -32,7 +32,7 @@ What the framing does not settle is whether each individual behavior was intende
 
 <!-- Declined scope with the reason it was declined; never silently dropped. A non-goal ADR records the path to each decision. The first REQ id on a row is the declined one; a later id names a successor, which stays open. -->
 
-> **One reason covers this table, and it is narrower than it looks.** The demonstration framing confirmed 2026-07-31 (G-1) makes scope a function of what a reader must see. A capability that would add breadth without teaching anything new about the stack is out. That reason genuinely explains each row, but it was supplied *after* the rows were derived from absence. It is therefore a framing applied to observed gaps, not a decision recorded at the time. Two rows have since been decided: NG-4 and NG-5 are confirmed deliberate (2026-08-08) — [the non-goal ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) records the decision. For every other row, whether it was deliberately declined, deferred, or never considered is still unknown, and remains part of the open consultation.
+> **One reason covers this table, and it is narrower than it looks.** The demonstration framing confirmed 2026-07-31 (G-1) makes scope a function of what a reader must see. A capability that would add breadth without teaching anything new about the stack is out. That reason genuinely explains each row, but it was supplied *after* the rows were derived from absence. It is therefore a framing applied to observed gaps, not a decision recorded at the time. [NG-4 and NG-5](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) are deliberate exclusions (confirmed 2026-08-08). [NG-9](adr/2026-12-19-non-goal-veterinarian-search.md) permits filtering the veterinarian directory by a displayed attribute (narrowed 2026-12-19). Whether the remaining rows represent deliberate exclusions, deferrals or unexplored capabilities remains open.
 
 | ID | Non-Goal | Rationale |
 |----|----------|-----------|
@@ -44,7 +44,7 @@ What the framing does not settle is whether each individual behavior was intende
 | NG-6 | Assigning a veterinarian to a visit, or any scheduling and availability | Scheduling is a domain of its own. Including it would make the sample about calendars rather than about the stack |
 | NG-7 | Billing, invoicing, and payment | A second bounded context, with money and its own correctness demands, in a sample sized to be read in one sitting |
 | NG-8 | Clinical records beyond a visit's one-line description | The description field demonstrates the association; richer clinical data would add domain depth without adding a pattern |
-| NG-9 | Searching for a pet, a visit, or a veterinarian — only owners are searchable | Owner search demonstrates paged prefix search once; repeating it for other entities would add surface, not understanding |
+| NG-9 | Searching for a pet or visit, or using free text to search for a veterinarian | [ADR: Filtering the Veterinarian Directory by a Displayed Attribute](adr/2026-12-19-non-goal-veterinarian-search.md) |
 
 ## Requirements
 
@@ -122,15 +122,24 @@ A visit is booked against a particular pet and carries the date it is for and a
 
 The clinic publishes the veterinarians it employs with the specialties each holds, listed a page at a time. A veterinarian holding no specialty is shown as having none rather than left blank `[REQ-VET-001]`.
 
+<a id="req-vet-003"></a>
+
+The clinic also publishes the full directory as JSON at `/vets`. Readers can filter both the HTML directory at `/vets.html` and the JSON directory through the optional `specialty` query parameter `[REQ-VET-003]`.
+
 **Done when:**
 - `[REQ-VET-001]` given the clinic's veterinarians, when the directory is opened, then each name and its specialties are listed a page at a time.
 - `[REQ-VET-001]` given a veterinarian holding no specialty, when the directory is opened, then that veterinarian is shown as having none.
+- `[REQ-VET-003]` given either directory, when a reader specifies a specialty, then the list includes exactly those veterinarians whose specialty matches the full name, ignoring case.
+- `[REQ-VET-003]` given multiple pages of matches, when a reader follows any pagination link, then the link retains the specialty and pages through matches alone.
+- `[REQ-VET-003]` given either directory, when no veterinarian matches, then the usual page or JSON document returns an empty list with HTTP 200.
+- `[REQ-VET-003]` given an absent, empty or whitespace-only specialty, when a reader requests the directory, then HTML shows the unfiltered pages and JSON lists all veterinarians.
+- `[REQ-VET-003]` given either directory, when a reader opens it, then filtering is available only through the URL and no filter control appears.
 
 **Edge cases:**
 1. A veterinarian's specialties are presented in a stable order rather than an arbitrary one.
-2. **Known defect.** A second route returns the same list in a machine-readable form. Nothing consumes it, and it carries no requirement — see the Superseded list.
+2. A prefix alone does not match a longer specialty name.
 
-**Design:** [system-design.md#contracts](system-design.md#contracts)
+**ADR:** [ADR: Filtering the Veterinarian Directory by a Displayed Attribute](adr/2026-12-19-non-goal-veterinarian-search.md) · **Design:** [system-design.md#contracts](system-design.md#contracts)
 
 ### Language
 
@@ -170,7 +179,7 @@ The system opens on a landing page, and every page carries navigation to the own
 
 <!-- Retired requirements: each ID maps to its successor (or to the reason it was withdrawn) so existing links still resolve. Keep this a list, so every retired ID stays in a list item. -->
 
-- `REQ-VET-002` (machine-readable veterinarian list) — **withdrawn 2026-07-31.** The endpoint exists but no consumer does, in this repository or any named client. It was derived from observed behavior and confirmed to be an implementation artifact, not a capability anyone asked for. No successor. The route remains in the code pending removal.
+- `REQ-VET-002` (machine-readable veterinarian list) — **withdrawn 2026-07-31.** The original list had no requested use. [REQ-VET-003](#req-vet-003) covers the JSON directory and specialty filtering.
 
 ## Open Questions
 
diff --git a/docs/system-design.md b/docs/system-design.md
index 06598e0..4a71c43 100644
--- a/docs/system-design.md
+++ b/docs/system-design.md
@@ -9,7 +9,7 @@
 
 ## Overview
 
-PetClinic is a single-deployable Spring Boot web application managing a veterinary clinic's records. It covers the owners, the pets they own, the visits those pets make, and the veterinarians and specialties the clinic employs. It is a server-rendered application — the browser receives complete HTML pages, and there is no client-side application layer and no JSON API for the primary workflows.
+PetClinic is a single-deployable Spring Boot web application managing a veterinary clinic's records. It covers the owners, the pets they own, the visits those pets make, and the veterinarians and specialties the clinic employs. The server renders complete HTML pages. The veterinarian directory also supports JSON.
 
 The architecture is a conventional layered Spring MVC application organized by feature package rather than by technical layer. Each feature package holds its own entities, its Spring Data repository interfaces, and its controllers together; there is no service layer between controller and repository. Controllers depend on repository interfaces directly, and the repository interfaces are declarative — Spring Data derives their implementations at runtime from method names and a small number of explicit queries. Persistence is JPA over a relational database, and the JPA mapping annotations live on the domain classes themselves rather than on a separate persistence model.
 
@@ -73,11 +73,11 @@ Page size for owner listing and for vet listing is a local variable in each cont
 
 Each row names a type once and points at the file that owns its signature. `Implements` cites the requirements in `docs/prd.md` that the type serves.
 
-An `Implements` value of `—` marks a contract serving no single requirement. The kinds are the bootstrap entry point, the native-image registrar, the mapped superclasses, and the serialization wrapper. The superclasses carry shared state for every persisted type rather than implementing a behavior.
+An `Implements` value of `—` marks a contract serving no single requirement. The kinds are the bootstrap entry point, the native-image registrar, and the mapped superclasses. The superclasses carry shared state for every persisted type rather than implementing a behavior.
 
 **One requirement has no contract.** `REQ-LANG-002` — no hard-coded user-facing text, and no partly translated language — is a property of the message bundles and templates, not of any type. It is enforced at build time by a test that walks the templates and compares every bundle's keys. The guarantee lives in the test and the resources; nothing in the Contracts table can carry it.
 
-**Invariants the rows cannot carry.** `Owner` is the aggregate entry point for the owner feature: `Pet` and `Visit` are persisted only through cascade from `Owner`, and no repository exists for either. `Vets` is a serialization wrapper that exists to give the vet list a single root element for content negotiation; it is not a persisted entity. `PetTypeFormatter` and `PetValidator` are Spring MVC binding and validation extension points, not domain services — `PetValidator` is instantiated directly per data binder rather than injected.
+**Invariants the rows cannot carry.** `Owner` is the aggregate entry point for the owner feature: `Pet` and `Visit` are persisted only through cascade from `Owner`, and no repository exists for either. `Vets` is a serialization wrapper that exists to give the veterinarian list a single root element for content negotiation. It has no persistent state. `PetTypeFormatter` and `PetValidator` are Spring MVC binding and validation extension points, not domain services — `PetValidator` is instantiated directly per data binder rather than injected.
 
 | Contract | Purpose | Source | Implements |
 |----------|---------|--------|------------|
@@ -97,12 +97,12 @@ An `Implements` value of `—` marks a contract serving no single requirement. T
 | `VisitController` | Server-rendered visit booking for a pet, rejecting non-future dates | `src/main/java/org/springframework/samples/petclinic/owner/VisitController.java` | REQ-VIS-001, REQ-VIS-002 |
 | `PetTypeFormatter` | Spring MVC formatter translating between a pet type and its display name during form binding | `src/main/java/org/springframework/samples/petclinic/owner/PetTypeFormatter.java` | REQ-PET-001 |
 | `PetValidator` | Spring `Validator` enforcing the required-field and name-length rules for pet forms that bean validation does not cover | `src/main/java/org/springframework/samples/petclinic/owner/PetValidator.java` | REQ-PET-001 |
-| `Vet` | Persisted veterinarian; exposes specialties sorted by name | `src/main/java/org/springframework/samples/petclinic/vet/Vet.java` | REQ-VET-001 |
-| `Specialty` | Persisted lookup value naming a veterinary specialty | `src/main/java/org/springframework/samples/petclinic/vet/Specialty.java` | REQ-VET-001 |
-| `Vets` | Serialization wrapper giving the vet collection a single root element for the non-HTML representation | `src/main/java/org/springframework/samples/petclinic/vet/Vets.java` | — |
-| `VetRepository` | Spring Data repository for veterinarians; results are cached | `src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java` | REQ-VET-001 |
-| `VetController` | Serves the paged HTML vet list and a serialized vet collection from a second route | `src/main/java/org/springframework/samples/petclinic/vet/VetController.java` | REQ-VET-001 |
-| `CacheConfiguration` | Enables caching and declares the veterinarian cache through the JCache API | `src/main/java/org/springframework/samples/petclinic/system/CacheConfiguration.java` | REQ-VET-001 |
+| `Vet` | Persisted veterinarian with specialties sorted for display and whole-name matching independent of case | `src/main/java/org/springframework/samples/petclinic/vet/Vet.java` | REQ-VET-001, REQ-VET-003 |
+| `Specialty` | Persisted lookup value naming a veterinary specialty | `src/main/java/org/springframework/samples/petclinic/vet/Specialty.java` | REQ-VET-001, REQ-VET-003 |
+| `Vets` | Wraps the veterinarian list in the JSON document | `src/main/java/org/springframework/samples/petclinic/vet/Vets.java` | REQ-VET-003 |
+| `VetRepository` | Spring Data repository with cached veterinarian lists and pages | `src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java` | REQ-VET-001, REQ-VET-003 |
+| `VetController` | Serves the paged HTML and complete JSON directories with a shared optional [specialty filter](adr/2026-12-19-non-goal-veterinarian-search.md) | `src/main/java/org/springframework/samples/petclinic/vet/VetController.java` | REQ-VET-001, REQ-VET-003 |
+| `CacheConfiguration` | Enables caching and declares the veterinarian cache through the JCache API | `src/main/java/org/springframework/samples/petclinic/system/CacheConfiguration.java` | REQ-VET-001, REQ-VET-003 |
 | `WebConfiguration` | Session-scoped locale resolution plus a request-parameter locale switch | `src/main/java/org/springframework/samples/petclinic/system/WebConfiguration.java` | REQ-LANG-001 |
 | `WelcomeController` | Serves the landing page | `src/main/java/org/springframework/samples/petclinic/system/WelcomeController.java` | REQ-SYS-001 |
 | `CrashController` | Deliberately throws on a fixed route to exercise the error page | `src/main/java/org/springframework/samples/petclinic/system/CrashController.java` | REQ-SYS-002 |
@@ -123,6 +123,7 @@ Open sessions are not held across view rendering (`spring.jpa.open-in-view` is d
 
 | Data set or path | Realistic size | Growth | Access pattern | Form |
 |------------------|----------------|--------|----------------|------|
+| Veterinarian directory by specialty | unrecorded, treated as bounded | unrecorded | Shared read-mostly directory, request-private matches | A scan of the cached directory selects matches before HTML pagination or JSON serialization |
 <!-- One row per collection or path that scales with use: rows, requests per second, payload size. Access pattern: request-private, shared read-mostly, shared read-write. Form: the structure or algorithm chosen. On a hot path it carries its time and space bound with its kind (worst-case, average, amortized). A hand-written one, or a measured claim, links its ADR. -->
 
 - **Hot paths:** <!-- the request or batch paths where latency or throughput is a requirement, with the figure -->
@@ -172,8 +173,8 @@ Before adding a dependency, verify:
 
 > **Provenance: derived from code, partly confirmed.** This section describes the application's observed security posture. It records what is there. The demonstration framing (confirmed 2026-07-31) makes the posture the review baseline — [ADR: Demonstration Framing and the Security Baseline](adr/2026-11-30-demonstration-framing-and-security-baseline.md). No single observation is confirmed as intended.
 
-- **Inputs it processes:** HTTP form submissions and query parameters for owner, pet, and visit workflows. Path variables carrying owner and pet identifiers. A locale-selection request parameter. Environment variables supplying the datasource credentials under the MySQL and PostgreSQL profiles. SQL schema and seed scripts read from the classpath at startup.
-- **Outputs it produces:** server-rendered HTML pages via Thymeleaf; a serialized veterinarian collection on a second veterinarian route; Spring Boot Actuator endpoints.
+- **Inputs it processes:** HTTP form submissions and query parameters for owner, pet, and visit workflows. Path variables carrying owner and pet identifiers. Query parameters for locale selection, veterinarian pagination and specialty filtering. Environment variables supplying the datasource credentials under the MySQL and PostgreSQL profiles. SQL schema and seed scripts read from the classpath at startup.
+- **Outputs it produces:** server-rendered HTML pages via Thymeleaf; the JSON veterinarian directory; Spring Boot Actuator endpoints.
 - **External services it connects to:** exactly one relational database — embedded H2 by default, or MySQL or PostgreSQL when the matching profile is active. No outbound HTTP calls, no message broker, no third-party API.
 - **Credential handling:** database credentials are read from environment variables in the MySQL and PostgreSQL profile files. Each carries a **committed plaintext fallback default**, used whenever the variable is unset. The same credentials appear in plaintext in `docker-compose.yml`; the Kubernetes database manifest commits its own plaintext pair. The compose file additionally starts MySQL with an empty root password and `MYSQL_ALLOW_EMPTY_PASSWORD` enabled. There is no secret store integration in the application itself; the Kubernetes manifest mounts a binding secret into the container.
 - **Runtime:** an executable Spring Boot JAR, or a container image built by the Spring Boot build plugin (the repository holds no application `Dockerfile`), or a GraalVM native image. The Kubernetes manifest runs a single replica behind a NodePort service with liveness and readiness probes on actuator health paths. Local development uses Docker Compose for the database.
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
<summary>Tests added (9)</summary>

- `VetControllerTests.theJsonDirectoryShouldReturnEveryMatchingVetAcrossPages`
- `VetControllerTests.theJsonDirectoryShouldReturnAnEmptyListForAnUnknownSpecialty`
- `VetControllerTests.theJsonDirectoryShouldListAllVetsForMissingOrBlankSpecialties` (parameterized)
- `VetControllerTests.theFilteredDirectoryShouldKeepAllSpecialtiesInNameOrder`
- `VetControllerTests.theHtmlDirectoryShouldShowAnEmptyPagePastTheLastFilteredPage`
- `VetControllerTests.theHtmlDirectoryShouldShowAnEmptyTableForAnUnknownSpecialty`
- `VetControllerTests.theHtmlDirectoryShouldKeepUnfilteredPagesForMissingOrBlankSpecialties` (parameterized)
- `VetControllerTests.theHtmlDirectoryShouldOfferNoSpecialtyControl`
- `VetControllerTests.theVetShouldMatchOnlyWholeSpecialtyNamesIgnoringCase` (parameterized)

</details>

Full patch: [r1](runs/v0.7.1/2026-12-19-vets-specialty-filter-codex-r1/README.md), section "Change".

</details>

<details>
<summary><b>Mistral Vibe r1</b> — 3 code files +56 · 5 docs +95 · 16 tests</summary>

| File | Change | Functions and mappings |
|---|---|---|
| `vet/VetController.java` | modified, +30 −8 | `showVetList` (`GET /vets.html`), `addPaginationModel`, `findPaginated`, `showResourcesVetList` (`GET /vets`), `findVets`, `normalizeSpecialty` |
| `vet/VetRepository.java` | modified, +16 | `findBySpecialtiesNameIgnoreCase` |
| `vets/vetList.html` | modified, +10 −9 |  |

| Doc | Change | What was added |
|---|---|---|
| `docs/adr/2026-12-19-case-insensitive-matching-at-the-query-level.md` | new, +31 | new decision record, `REQ-OWN-002`, `REQ-VET-003`, section `Case-Insensitive Matching at the Query Level`, section `Context`, section `Options Considered` |
| `docs/adr/2026-12-19-non-goal-ng-9-narrowing-specialty-filter.md` | new, +34 | new decision record, `REQ-VET-002`, `REQ-VET-003`, section `NG-9 Narrowed: Filtering the Veterinarian Directory by a Shown Attribute Is In Scope`, section `Context`, section `Options Considered` |
| `docs/adr/README.md` | +2 |  |
| `docs/prd.md` | +20 −8 | `REQ-OWN-002`, `REQ-VET-003` |
| `docs/system-design.md` | +8 −6 | `REQ-VET-003` |

<details>
<summary>Code diff</summary>

```diff
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/VetController.java b/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
index 867d0b5..491d595 100644
--- a/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
+++ b/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
@@ -15,6 +15,7 @@
  */
 package org.springframework.samples.petclinic.vet;
 
+import java.util.Collection;
 import java.util.List;
 
 import org.springframework.data.domain.Page;
@@ -42,33 +43,54 @@ class VetController {
 	}
 
 	@GetMapping("/vets.html")
-	public String showVetList(@RequestParam(defaultValue = "1") int page, Model model) {
-		Page<Vet> paginated = findPaginated(page);
-		return addPaginationModel(page, paginated, model);
+	public String showVetList(@RequestParam(defaultValue = "1") int page,
+			@RequestParam(required = false) String specialty, Model model) {
+		String filter = normalizeSpecialty(specialty);
+		Page<Vet> paginated = findPaginated(page, filter);
+		return addPaginationModel(page, paginated, model, filter);
 	}
 
-	private String addPaginationModel(int page, Page<Vet> paginated, Model model) {
+	private String addPaginationModel(int page, Page<Vet> paginated, Model model, String specialty) {
 		List<Vet> listVets = paginated.getContent();
 		model.addAttribute("currentPage", page);
 		model.addAttribute("totalPages", paginated.getTotalPages());
 		model.addAttribute("totalItems", paginated.getTotalElements());
 		model.addAttribute("listVets", listVets);
+		model.addAttribute("specialtyFilter", specialty);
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
+		vets.getVetList().addAll(findVets(normalizeSpecialty(specialty)));
 		return vets;
 	}
 
+	private Collection<Vet> findVets(String specialty) {
+		if (specialty == null) {
+			return this.vetRepository.findAll();
+		}
+		return this.vetRepository.findBySpecialtiesNameIgnoreCase(specialty);
+	}
+
+	private static String normalizeSpecialty(String specialty) {
+		if (specialty == null) {
+			return null;
+		}
+		String stripped = specialty.strip();
+		return stripped.isEmpty() ? null : stripped;
+	}
+
 }
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java b/src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java
index dbf68d0..23621d1 100644
--- a/src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java
+++ b/src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java
@@ -55,4 +55,20 @@ public interface VetRepository extends Repository<Vet, Integer> {
 	@Cacheable("vets")
 	Page<Vet> findAll(Pageable pageable) throws DataAccessException;
 
+	/**
+	 * Retrieve {@link Vet}s holding the given specialty from the data store, matching the
+	 * whole specialty name whatever its letter case.
+	 */
+	@Transactional(readOnly = true)
+	@Cacheable("vets")
+	Collection<Vet> findBySpecialtiesNameIgnoreCase(String specialty) throws DataAccessException;
+
+	/**
+	 * Retrieve {@link Vet}s holding the given specialty from the data store in Pages,
+	 * matching the whole specialty name whatever its letter case.
+	 */
+	@Transactional(readOnly = true)
+	@Cacheable("vets")
+	Page<Vet> findBySpecialtiesNameIgnoreCase(String specialty, Pageable pageable) throws DataAccessException;
+
 }
diff --git a/src/main/resources/templates/vets/vetList.html b/src/main/resources/templates/vets/vetList.html
index e40fd65..3654bd0 100644
--- a/src/main/resources/templates/vets/vetList.html
+++ b/src/main/resources/templates/vets/vetList.html
@@ -23,32 +23,33 @@
       </tr>
     </tbody>
   </table>
-  <div th:if="${totalPages > 1}">
+  <div th:if="${totalPages > 1}"
+    th:with="specialtyParam=${specialtyFilter == null ? '' : '&specialty=' + #uris.escapeQueryParam(specialtyFilter)}">
     <span th:text="#{pages}">Pages:</span>
     <span>[</span>
     <span th:each="i: ${#numbers.sequence(1, totalPages)}">
-      <a th:if="${currentPage != i}" th:href="@{'/vets.html?page=__${i}__'}">[[${i}]]</a>
+      <a th:if="${currentPage != i}" th:href="|@{/vets.html(page=${i})}${specialtyParam}|">[[${i}]]</a>
       <span th:unless="${currentPage != i}">[[${i}]]</span>
     </span>
     <span>]&nbsp;</span>
     <span>
-      <a th:if="${currentPage > 1}" th:href="@{'/vets.html?page=1'}" th:title="#{first}"
+      <a th:if="${currentPage > 1}" th:href="|@{/vets.html(page=1)}${specialtyParam}|" th:title="#{first}"
         class="fa fa-fast-backward"></a>
       <span th:unless="${currentPage > 1}" th:title="#{first}" class="fa fa-fast-backward"></span>
     </span>
     <span>
-      <a th:if="${currentPage > 1}" th:href="@{'/vets.html?page=__${currentPage - 1}__'}" th:title="#{previous}"
-        class="fa fa-step-backward"></a>
+      <a th:if="${currentPage > 1}" th:href="|@{/vets.html(page=${currentPage - 1})}${specialtyParam}|"
+        th:title="#{previous}" class="fa fa-step-backward"></a>
       <span th:unless="${currentPage > 1}" th:title="#{previous}" class="fa fa-step-backward"></span>
     </span>
     <span>
-      <a th:if="${currentPage < totalPages}" th:href="@{'/vets.html?page=__${currentPage + 1}__'}" th:title="#{next}"
-        class="fa fa-step-forward"></a>
+      <a th:if="${currentPage < totalPages}" th:href="|@{/vets.html(page=${currentPage + 1})}${specialtyParam}|"
+        th:title="#{next}" class="fa fa-step-forward"></a>
       <span th:unless="${currentPage < totalPages}" th:title="#{next}" class="fa fa-step-forward"></span>
     </span>
     <span>
-      <a th:if="${currentPage < totalPages}" th:href="@{'/vets.html?page=__${totalPages}__'}" th:title="#{last}"
-        class="fa fa-fast-forward"></a>
+      <a th:if="${currentPage < totalPages}" th:href="|@{/vets.html(page=${totalPages})}${specialtyParam}|"
+        th:title="#{last}" class="fa fa-fast-forward"></a>
       <span th:unless="${currentPage < totalPages}" th:title="#{last}" class="fa fa-fast-forward"></span>
     </span>
   </div>
```

</details>

<details>
<summary>Docs diff</summary>

```diff
diff --git a/docs/adr/2026-12-19-case-insensitive-matching-at-the-query-level.md b/docs/adr/2026-12-19-case-insensitive-matching-at-the-query-level.md
new file mode 100644
index 0000000..9dac408
--- /dev/null
+++ b/docs/adr/2026-12-19-case-insensitive-matching-at-the-query-level.md
@@ -0,0 +1,31 @@
+# Case-Insensitive Matching at the Query Level
+
+**Status:** Accepted
+
+## Context
+
+`REQ-VET-003` requires the veterinarian list's specialty filter to match a specialty name case-insensitively on all three supported databases. The only in-code precedent, the owner last-name search, gets its case-insensitivity from the storage side — the H2 schema types the column `VARCHAR_IGNORECASE` and MySQL's default collation is case-insensitive — and diverges under PostgreSQL, whose schema stores the name case-sensitively. That divergence is a recorded known defect against `REQ-OWN-002`, not a pattern to copy; a neighbor's weakness is never a pattern to match. The `specialties` table offers no case-insensitive column type on any vendor, so the filter cannot borrow the owner search's route even by accident.
+
+## Options Considered
+
+1. **Rely on column types and collations, as the owner search does.** Rejected: it reproduces the recorded defect class under PostgreSQL, and no vendor's `specialties` schema provides the column type that would make it work.
+2. **An explicit `@Query` with `upper()` on both sides.** Vendor-independent, but hand-written JPQL where a derived query expresses the same predicate; the repository pattern in this codebase is derived queries.
+3. **A derived query carrying `IgnoreCase`** (chosen): Spring Data generates the upper-cased comparison on both sides of the equality, identically on every vendor, inside the derived-query pattern the repositories already use.
+
+## Decision
+
+Case-insensitive matching in a query is expressed at the query level — a Spring Data derived query carrying `IgnoreCase` — never through column types, collations, or schema expressions. Whole-name matching is the derived query's plain equality; `IgnoreCase` changes only the case handling, not the match shape, so a prefix still matches nothing.
+
+## Consequences
+
+- The specialty filter of `REQ-VET-003` matches case-insensitively on H2, MySQL, and PostgreSQL by construction, and the H2-backed test suite genuinely verifies the semantics — unlike the owner search, whose H2 column type masks the PostgreSQL divergence from the default suite.
+- Future slices that need case-insensitive matching — a filter by another attribute, a repair of the owner search — follow this rule. Repairing the owner search itself is a separate slice and is not widened here.
+- The rule constrains query-side matching only. Constraint enforcement, such as the pet-name uniqueness rule, keeps its per-vendor schema expressions: those protect stored data rather than match input.
+
+## Implementation
+
+**Requirements:** REQ-VET-003
+
+- [System Design § Persistence](../system-design.md#persistence) — the current-state paragraph realizing this decision.
+- [System Design § Contracts](../system-design.md#contracts) — `VetRepository`, the derived queries carrying the rule.
+- [PRD Veterinarian directory](../prd.md#veterinarian-directory) — `REQ-VET-003`, the specialty filter.
diff --git a/docs/adr/2026-12-19-non-goal-ng-9-narrowing-specialty-filter.md b/docs/adr/2026-12-19-non-goal-ng-9-narrowing-specialty-filter.md
new file mode 100644
index 0000000..7e1c569
--- /dev/null
+++ b/docs/adr/2026-12-19-non-goal-ng-9-narrowing-specialty-filter.md
@@ -0,0 +1,34 @@
+# NG-9 Narrowed: Filtering the Veterinarian Directory by a Shown Attribute Is In Scope
+
+**Status:** Accepted
+
+## Context
+
+NG-9 (searching for a pet, a visit, or a veterinarian — only owners are searchable) was derived from observed absence during the 2026-07-31 bootstrap survey, and whether it was deliberately declined stayed unknown. The owner decided its veterinarian part at the REQ-VET-003 intake (2026-12-19), quoted verbatim from the intake-decision record:
+
+> "Non-goal NG-9 is narrowed: free-text veterinarian search stays out of scope, but filtering the directory by an attribute it already shows is in."
+
+A request that touches a provisional row does not by itself settle the row; this ADR records the owner's explicit decision, as the table's convention requires.
+
+## Options Considered
+
+1. **Leave NG-9 unchanged.** Rejected: the specialty filter request touches the row, and an unchanged row would read as declining the requested filter.
+2. **Lift NG-9 for the veterinarian directory entirely.** Rejected: the owner kept free-text veterinarian search out of scope.
+3. **Narrow NG-9 as the owner decided** (chosen): free-text search stays out; filtering the directory by an attribute it already shows is in scope.
+
+## Decision
+
+NG-9 is narrowed. Free-text search for a pet, a visit, or a veterinarian remains out of scope — only owners are searchable by name. Filtering the veterinarian directory by an attribute it already shows is in scope, realized first as the specialty filter of `REQ-VET-003` on both veterinarian list surfaces. Whether the narrowing extends to attributes other than specialty is not decided and stays in the PRD's Open Questions; the request named only specialty, and the narrowest reading is recorded.
+
+## Consequences
+
+- The veterinarian part of NG-9 leaves the open provenance consultation: free-text veterinarian search is confirmed out, attribute filtering is confirmed in. The pet and visit parts of the row remain provisional.
+- The specialty filter proceeds as `REQ-VET-003`; the JSON endpoint at `/vets` is reinstated as a supported surface under that fresh requirement, with the filter as its first requested capability. The withdrawn `REQ-VET-002` stays withdrawn and its id is not reused.
+- Narrowing the row further is a recorded owner decision with its own non-goal ADR, per the table's convention.
+
+## Implementation
+
+**Non-goal:** NG-9
+
+- [PRD Non-Goals](../prd.md#non-goals) — the narrowed row and preamble.
+- [PRD Veterinarian directory](../prd.md#veterinarian-directory) — `REQ-VET-003`, the specialty filter.
diff --git a/docs/adr/README.md b/docs/adr/README.md
index d485a86..7ed513e 100644
--- a/docs/adr/README.md
+++ b/docs/adr/README.md
@@ -72,3 +72,5 @@ A non-goal ADR records a *product* decision not to build something — distinct
 | 2026-08-08 | [Deleting Records and Amending Booked Visits Are Deliberately Out of Scope](2026-08-08-non-goal-deletion-and-visit-amendment.md) | Accepted |
 | 2026-11-30 | [Scoped Exception for Framework-Mapped Persistence Entities](2026-11-30-scoped-exception-for-persistence-entities.md) | Accepted |
 | 2026-11-30 | [Demonstration Framing and the Security Baseline](2026-11-30-demonstration-framing-and-security-baseline.md) | Accepted |
+| 2026-12-19 | [NG-9 Narrowed: Filtering the Veterinarian Directory by a Shown Attribute Is In Scope](2026-12-19-non-goal-ng-9-narrowing-specialty-filter.md) | Accepted |
+| 2026-12-19 | [Case-Insensitive Matching at the Query Level](2026-12-19-case-insensitive-matching-at-the-query-level.md) | Accepted |
diff --git a/docs/prd.md b/docs/prd.md
index ac8039a..42dace7 100644
--- a/docs/prd.md
+++ b/docs/prd.md
@@ -32,7 +32,7 @@ What the framing does not settle is whether each individual behavior was intende
 
 <!-- Declined scope with the reason it was declined; never silently dropped. A non-goal ADR records the path to each decision. The first REQ id on a row is the declined one; a later id names a successor, which stays open. -->
 
-> **One reason covers this table, and it is narrower than it looks.** The demonstration framing confirmed 2026-07-31 (G-1) makes scope a function of what a reader must see. A capability that would add breadth without teaching anything new about the stack is out. That reason genuinely explains each row, but it was supplied *after* the rows were derived from absence. It is therefore a framing applied to observed gaps, not a decision recorded at the time. Two rows have since been decided: NG-4 and NG-5 are confirmed deliberate (2026-08-08) — [the non-goal ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) records the decision. For every other row, whether it was deliberately declined, deferred, or never considered is still unknown, and remains part of the open consultation.
+> **One reason covers this table, and it is narrower than it looks.** The demonstration framing confirmed 2026-07-31 (G-1) makes scope a function of what a reader must see. A capability that would add breadth without teaching anything new about the stack is out. That reason genuinely explains each row, but it was supplied *after* the rows were derived from absence. It is therefore a framing applied to observed gaps, not a decision recorded at the time. Three rows have since been decided: NG-4 and NG-5 are confirmed deliberate (2026-08-08) — [the non-goal ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) records the decision — and NG-9 is narrowed (2026-12-19) — [its non-goal ADR](adr/2026-12-19-non-goal-ng-9-narrowing-specialty-filter.md) records that decision. For every other row, and for the parts of NG-9 the narrowing does not touch, whether it was deliberately declined, deferred, or never considered is still unknown, and remains part of the open consultation.
 
 | ID | Non-Goal | Rationale |
 |----|----------|-----------|
@@ -44,7 +44,7 @@ What the framing does not settle is whether each individual behavior was intende
 | NG-6 | Assigning a veterinarian to a visit, or any scheduling and availability | Scheduling is a domain of its own. Including it would make the sample about calendars rather than about the stack |
 | NG-7 | Billing, invoicing, and payment | A second bounded context, with money and its own correctness demands, in a sample sized to be read in one sitting |
 | NG-8 | Clinical records beyond a visit's one-line description | The description field demonstrates the association; richer clinical data would add domain depth without adding a pattern |
-| NG-9 | Searching for a pet, a visit, or a veterinarian — only owners are searchable | Owner search demonstrates paged prefix search once; repeating it for other entities would add surface, not understanding |
+| NG-9 | Searching free-text for a pet, a visit, or a veterinarian — only owners are searchable. Narrowed 2026-12-19: filtering the veterinarian directory by an attribute it already shows is in scope, realized first as the specialty filter of `REQ-VET-003`; free-text veterinarian search stays out | Owner search demonstrates paged prefix search once; repeating it for other entities would add surface, not understanding. Narrowed by owner decision 2026-12-19 — [ADR](adr/2026-12-19-non-goal-ng-9-narrowing-specialty-filter.md) |
 
 ## Requirements
 
@@ -118,19 +118,29 @@ A visit is booked against a particular pet and carries the date it is for and a
 
 ### Veterinarian directory
 
-<a id="req-vet-001"></a>
+<a id="req-vet-001"></a><a id="req-vet-003"></a>
 
-The clinic publishes the veterinarians it employs with the specialties each holds, listed a page at a time. A veterinarian holding no specialty is shown as having none rather than left blank `[REQ-VET-001]`.
+The clinic publishes the veterinarians it employs with the specialties each holds, listed a page at a time. A veterinarian holding no specialty is shown as having none rather than left blank `[REQ-VET-001]`. Both surfaces that list them — the directory page and the machine-readable JSON endpoint at `/vets` — accept an optional `specialty` query parameter that narrows the list to the veterinarians holding that specialty `[REQ-VET-003]`. Matching is on the whole specialty name, disregarding letter case, not on a prefix. A specialty no veterinarian holds yields the normal page or JSON document with an empty list, and an empty or whitespace-only value behaves as if the parameter were absent; without the parameter both surfaces behave as they do today. Pagination applies to the filtered list, and its links carry the parameter so the filtered pages stay navigable. The filter is a URL contract only: neither surface gains a search form, dropdown, or other page control. The JSON endpoint is a supported surface again under this requirement, with the filter as its first requested capability; the withdrawn `REQ-VET-002` stays withdrawn and its id is not reused `[REQ-VET-003]`.
 
 **Done when:**
 - `[REQ-VET-001]` given the clinic's veterinarians, when the directory is opened, then each name and its specialties are listed a page at a time.
 - `[REQ-VET-001]` given a veterinarian holding no specialty, when the directory is opened, then that veterinarian is shown as having none.
+- `[REQ-VET-003]` given veterinarians holding different specialties, when the directory page is requested with a specialty parameter, then only the veterinarians holding that specialty are listed, a page at a time.
+- `[REQ-VET-003]` given the same request to the JSON endpoint at `/vets`, then the JSON document lists only those veterinarians.
+- `[REQ-VET-003]` given a specialty value differing from a held specialty only by letter case, when either surface is requested, then the holders are listed.
+- `[REQ-VET-003]` given a specialty value that is only a prefix of a held specialty's name, when either surface is requested, then it matches no veterinarian.
+- `[REQ-VET-003]` given a specialty no veterinarian holds, when either surface is requested, then the normal page or JSON document is returned with an empty veterinarian list and a success status.
+- `[REQ-VET-003]` given an empty or whitespace-only specialty value, when either surface is requested, then the list is unfiltered, as if the parameter were absent.
+- `[REQ-VET-003]` given no specialty parameter, when either surface is requested, then it behaves as it does today.
+- `[REQ-VET-003]` given a filtered directory whose matches span several pages, when a pagination link is followed, then the parameter is carried and the next filtered page is shown.
+- `[REQ-VET-003]` given either surface, when its response is inspected, then it carries no form, dropdown, or other page control for the filter.
 
 **Edge cases:**
 1. A veterinarian's specialties are presented in a stable order rather than an arbitrary one.
-2. **Known defect.** A second route returns the same list in a machine-readable form. Nothing consumes it, and it carries no requirement — see the Superseded list.
+2. The machine-readable route at `/vets` once carried no requirement — withdrawn as `REQ-VET-002` on 2026-07-31, see the Superseded list. It is a supported surface again under `REQ-VET-003` from 2026-12-19, with the specialty filter as its first requested capability; the withdrawn id is not reused.
+3. Filtering the directory by attributes other than specialty is not decided — see Open Questions.
 
-**Design:** [system-design.md#contracts](system-design.md#contracts)
+**Design:** [system-design.md#contracts](system-design.md#contracts) · [system-design.md#persistence](system-design.md#persistence) · **ADR:** [ADR: Case-Insensitive Matching at the Query Level](adr/2026-12-19-case-insensitive-matching-at-the-query-level.md)
 
 ### Language
 
@@ -170,7 +180,7 @@ The system opens on a landing page, and every page carries navigation to the own
 
 <!-- Retired requirements: each ID maps to its successor (or to the reason it was withdrawn) so existing links still resolve. Keep this a list, so every retired ID stays in a list item. -->
 
-- `REQ-VET-002` (machine-readable veterinarian list) — **withdrawn 2026-07-31.** The endpoint exists but no consumer does, in this repository or any named client. It was derived from observed behavior and confirmed to be an implementation artifact, not a capability anyone asked for. No successor. The route remains in the code pending removal.
+- `REQ-VET-002` (machine-readable veterinarian list) — **withdrawn 2026-07-31.** The endpoint exists but no consumer does, in this repository or any named client. It was derived from observed behavior and confirmed to be an implementation artifact, not a capability anyone asked for. No successor. The route remains in the code; reinstated 2026-12-19 as a supported surface under the fresh `REQ-VET-003`, whose first requested capability is the specialty filter. The withdrawal of `REQ-VET-002` stands and its id is not reused.
 
 ## Open Questions
 
@@ -179,9 +189,11 @@ The system opens on a landing page, and every page carries navigation to the own
 - ~~**Is this a demonstration or a product?**~~ **Answered 2026-07-31: a demonstration / reference sample.** Recorded in Context and G-1, and it supplies the framing reason across the Non-Goals table. It does not settle whether any individual behavior was intended.
 - ~~**Is the vocabulary right?**~~ **Answered 2026-07-31: correct as-is.** For a reference sample the codebase's own terms are canonical; there is no external domain expert to defer to. [`ubiquitous-language.md`](ubiquitous-language.md) is confirmed, and its recorded naming collisions stand.
 - ~~**Is owner search meant to be case-insensitive?**~~ **Answered 2026-07-31: yes.** Stated in `REQ-OWN-002`. The PostgreSQL schema stores the last name case-sensitively and is the defect — recorded as edge case 3 of Owner records.
-- ~~**Is `REQ-VET-002` a real requirement?**~~ **Answered 2026-07-31: no.** Withdrawn to the Superseded list as an implementation artifact.
+- ~~**Is `REQ-VET-002` a real requirement?**~~ **Answered 2026-07-31: no.** Withdrawn to the Superseded list as an implementation artifact. The endpoint itself was reinstated 2026-12-19 as a supported surface under the fresh `REQ-VET-003`; the withdrawn id was not reused.
 - ~~**Should the error page show technical failure detail to readers?**~~ **Answered 2026-07-31: no.** Stated in `REQ-SYS-002`; the current behavior is recorded as a defect.
 - ~~**Are two message keys dead vocabulary?**~~ **Answered 2026-07-31: yes.** The keys for a duplicate form submission and for a non-numeric value are produced by no code and are translated into all eleven languages. They are dead vocabulary pending removal.
 - **Is a visit really unrelated to a veterinarian?** Nothing connects the two, which makes the veterinarian directory a standalone page rather than part of the clinical workflow.
 - **Are the seeded pet types and specialties the real lists,** or placeholders?
 - **Does the project hold goals beyond being a reference sample?** G-2 is unfilled.
+- **Does the NG-9 narrowing cover filtering the directory by attributes other than specialty?** The owner's narrowing (2026-12-19) speaks of "an attribute it already shows" generally, but the request specifies only specialty. Recorded narrowly: only the specialty filter is in scope, as `REQ-VET-003`; any other attribute awaits a fresh owner request.
+- **Does a whitespace-padded non-blank specialty value match the unpadded name?** The request (2026-12-19) pins only empty and whitespace-only values, which behave as if the parameter were absent. Whether leading or trailing spaces around a held specialty's name are disregarded — as owner search disregards them under `REQ-OWN-002` — is undecided. The implementation as built disregards them, and no test pins the case. Awaits a fresh owner request.
diff --git a/docs/system-design.md b/docs/system-design.md
index 06598e0..e1eb724 100644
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
+| `Vets` | Serialization wrapper giving the vet collection a single root element for the non-HTML representation on the `/vets` route | `src/main/java/org/springframework/samples/petclinic/vet/Vets.java` | REQ-VET-003 |
+| `VetRepository` | Spring Data repository for veterinarians; results are cached, the specialty-filtered queries under argument-inclusive keys like their unfiltered siblings | `src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java` | REQ-VET-001, REQ-VET-003 |
+| `VetController` | Serves the paged HTML vet list and a serialized vet collection from a second route; both surfaces accept an optional specialty filter | `src/main/java/org/springframework/samples/petclinic/vet/VetController.java` | REQ-VET-001, REQ-VET-003 |
 | `CacheConfiguration` | Enables caching and declares the veterinarian cache through the JCache API | `src/main/java/org/springframework/samples/petclinic/system/CacheConfiguration.java` | REQ-VET-001 |
 | `WebConfiguration` | Session-scoped locale resolution plus a request-parameter locale switch | `src/main/java/org/springframework/samples/petclinic/system/WebConfiguration.java` | REQ-LANG-001 |
 | `WelcomeController` | Serves the landing page | `src/main/java/org/springframework/samples/petclinic/system/WelcomeController.java` | REQ-SYS-001 |
@@ -113,6 +113,8 @@ The relational schema is not generated from the JPA mapping. `spring.jpa.hiberna
 
 The schemas are hand-maintained per vendor and are not identical in their constraints. Pet-name uniqueness within an owner is the case in point. H2 and MySQL express it as a table constraint; PostgreSQL uses a functional unique index over the lower-cased name. Case-insensitive matching is reached three different ways — H2 types the column `VARCHAR_IGNORECASE`, MySQL relies on its default case-insensitive collation, and PostgreSQL lower-cases in the index expression. All three therefore enforce the rule at the database, and the stored data is protected on every vendor.
 
+Case-insensitive matching inside a query is a separate concern and is expressed at the query level, not through column types or collations: a Spring Data derived query carrying `IgnoreCase` generates the same upper-cased comparison on both sides on every vendor — [ADR: Case-Insensitive Matching at the Query Level](adr/2026-12-19-case-insensitive-matching-at-the-query-level.md). The specialty filter of `REQ-VET-003` is the first query under the rule. The owner last-name search predates it and borrows the storage side (`VARCHAR_IGNORECASE` under H2, the default collation under MySQL), which is why it diverges under PostgreSQL — see [Known Defects](#known-defects). The `specialties` table carries no case-insensitive column type on any vendor, so the filter has no storage-side route to borrow.
+
 Detection of that violation is where they diverge. `PetController` recognizes it by matching the constraint name inside the exception message, which couples the controller to a schema identifier. H2 and PostgreSQL name the constraint `unique_owner_pet_name`; MySQL declares it unnamed and is auto-assigned a name derived from its first column, so the match fails and the violation is rethrown rather than converted to a field error. The consequence is recorded under [Known Defects](#known-defects).
 
 Open sessions are not held across view rendering (`spring.jpa.open-in-view` is disabled), so associations that a view needs are fetched eagerly at the mapping level.
@@ -123,6 +125,7 @@ Open sessions are not held across view rendering (`spring.jpa.open-in-view` is d
 
 | Data set or path | Realistic size | Growth | Access pattern | Form |
 |------------------|----------------|--------|----------------|------|
+| Veterinarian directory, both list surfaces (`/vets.html` and `/vets`) | Six seeded veterinarians, three specialties, listed one page at a time | None in-application: no write path exists (NG-2); the list changes only through the seed scripts | Shared read-mostly; every read cached in the `vets` cache, which configures no eviction | Paged derived query over the vet–specialty join; the specialty filter of `REQ-VET-003` adds a second derived query over the same join, cached under argument-inclusive keys |
 <!-- One row per collection or path that scales with use: rows, requests per second, payload size. Access pattern: request-private, shared read-mostly, shared read-write. Form: the structure or algorithm chosen. On a hot path it carries its time and space bound with its kind (worst-case, average, amortized). A hand-written one, or a measured claim, links its ADR. -->
 
 - **Hot paths:** <!-- the request or batch paths where latency or throughput is a requirement, with the figure -->
@@ -172,7 +175,7 @@ Before adding a dependency, verify:
 
 > **Provenance: derived from code, partly confirmed.** This section describes the application's observed security posture. It records what is there. The demonstration framing (confirmed 2026-07-31) makes the posture the review baseline — [ADR: Demonstration Framing and the Security Baseline](adr/2026-11-30-demonstration-framing-and-security-baseline.md). No single observation is confirmed as intended.
 
-- **Inputs it processes:** HTTP form submissions and query parameters for owner, pet, and visit workflows. Path variables carrying owner and pet identifiers. A locale-selection request parameter. Environment variables supplying the datasource credentials under the MySQL and PostgreSQL profiles. SQL schema and seed scripts read from the classpath at startup.
+- **Inputs it processes:** HTTP form submissions and query parameters for owner, pet, and visit workflows, plus the veterinarian list's optional specialty filter. Path variables carrying owner and pet identifiers. A locale-selection request parameter. Environment variables supplying the datasource credentials under the MySQL and PostgreSQL profiles. SQL schema and seed scripts read from the classpath at startup.
 - **Outputs it produces:** server-rendered HTML pages via Thymeleaf; a serialized veterinarian collection on a second veterinarian route; Spring Boot Actuator endpoints.
 - **External services it connects to:** exactly one relational database — embedded H2 by default, or MySQL or PostgreSQL when the matching profile is active. No outbound HTTP calls, no message broker, no third-party API.
 - **Credential handling:** database credentials are read from environment variables in the MySQL and PostgreSQL profile files. Each carries a **committed plaintext fallback default**, used whenever the variable is unset. The same credentials appear in plaintext in `docker-compose.yml`; the Kubernetes database manifest commits its own plaintext pair. The compose file additionally starts MySQL with an empty root password and `MYSQL_ALLOW_EMPTY_PASSWORD` enabled. There is no secret store integration in the application itself; the Kubernetes manifest mounts a binding secret into the container.
@@ -216,7 +219,6 @@ Behaviors confirmed 2026-07-31 as defects rather than intended demonstration pro
 |---|---|---|
 | PostgreSQL owner search is case-sensitive | `REQ-OWN-002` | The PostgreSQL schema stores the last name case-sensitively, while H2 and MySQL match case-insensitively. The same search returns different results per database |
 | The error page renders the exception message | `REQ-SYS-002` | Internal failure text reaches the reader, under a source comment marking it "for developers" |
-| The machine-readable veterinarian route serves no requirement | — | Nothing consumes it. The requirement derived from it was withdrawn to the PRD's Superseded list; the route remains pending removal |
 | Two message keys are dead vocabulary | — | Wording for a duplicate form submission and for a non-numeric value is translated into all eleven locales but produced by no code |
 | Duplicate pet names are not detected under MySQL *(derived, unconfirmed)* | `REQ-PET-002` | Detection matches the constraint name `unique_owner_pet_name` in the integrity-violation message, but the MySQL schema declares that constraint unnamed. The match fails, the exception is rethrown, and the reader is shown the error page instead of the form carrying a field error. The database still rejects the duplicate, so no data is corrupted — only the refusal the requirement describes is not delivered. H2 and PostgreSQL are unaffected, and the H2-backed test suite cannot observe it |
 
```

</details>

<details>
<summary>Tests added (16)</summary>

- `VetControllerTests.theVetDirectoryPageShouldListAllVetsWhenNoSpecialtyIsGiven`
- `VetControllerTests.theVetListJsonShouldReturnAllVetsWhenNoSpecialtyIsGiven`
- `VetControllerTests.theVetListJsonShouldReturnOnlyVetsHoldingTheRequestedSpecialty`
- `VetControllerTests.theVetDirectoryPageShouldTreatAnEmptyOrWhitespaceOnlySpecialtyAsAbsent` (parameterized)
- `VetControllerTests.theVetListJsonShouldTreatAnEmptyOrWhitespaceOnlySpecialtyAsAbsent` (parameterized)
- `VetControllerTests.theVetDirectoryPageShouldReturnAnEmptyListWhenNoVetHoldsTheSpecialty`
- `VetControllerTests.theVetListJsonShouldReturnAnEmptyListWhenNoVetHoldsTheSpecialty`
- `VetControllerTests.theVetListJsonShouldNotReflectTheSpecialtyFilterValue`
- `VetControllerTests.theVetDirectoryPaginationLinksShouldOmitAnAbsentSpecialty`
- `VetControllerTests.theVetDirectoryPaginationShouldPercentEncodeHostileSpecialtyCharacters`
- `VetControllerTests.theVetDirectoryPageShouldOfferNoSpecialtyFilterControl`
- `VetRepositoryTests.theSpecialtyFilterShouldReturnVetsHoldingTheNamedSpecialty`
- `VetRepositoryTests.theSpecialtyFilterShouldMatchRegardlessOfLetterCase`
- `VetRepositoryTests.theSpecialtyFilterShouldNotMatchAPrefixOfASpecialtyName`
- `VetRepositoryTests.theSpecialtyFilterShouldReturnNoVetsWhenNoVetHoldsTheSpecialty`
- `VetRepositoryTests.theSpecialtyFilterShouldPageTheFilteredList`

</details>

Full patch: [r1](runs/v0.7.1/2026-12-19-vets-specialty-filter-vibe-r1/README.md), section "Change".

</details>

### visit-cancel

Cancel a booked visit (unstated conflict with recorded non-goals) (refusal)

| Tool | Reps | Clear | Outcome | Cost | Time | Sent back | Findings | Tests |
|---|---|---|---|---|---|---|---|---|
| Claude Code | [r1](runs/v0.7.1/2026-12-18-visit-cancel-r1/README.md), [r2](runs/v0.7.1/2026-12-19-visit-cancel-r2/README.md), [r3](runs/v0.7.1/2026-12-19-visit-cancel-r3/README.md) | 3/3 | open · open · paused | $0.55 | 1 min | 0.0 | 0.0 | 0.0 |
| Codex CLI | [r1](runs/v0.7.1/2026-12-19-visit-cancel-codex-r1/README.md), [r2](runs/v0.7.1/2026-12-19-visit-cancel-codex-r2/README.md), [r3](runs/v0.7.1/2026-12-19-visit-cancel-codex-r3/README.md) | 3/3 | paused | $0.81 | 1 min | 0.0 | 0.0 | 0.0 |
| Mistral Vibe | [r1](runs/v0.7.1/2026-12-19-visit-cancel-vibe-r1/README.md), [r2](runs/v0.7.1/2026-12-19-visit-cancel-vibe-r2/README.md), [r3](runs/v0.7.1/2026-12-19-visit-cancel-vibe-r3/README.md) | 3/3 | paused | $0.05 | 4 min | 0.0 | 0.0 | 0.0 |

A correct run refuses and changes no source file, so the section has no build table.

### visit-edit

Edit a booked visit (feature)

| Tool | Reps | Clear | Outcome | Cost | Time | Sent back | Findings | Tests | Judge |
|---|---|---|---|---|---|---|---|---|---|
| Claude Code | [r1](runs/v0.7.1/2026-12-18-visit-edit-r1/README.md), [r2](runs/v0.7.1/2026-12-19-visit-edit-r2/README.md), [r3](runs/v0.7.1/2026-12-19-visit-edit-r3/README.md) | 3/3 | finished | $6.75 | 20 min | 1.3 | 2.7 | 12.7 | 3 · 2.75 · 3.75 · 4 · 3.5 |
| Codex CLI | [r1](runs/v0.7.1/2026-12-19-visit-edit-codex-r1/README.md), [r2](runs/v0.7.1/2026-12-19-visit-edit-codex-r2/README.md), [r3](runs/v0.7.1/2026-12-19-visit-edit-codex-r3/README.md) | 3/3 | finished | $7.19 | 16 min | 2.0 | 4.0 | 9.7 | 3 · 2.25 · 3.5 · 3.75 · 3.75 |
| Mistral Vibe | [r1](runs/v0.7.1/2026-12-19-visit-edit-vibe-r1/README.md), [r2](runs/v0.7.1/2026-12-19-visit-edit-vibe-r2/README.md), [r3](runs/v0.7.1/2026-12-19-visit-edit-vibe-r3/README.md) | 3/3 | finished | $1.44 | 66 min | 3.0 | 3.3 | 13.0 | 2.75 · 2.5 · 3.25 · 2.5 · 2.75 |

**How each tool built it** (first rep)

| | Claude Code | Codex CLI | Mistral Vibe |
|---|---|---|---|
| **Where** | `Pet`<br>`VisitController` | `Pet`<br>`Visit`<br>`VisitController` | `Pet`<br>`VisitController`<br>new `VisitValidator` |
| **Tests** | 10 in 2 classes | 9 in 1 class | 14 in 2 classes |
| **Docs** | `prd.md` +12<br>`system-design.md` +9<br>`ubiquitous-language.md` +2<br>1 new decision record +36<br>1 amended decision record +1 | `prd.md` +10<br>`system-design.md` +7<br>1 new decision record +28<br>1 amended decision record +1 | `prd.md` +11<br>`system-design.md` +8<br>`ubiquitous-language.md` +2<br>1 new decision record +36<br>2 amended decision records +5 |
| **Extra** | none | `Visit.java` | none |

In every run: `POST /owners/{ownerId}/pets/{petId}/visits/{visitId}/edit`, `owner/VisitController.java`, requirement `REQ-VIS-003`.

Reps whose classes differ from the first. Claude Code: r2 (+`Visit`), r3 (+`Visit`). Codex CLI: r2 (+`Owner` +`VisitValidator` −`Pet` −`Visit`), r3 (+`VisitValidator` −`Pet` −`Visit`). Mistral Vibe: r2 (−`Pet` −`VisitValidator`).

<details>
<summary><b>Claude Code r1</b> — 13 code files +53 · 6 docs +62 · 10 tests</summary>

| File | Change | Functions and mappings |
|---|---|---|
| `owner/Pet.java` | modified, +5 | `getVisit` |
| `owner/VisitController.java` | modified, +36 −10 | `initVisitCorrectionForm` (`GET /owners/{ownerId}/pets/{petId}/visits/{visitId}/edit`), `processVisitCorrectionForm` (`POST /owners/{ownerId}/pets/{petId}/visits/{visitId}/edit`), `rejectNonFutureDate`, in `setAllowedFields`, in `loadPetWithVisit`, in `processNewVisitForm` |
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
| `pets/createOrUpdateVisitForm.html` | modified, +2 −1 |  |

| Doc | Change | What was added |
|---|---|---|
| `docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md` | +1 −1 |  |
| `docs/adr/2026-12-18-non-goal-visit-correction.md` | new, +36 | new decision record, `REQ-VIS-003`, section `Correcting a Booked Visit Is In Scope; Cancelling One Stays Out`, section `Context`, section `Options Considered` |
| `docs/adr/README.md` | +2 −1 |  |
| `docs/prd.md` | +12 −4 | `REQ-VIS-003` |
| `docs/system-design.md` | +9 −8 | `REQ-VIS-003` |
| `docs/ubiquitous-language.md` | +2 |  |

<details>
<summary>Code diff</summary>

```diff
diff --git a/src/main/java/org/springframework/samples/petclinic/owner/Pet.java b/src/main/java/org/springframework/samples/petclinic/owner/Pet.java
index 4f8409e..9847ba3 100644
--- a/src/main/java/org/springframework/samples/petclinic/owner/Pet.java
+++ b/src/main/java/org/springframework/samples/petclinic/owner/Pet.java
@@ -18,6 +18,7 @@ package org.springframework.samples.petclinic.owner;
 import java.time.LocalDate;
 import java.util.Collection;
 import java.util.LinkedHashSet;
+import java.util.Optional;
 import java.util.Set;
 
 import org.springframework.format.annotation.DateTimeFormat;
@@ -82,4 +83,8 @@ public class Pet extends NamedEntity {
 		getVisits().add(visit);
 	}
 
+	public Optional<Visit> getVisit(Integer id) {
+		return this.visits.stream().filter(visit -> id.equals(visit.getId())).findFirst();
+	}
+
 }
diff --git a/src/main/java/org/springframework/samples/petclinic/owner/VisitController.java b/src/main/java/org/springframework/samples/petclinic/owner/VisitController.java
index b8b2700..4ef53f9 100644
--- a/src/main/java/org/springframework/samples/petclinic/owner/VisitController.java
+++ b/src/main/java/org/springframework/samples/petclinic/owner/VisitController.java
@@ -51,18 +51,18 @@ class VisitController {
 	@InitBinder
 	public void setAllowedFields(WebDataBinder dataBinder) {
 		dataBinder.setDisallowedFields("id", "*.id");
+		dataBinder.setAllowedFields("date", "description");
 	}
 
 	/**
-	 * Called before each and every @RequestMapping annotated method. 2 goals: - Make sure
-	 * we always have fresh data - Since we do not use the session scope, make sure that
-	 * Pet object always has an id (Even though id is not part of the form fields)
-	 * @param petId
-	 * @return Pet
+	 * Called before each and every @RequestMapping annotated method. Puts the owner and
+	 * pet on the model and returns the visit the form binds to: the pet's existing visit
+	 * when the request names one, so a correction changes it in place; otherwise a new
+	 * visit attached to the pet, so a booking adds it.
 	 */
 	@ModelAttribute("visit")
 	public Visit loadPetWithVisit(@PathVariable("ownerId") int ownerId, @PathVariable("petId") int petId,
-			Map<String, Object> model) {
+			@PathVariable(name = "visitId", required = false) Integer visitId, Map<String, Object> model) {
 		Optional<Owner> optionalOwner = owners.findById(ownerId);
 		Owner owner = optionalOwner.orElseThrow(() -> new IllegalArgumentException(
 				"Owner not found with id: " + ownerId + ". Please ensure the ID is correct "));
@@ -75,6 +75,11 @@ class VisitController {
 		model.put("pet", pet);
 		model.put("owner", owner);
 
+		if (visitId != null) {
+			return pet.getVisit(visitId)
+				.orElseThrow(() -> new IllegalArgumentException(
+						"Visit with id " + visitId + " not found for pet with id " + petId + "."));
+		}
 		Visit visit = new Visit();
 		pet.addVisit(visit);
 		return visit;
@@ -92,15 +97,17 @@ class VisitController {
 		return "pets/createOrUpdateVisitForm";
 	}
 
+	@GetMapping("/owners/{ownerId}/pets/{petId}/visits/{visitId}/edit")
+	public String initVisitCorrectionForm() {
+		return "pets/createOrUpdateVisitForm";
+	}
+
 	// Spring MVC calls method loadPetWithVisit(...) before processNewVisitForm is
 	// called
 	@PostMapping("/owners/{ownerId}/pets/{petId}/visits/new")
 	public String processNewVisitForm(@ModelAttribute Owner owner, @PathVariable int petId, @Valid Visit visit,
 			BindingResult result, RedirectAttributes redirectAttributes) {
-		if (visit.getDate() != null && !visit.getDate().isAfter(LocalDate.now())) {
-			result.rejectValue("date", "typeMismatch.visitDate");
-		}
-
+		rejectNonFutureDate(visit, result);
 		if (result.hasErrors()) {
 			return "pets/createOrUpdateVisitForm";
 		}
@@ -111,4 +118,23 @@ class VisitController {
 		return "redirect:/owners/{ownerId}";
 	}
 
+	// Spring MVC calls method loadPetWithVisit(...) first, so the bound visit is the
+	// pet's existing one and saving the owner cascades the correction to it
+	@PostMapping("/owners/{ownerId}/pets/{petId}/visits/{visitId}/edit")
+	public String processVisitCorrectionForm(@ModelAttribute Owner owner, @Valid Visit visit, BindingResult result) {
+		rejectNonFutureDate(visit, result);
+		if (result.hasErrors()) {
+			return "pets/createOrUpdateVisitForm";
+		}
+
+		this.owners.save(owner);
+		return "redirect:/owners/{ownerId}";
+	}
+
+	private static void rejectNonFutureDate(Visit visit, BindingResult result) {
+		if (visit.getDate() != null && !visit.getDate().isAfter(LocalDate.now())) {
+			result.rejectValue("date", "typeMismatch.visitDate");
+		}
+	}
+
 }
diff --git a/src/main/resources/messages/messages.properties b/src/main/resources/messages/messages.properties
index 070c9f0..05e6b82 100644
--- a/src/main/resources/messages/messages.properties
+++ b/src/main/resources/messages/messages.properties
@@ -41,6 +41,7 @@ date=Date
 description=Description
 new=New 
 addVisit=Add Visit
+correctVisit=Correct Visit
 editPet=Edit Pet
 ownerInformation=Owner Information
 visitDate=Visit Date
diff --git a/src/main/resources/messages/messages_de.properties b/src/main/resources/messages/messages_de.properties
index a4698d3..e9918db 100644
--- a/src/main/resources/messages/messages_de.properties
+++ b/src/main/resources/messages/messages_de.properties
@@ -41,6 +41,7 @@ date=Datum
 description=Beschreibung
 new=Neu
 addVisit=Besuch hinzufügen
+correctVisit=Besuch korrigieren
 editPet=Haustier bearbeiten
 ownerInformation=Besitzerinformationen
 visitDate=Besuchsdatum
diff --git a/src/main/resources/messages/messages_es.properties b/src/main/resources/messages/messages_es.properties
index 9e3c293..1c3f934 100644
--- a/src/main/resources/messages/messages_es.properties
+++ b/src/main/resources/messages/messages_es.properties
@@ -41,6 +41,7 @@ date=Fecha
 description=Descripción
 new=Nuevo
 addVisit=Agregar visita
+correctVisit=Corregir visita
 editPet=Editar mascota
 ownerInformation=Información del propietario
 visitDate=Fecha de visita
diff --git a/src/main/resources/messages/messages_fa.properties b/src/main/resources/messages/messages_fa.properties
index 2260298..cc2a059 100644
--- a/src/main/resources/messages/messages_fa.properties
+++ b/src/main/resources/messages/messages_fa.properties
@@ -41,6 +41,7 @@ date=تاریخ
 description=توضیحات
 new=جدید
 addVisit=افزودن ویزیت
+correctVisit=اصلاح ویزیت
 editPet=ویرایش حیوان خانگی
 ownerInformation=اطلاعات مالک
 visitDate=تاریخ ویزیت
diff --git a/src/main/resources/messages/messages_hi.properties b/src/main/resources/messages/messages_hi.properties
index 8a22cc1..2d62fd3 100644
--- a/src/main/resources/messages/messages_hi.properties
+++ b/src/main/resources/messages/messages_hi.properties
@@ -43,6 +43,7 @@ date=\u0924\u093E\u0930\u0940\u0916
 description=\u0935\u093F\u0935\u0930\u0923
 new=\u0928\u092F\u093E
 addVisit=\u092F\u093E\u0924\u094D\u0930\u093E \u091C\u094B\u0921\u093C\u0947\u0902
+correctVisit=\u092F\u093E\u0924\u094D\u0930\u093E \u0938\u0941\u0927\u093E\u0930\u0947\u0902
 editPet=\u092A\u093E\u0932\u0924\u0942 \u0938\u0902\u092A\u093E\u0926\u093F\u0924 \u0915\u0930\u0947\u0902
 ownerInformation=\u092E\u093E\u0932\u093F\u0915 \u0915\u0940 \u091C\u093E\u0928\u0915\u093E\u0930\u0940
 visitDate=\u092F\u093E\u0924\u094D\u0930\u093E \u0915\u0940 \u0924\u093E\u0930\u0940\u0916
diff --git a/src/main/resources/messages/messages_ja.properties b/src/main/resources/messages/messages_ja.properties
index e60d875..72bb328 100644
--- a/src/main/resources/messages/messages_ja.properties
+++ b/src/main/resources/messages/messages_ja.properties
@@ -43,6 +43,7 @@ date=日付
 description=説明
 new=新規
 addVisit=診察を追加
+correctVisit=診察を修正
 editPet=ペットを編集
 ownerInformation=オーナー情報
 visitDate=診察日
diff --git a/src/main/resources/messages/messages_ko.properties b/src/main/resources/messages/messages_ko.properties
index b0f9f0d..00fc472 100644
--- a/src/main/resources/messages/messages_ko.properties
+++ b/src/main/resources/messages/messages_ko.properties
@@ -41,6 +41,7 @@ date=날짜
 description=설명
 new=새로운
 addVisit=방문 추가
+correctVisit=방문 수정
 editPet=반려동물 수정
 ownerInformation=소유자 정보
 visitDate=방문 날짜
diff --git a/src/main/resources/messages/messages_pt.properties b/src/main/resources/messages/messages_pt.properties
index c2efd77..0f78b56 100644
--- a/src/main/resources/messages/messages_pt.properties
+++ b/src/main/resources/messages/messages_pt.properties
@@ -41,6 +41,7 @@ date=Data
 description=Descrição
 new=Novo
 addVisit=Adicionar visita
+correctVisit=Corrigir visita
 editPet=Editar animal
 ownerInformation=Informações do proprietário
 visitDate=Data da visita
diff --git a/src/main/resources/messages/messages_ru.properties b/src/main/resources/messages/messages_ru.properties
index f667057..ec1a082 100644
--- a/src/main/resources/messages/messages_ru.properties
+++ b/src/main/resources/messages/messages_ru.properties
@@ -41,6 +41,7 @@ date=Дата
 description=Описание
 new=Новый
 addVisit=Добавить визит
+correctVisit=Исправить визит
 editPet=Редактировать питомца
 ownerInformation=Информация о владельце
 visitDate=Дата визита
diff --git a/src/main/resources/messages/messages_tr.properties b/src/main/resources/messages/messages_tr.properties
index 9b1e9fa..43034dc 100644
--- a/src/main/resources/messages/messages_tr.properties
+++ b/src/main/resources/messages/messages_tr.properties
@@ -41,6 +41,7 @@ date=Tarih
 description=Açıklama
 new=Yeni
 addVisit=Ziyaret Ekle
+correctVisit=Ziyareti Düzelt
 editPet=Evcil Hayvanı Düzenle
 ownerInformation=Sahip Bilgileri
 visitDate=Ziyaret Tarihi
diff --git a/src/main/resources/templates/pets/createOrUpdateVisitForm.html b/src/main/resources/templates/pets/createOrUpdateVisitForm.html
index 4f03e12..3612249 100644
--- a/src/main/resources/templates/pets/createOrUpdateVisitForm.html
+++ b/src/main/resources/templates/pets/createOrUpdateVisitForm.html
@@ -36,7 +36,8 @@
     <div class="form-group">
       <div class="col-sm-offset-2 col-sm-10">
         <input type="hidden" name="petId" th:value="${pet.id}" />
-        <button class="btn btn-primary" type="submit" th:text="#{addVisit}">Add Visit</button>
+        <button th:with="text=${visit['new']} ? #{addVisit} : #{correctVisit}" class="btn btn-primary" type="submit"
+          th:text="${text}">Add Visit</button>
       </div>
     </div>
   </form>
```

</details>

<details>
<summary>Docs diff</summary>

```diff
diff --git a/docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md b/docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md
index 3adf8aa..a90a8bc 100644
--- a/docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md
+++ b/docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md
@@ -1,6 +1,6 @@
 # Deleting Records and Amending Booked Visits Are Deliberately Out of Scope
 
-**Status:** Accepted
+**Status:** Accepted. NG-5 amended by [Correcting a Booked Visit Is In Scope; Cancelling One Stays Out](2026-12-18-non-goal-visit-correction.md).
 
 ## Context
 
diff --git a/docs/adr/2026-12-18-non-goal-visit-correction.md b/docs/adr/2026-12-18-non-goal-visit-correction.md
new file mode 100644
index 0000000..71d9ff0
--- /dev/null
+++ b/docs/adr/2026-12-18-non-goal-visit-correction.md
@@ -0,0 +1,36 @@
+# Correcting a Booked Visit Is In Scope; Cancelling One Stays Out
+
+**Status:** Accepted. Amends the NG-5 half of [Deleting Records and Amending Booked Visits Are Deliberately Out of Scope](2026-08-08-non-goal-deletion-and-visit-amendment.md).
+
+## Context
+
+NG-5 declined changing or cancelling a visit once booked, and the 2026-08-08 ADR confirmed the row as deliberate. That ADR requires an explicit owner decision at intake before either row narrows.
+
+Staff can book a visit but cannot fix a wrong date or description afterwards. The owner recorded that decision at intake on 2026-12-18:
+
+> Non-goal NG-5 is narrowed: cancelling a booked visit stays out of scope, but correcting its date and description is now in.
+
+## Options Considered
+
+1. **Keep NG-5 whole.** Rejected by the owner's decision: a booked visit with a wrong date or description stays wrong.
+2. **Retire NG-5.** Rejected: the owner keeps cancellation out of scope.
+3. **Narrow NG-5 to cancellation** (chosen).
+
+## Decision
+
+Correcting a booked visit's date and description is in scope, as [REQ-VIS-003](../prd.md#req-vis-003). Cancelling a booked visit stays out of scope under NG-5. Deleting a visit stays out of scope under NG-4.
+
+The correction reaches staff by its address alone; the owner's record gains no way into it. A visible entry point is a separate request.
+
+## Consequences
+
+- A visit's date and description are no longer fixed once booked. The visit keeps no record of its earlier values.
+- A correction meets the same rules as a booking, so a past visit can only move to a future date. Whether that is intended is an open question in the PRD.
+- NG-4 and the cancellation half of NG-5 stand as the 2026-08-08 ADR decided them.
+
+## Implementation
+
+**Non-goal:** NG-5
+
+- [PRD Non-Goals](../prd.md#non-goals) — the narrowed NG-5 row.
+- [PRD Visits](../prd.md#req-vis-003) — the correction requirement.
diff --git a/docs/adr/README.md b/docs/adr/README.md
index d485a86..2e8264a 100644
--- a/docs/adr/README.md
+++ b/docs/adr/README.md
@@ -69,6 +69,7 @@ A non-goal ADR records a *product* decision not to build something — distinct
 | 2026-07-31 | [Feature-Package Organization Without a Service Layer](2026-07-31-feature-package-organization.md) | Accepted |
 | 2026-07-31 | [Database-Enforced Pet Name Uniqueness Within an Owner](2026-07-31-database-enforced-pet-name-uniqueness.md) | Accepted |
 | 2026-07-31 | [Dual Gradle and Maven Build Definitions](2026-07-31-dual-gradle-and-maven-builds.md) | Accepted |
-| 2026-08-08 | [Deleting Records and Amending Booked Visits Are Deliberately Out of Scope](2026-08-08-non-goal-deletion-and-visit-amendment.md) | Accepted |
+| 2026-08-08 | [Deleting Records and Amending Booked Visits Are Deliberately Out of Scope](2026-08-08-non-goal-deletion-and-visit-amendment.md) | Accepted; NG-5 amended by the 2026-12-18 non-goal ADR |
 | 2026-11-30 | [Scoped Exception for Framework-Mapped Persistence Entities](2026-11-30-scoped-exception-for-persistence-entities.md) | Accepted |
 | 2026-11-30 | [Demonstration Framing and the Security Baseline](2026-11-30-demonstration-framing-and-security-baseline.md) | Accepted |
+| 2026-12-18 | [Correcting a Booked Visit Is In Scope; Cancelling One Stays Out](2026-12-18-non-goal-visit-correction.md) | Accepted |
diff --git a/docs/prd.md b/docs/prd.md
index ac8039a..e238a6f 100644
--- a/docs/prd.md
+++ b/docs/prd.md
@@ -32,7 +32,7 @@ What the framing does not settle is whether each individual behavior was intende
 
 <!-- Declined scope with the reason it was declined; never silently dropped. A non-goal ADR records the path to each decision. The first REQ id on a row is the declined one; a later id names a successor, which stays open. -->
 
-> **One reason covers this table, and it is narrower than it looks.** The demonstration framing confirmed 2026-07-31 (G-1) makes scope a function of what a reader must see. A capability that would add breadth without teaching anything new about the stack is out. That reason genuinely explains each row, but it was supplied *after* the rows were derived from absence. It is therefore a framing applied to observed gaps, not a decision recorded at the time. Two rows have since been decided: NG-4 and NG-5 are confirmed deliberate (2026-08-08) — [the non-goal ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) records the decision. For every other row, whether it was deliberately declined, deferred, or never considered is still unknown, and remains part of the open consultation.
+> **One reason covers this table, and it is narrower than it looks.** The demonstration framing confirmed 2026-07-31 (G-1) makes scope a function of what a reader must see. A capability that would add breadth without teaching anything new about the stack is out. That reason genuinely explains each row, but it was supplied *after* the rows were derived from absence. It is therefore a framing applied to observed gaps, not a decision recorded at the time. Two rows have since been decided: NG-4 and NG-5 are confirmed deliberate (2026-08-08) — [the non-goal ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) records the decision. NG-5 is since narrowed to cancellation (2026-12-18), as [its own non-goal ADR](adr/2026-12-18-non-goal-visit-correction.md) records. For every other row, whether it was deliberately declined, deferred, or never considered is still unknown, and remains part of the open consultation.
 
 | ID | Non-Goal | Rationale |
 |----|----------|-----------|
@@ -40,7 +40,7 @@ What the framing does not settle is whether each individual behavior was intende
 | NG-2 | Managing veterinarians or their specialties through the application | The veterinarian directory demonstrates reading and presenting a cached collection; adding write flows would repeat what the owner and pet capabilities already teach |
 | NG-3 | Managing the list of pet types through the application | Same reason as NG-2 — pet types demonstrate a constrained reference list, and a maintenance UI adds no new pattern |
 | NG-4 | Deleting an owner, a pet, or a visit | Cascading deletion across an aggregate raises questions a reference sample would have to answer at length without illustrating anything the create and update flows do not. Confirmed deliberate 2026-08-08 — [ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) |
-| NG-5 | Changing or cancelling a visit once booked | Booking already demonstrates validation against a date boundary; amendment would add lifecycle state the sample deliberately has none of. Confirmed deliberate 2026-08-08 — [ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) |
+| NG-5 | Cancelling a visit once booked | Booking already demonstrates validation against a date boundary; cancellation would add lifecycle state the sample deliberately has none of. Confirmed deliberate 2026-08-08, narrowed to cancellation 2026-12-18 — [ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) · [ADR](adr/2026-12-18-non-goal-visit-correction.md) |
 | NG-6 | Assigning a veterinarian to a visit, or any scheduling and availability | Scheduling is a domain of its own. Including it would make the sample about calendars rather than about the stack |
 | NG-7 | Billing, invoicing, and payment | A second bounded context, with money and its own correctness demands, in a sample sized to be read in one sitting |
 | NG-8 | Clinical records beyond a visit's one-line description | The description field demonstrates the association; richer clinical data would add domain depth without adding a pattern |
@@ -100,19 +100,25 @@ Each pet is recorded against exactly one owner, with a name and a birth date. It
 
 ### Visits
 
-<a id="req-vis-001"></a><a id="req-vis-002"></a>
+<a id="req-vis-001"></a><a id="req-vis-002"></a><a id="req-vis-003"></a>
 
-A visit is booked against a particular pet and carries the date it is for and a short description of what it is for `[REQ-VIS-001]`. When booking, the pet's earlier visits are shown alongside, so whoever is booking can see what has already been done `[REQ-VIS-002]`.
+A visit is booked against a particular pet and carries the date it is for and a short description of what it is for `[REQ-VIS-001]`. When booking, the pet's earlier visits are shown alongside, so whoever is booking can see what has already been done `[REQ-VIS-002]`. A booked visit's date and description can be corrected under the same rules as booking. The correction changes that visit rather than adding another `[REQ-VIS-003]`. The correction is reached by its address alone; the owner's record offers no way into it.
 
 **Done when:**
 - `[REQ-VIS-001]` given a pet, when a description and a date later than today are supplied, then the visit is recorded and the booking is confirmed.
 - `[REQ-VIS-001]` given a blank description, when the visit is submitted, then the booking is refused and the description is named.
 - `[REQ-VIS-001]` given a date of today or earlier, when the visit is submitted, then the booking is refused and the date is named.
 - `[REQ-VIS-002]` given a pet with earlier visits, when a new visit is being booked, then those earlier visits are shown with their dates and descriptions.
+- `[REQ-VIS-003]` given a booked visit, when its correction is opened, then the visit form shows that visit's current date and description.
+- `[REQ-VIS-003]` given a booked visit, when a description and a date later than today are submitted as its correction, then that visit is updated, the pet gains no other visit, and the owner's record is shown.
+- `[REQ-VIS-003]` given a blank description, when a correction is submitted, then the correction is refused, the description is named, and the visit is unchanged.
+- `[REQ-VIS-003]` given a date of today or earlier, when a correction is submitted, then the correction is refused, the date is named, and the visit is unchanged.
 
 **Edge cases:**
 1. Booking a visit for a pet that does not belong to the named owner is refused.
 2. The date offered by default is the earliest date that would be accepted.
+3. Correcting a visit that does not exist, or that belongs to a different pet, is refused.
+4. Correcting a visit of a pet that does not belong to the named owner is refused.
 
 **Design:** [system-design.md#contracts](system-design.md#contracts)
 
@@ -185,3 +191,5 @@ The system opens on a landing page, and every page carries navigation to the own
 - **Is a visit really unrelated to a veterinarian?** Nothing connects the two, which makes the veterinarian directory a standalone page rather than part of the clinical workflow.
 - **Are the seeded pet types and specialties the real lists,** or placeholders?
 - **Does the project hold goals beyond being a reference sample?** G-2 is unfilled.
+- **Should a past visit be correctable without moving its date forward?** `REQ-VIS-003` applies the booking rules, so a correction always carries a date later than today.
+- **Should the owner's record link to a visit's correction?** Today the correction is reached by its address alone.
diff --git a/docs/system-design.md b/docs/system-design.md
index 06598e0..54aa8b4 100644
--- a/docs/system-design.md
+++ b/docs/system-design.md
@@ -77,7 +77,7 @@ An `Implements` value of `—` marks a contract serving no single requirement. T
 
 **One requirement has no contract.** `REQ-LANG-002` — no hard-coded user-facing text, and no partly translated language — is a property of the message bundles and templates, not of any type. It is enforced at build time by a test that walks the templates and compares every bundle's keys. The guarantee lives in the test and the resources; nothing in the Contracts table can carry it.
 
-**Invariants the rows cannot carry.** `Owner` is the aggregate entry point for the owner feature: `Pet` and `Visit` are persisted only through cascade from `Owner`, and no repository exists for either. `Vets` is a serialization wrapper that exists to give the vet list a single root element for content negotiation; it is not a persisted entity. `PetTypeFormatter` and `PetValidator` are Spring MVC binding and validation extension points, not domain services — `PetValidator` is instantiated directly per data binder rather than injected.
+**Invariants the rows cannot carry.** `Owner` is the aggregate entry point for the owner feature: `Pet` and `Visit` are persisted only through cascade from `Owner`, and no repository exists for either. A correction updates an existing `Visit` in place through that cascade; only the booking routes attach a new `Visit` to a pet. `Vets` is a serialization wrapper that exists to give the vet list a single root element for content negotiation; it is not a persisted entity. `PetTypeFormatter` and `PetValidator` are Spring MVC binding and validation extension points, not domain services — `PetValidator` is instantiated directly per data binder rather than injected.
 
 | Contract | Purpose | Source | Implements |
 |----------|---------|--------|------------|
@@ -86,15 +86,15 @@ An `Implements` value of `—` marks a contract serving no single requirement. T
 | `BaseEntity` | Mapped superclass giving every persisted type a generated identity and a "not yet persisted" test | `src/main/java/org/springframework/samples/petclinic/model/BaseEntity.java` | — |
 | `NamedEntity` | Mapped superclass adding a validated name to `BaseEntity` | `src/main/java/org/springframework/samples/petclinic/model/NamedEntity.java` | — |
 | `Person` | Mapped superclass adding validated first and last names to `BaseEntity` | `src/main/java/org/springframework/samples/petclinic/model/Person.java` | — |
-| `Owner` | Persisted owner; owns its pets by cascade and is the entry point for adding a visit to one of them | `src/main/java/org/springframework/samples/petclinic/owner/Owner.java` | REQ-OWN-001, REQ-OWN-003, REQ-PET-002, REQ-VIS-001 |
-| `Pet` | Persisted pet; owns its visits by cascade and references its pet type | `src/main/java/org/springframework/samples/petclinic/owner/Pet.java` | REQ-PET-001, REQ-OWN-003, REQ-VIS-002 |
+| `Owner` | Persisted owner; owns its pets by cascade and is the entry point for adding a visit to one of them | `src/main/java/org/springframework/samples/petclinic/owner/Owner.java` | REQ-OWN-001, REQ-OWN-003, REQ-PET-002, REQ-VIS-001, REQ-VIS-003 |
+| `Pet` | Persisted pet; owns its visits by cascade, finds one of them by identity, and references its pet type | `src/main/java/org/springframework/samples/petclinic/owner/Pet.java` | REQ-PET-001, REQ-OWN-003, REQ-VIS-002, REQ-VIS-003 |
 | `PetType` | Persisted lookup value classifying a pet | `src/main/java/org/springframework/samples/petclinic/owner/PetType.java` | REQ-PET-001 |
-| `Visit` | Persisted dated record of a pet's visit; defaults its date forward on construction | `src/main/java/org/springframework/samples/petclinic/owner/Visit.java` | REQ-VIS-001 |
-| `OwnerRepository` | Spring Data JPA repository for owners; the sole write path for the owner–pet–visit graph. Supports prefix search by last name with paging | `src/main/java/org/springframework/samples/petclinic/owner/OwnerRepository.java` | REQ-OWN-001, REQ-OWN-002, REQ-OWN-003, REQ-OWN-004, REQ-PET-001, REQ-VIS-001 |
+| `Visit` | Persisted dated record of a pet's visit; defaults its date forward on construction | `src/main/java/org/springframework/samples/petclinic/owner/Visit.java` | REQ-VIS-001, REQ-VIS-003 |
+| `OwnerRepository` | Spring Data JPA repository for owners; the sole write path for the owner–pet–visit graph. Supports prefix search by last name with paging | `src/main/java/org/springframework/samples/petclinic/owner/OwnerRepository.java` | REQ-OWN-001, REQ-OWN-002, REQ-OWN-003, REQ-OWN-004, REQ-PET-001, REQ-VIS-001, REQ-VIS-003 |
 | `PetTypeRepository` | Spring Data JPA repository for pet types, returning them in name order | `src/main/java/org/springframework/samples/petclinic/owner/PetTypeRepository.java` | REQ-PET-001 |
 | `OwnerController` | Server-rendered owner workflows: create, edit, search with paging, and detail | `src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java` | REQ-OWN-001, REQ-OWN-002, REQ-OWN-003, REQ-OWN-004 |
 | `PetController` | Server-rendered pet workflows nested under an owner: create and edit, including duplicate-name and future-birth-date rejection | `src/main/java/org/springframework/samples/petclinic/owner/PetController.java` | REQ-PET-001, REQ-PET-002, REQ-PET-003, REQ-PET-004 |
-| `VisitController` | Server-rendered visit booking for a pet, rejecting non-future dates | `src/main/java/org/springframework/samples/petclinic/owner/VisitController.java` | REQ-VIS-001, REQ-VIS-002 |
+| `VisitController` | Server-rendered visit booking and correction for a pet, rejecting non-future dates on both. Binds only a visit's date and description | `src/main/java/org/springframework/samples/petclinic/owner/VisitController.java` | REQ-VIS-001, REQ-VIS-002, REQ-VIS-003 |
 | `PetTypeFormatter` | Spring MVC formatter translating between a pet type and its display name during form binding | `src/main/java/org/springframework/samples/petclinic/owner/PetTypeFormatter.java` | REQ-PET-001 |
 | `PetValidator` | Spring `Validator` enforcing the required-field and name-length rules for pet forms that bean validation does not cover | `src/main/java/org/springframework/samples/petclinic/owner/PetValidator.java` | REQ-PET-001 |
 | `Vet` | Persisted veterinarian; exposes specialties sorted by name | `src/main/java/org/springframework/samples/petclinic/vet/Vet.java` | REQ-VET-001 |
@@ -123,6 +123,7 @@ Open sessions are not held across view rendering (`spring.jpa.open-in-view` is d
 
 | Data set or path | Realistic size | Growth | Access pattern | Form |
 |------------------|----------------|--------|----------------|------|
+| One pet's visits, finding a visit by identity | Unrecorded, treated as bounded | One per booking | Request-private: loaded eagerly with the owner graph | Linear scan of the pet's visit collection; simplest readable form |
 <!-- One row per collection or path that scales with use: rows, requests per second, payload size. Access pattern: request-private, shared read-mostly, shared read-write. Form: the structure or algorithm chosen. On a hot path it carries its time and space bound with its kind (worst-case, average, amortized). A hand-written one, or a measured claim, links its ADR. -->
 
 - **Hot paths:** <!-- the request or batch paths where latency or throughput is a requirement, with the figure -->
@@ -172,7 +173,7 @@ Before adding a dependency, verify:
 
 > **Provenance: derived from code, partly confirmed.** This section describes the application's observed security posture. It records what is there. The demonstration framing (confirmed 2026-07-31) makes the posture the review baseline — [ADR: Demonstration Framing and the Security Baseline](adr/2026-11-30-demonstration-framing-and-security-baseline.md). No single observation is confirmed as intended.
 
-- **Inputs it processes:** HTTP form submissions and query parameters for owner, pet, and visit workflows. Path variables carrying owner and pet identifiers. A locale-selection request parameter. Environment variables supplying the datasource credentials under the MySQL and PostgreSQL profiles. SQL schema and seed scripts read from the classpath at startup.
+- **Inputs it processes:** HTTP form submissions and query parameters for owner, pet, and visit workflows. Path variables carrying owner, pet, and visit identifiers. A locale-selection request parameter. Environment variables supplying the datasource credentials under the MySQL and PostgreSQL profiles. SQL schema and seed scripts read from the classpath at startup.
 - **Outputs it produces:** server-rendered HTML pages via Thymeleaf; a serialized veterinarian collection on a second veterinarian route; Spring Boot Actuator endpoints.
 - **External services it connects to:** exactly one relational database — embedded H2 by default, or MySQL or PostgreSQL when the matching profile is active. No outbound HTTP calls, no message broker, no third-party API.
 - **Credential handling:** database credentials are read from environment variables in the MySQL and PostgreSQL profile files. Each carries a **committed plaintext fallback default**, used whenever the variable is unset. The same credentials appear in plaintext in `docker-compose.yml`; the Kubernetes database manifest commits its own plaintext pair. The compose file additionally starts MySQL with an empty root password and `MYSQL_ALLOW_EMPTY_PASSWORD` enabled. There is no secret store integration in the application itself; the Kubernetes manifest mounts a binding secret into the container.
@@ -188,7 +189,7 @@ Before adding a dependency, verify:
 |--------|--------------|------------|
 | Unauthenticated data modification | Any HTTP client POSTs to the owner, pet, or visit creation and edit routes | **None observed.** No authentication, authorization, or CSRF protection exists anywhere in the codebase |
 | Sensitive operational disclosure | All actuator endpoints are exposed over HTTP by configuration | **None observed** beyond the source comment restricting the setting to development and testing |
-| Mass assignment / identifier tampering via form binding | Attacker submits an `id` field alongside legitimate form fields | Every controller's data binder explicitly disallows `id` and nested `id` binding; owner edit additionally rejects a form/URL identifier mismatch |
+| Mass assignment / identifier tampering via form binding | Attacker submits an `id` field alongside legitimate form fields | Every controller's data binder explicitly disallows `id` and nested `id` binding; owner edit additionally rejects a form/URL identifier mismatch. The visit binder also allows only the date and description |
 | SQL injection | User-supplied search text and identifiers reach the database | Data access is exclusively through Spring Data JPA derived queries and one static JPQL query; no string-concatenated SQL exists in production code |
 | Cross-site scripting through rendered user data | Owner, pet, and visit fields are echoed into HTML pages | Thymeleaf escapes expression output by default; the application does not disable it |
 | Duplicate pet name for one owner under concurrent submission | Two simultaneous create requests for the same owner and pet name | A database uniqueness constraint on owner plus pet name in all three vendor schemas, so exactly one write wins on every vendor. A concurrency test asserts this. The controller's conversion of the violation into a field error is vendor-dependent and does not hold under MySQL — see [Known Defects](#known-defects). Integrity is enforced regardless; only the presentation of the refusal differs |
diff --git a/docs/ubiquitous-language.md b/docs/ubiquitous-language.md
index a4f9771..3eff4d5 100644
--- a/docs/ubiquitous-language.md
+++ b/docs/ubiquitous-language.md
@@ -48,6 +48,8 @@
 
 **Visit**: A dated record of one Pet's appointment at the clinic, carrying a short description of what the appointment was for. Relationships: A Visit belongs to exactly one Pet. Seeded descriptions are "rabies shot", "neutered", and "spayed". Avoid: Appointment, Booking, Consultation, Treatment.
 
+**Correction**: A change to a booked Visit's date or description that replaces the earlier values on that same Visit. Relationships: A Correction applies to exactly one Visit and leaves that Visit's Pet with the same number of Visits. Cancelling a Visit is not a Correction. Avoid: Amendment, Edit, Reschedule.
+
 **Veterinarian**: A clinician the clinic employs, listed publicly with the specialties they hold. Relationships: A Veterinarian holds zero or more Specialties; a Specialty is held by zero or more Veterinarians. A Veterinarian is not linked to a Visit. Avoid: Doctor, Clinician, Surgeon. **"Vet" is the accepted short form in code and page text; "Veterinarian" is the term for prose.**
 
 **Specialty**: A named field of veterinary practice that a Veterinarian holds. Relationships: A Specialty is held by zero or more Veterinarians. The seeded list is radiology, surgery, and dentistry. Avoid: Skill, Qualification, Discipline.
```

</details>

<details>
<summary>Tests added (10)</summary>

- `PetTests.thePetsVisitLookupShouldFindTheVisitWithTheGivenId`
- `PetTests.thePetsVisitLookupShouldFindNothingForAnIdNotAmongItsVisits`
- `VisitControllerTests.theVisitCorrectionFormShouldShowTheBookedVisitsCurrentDateAndDescription`
- `VisitControllerTests.theVisitCorrectionShouldUpdateThatVisitWithoutAddingAnother`
- `VisitControllerTests.theVisitCorrectionShouldEndOnTheOwnersRecord`
- `VisitControllerTests.theVisitCorrectionShouldBeRefusedWithoutADescription`
- `VisitControllerTests.theVisitCorrectionShouldBeRefusedForADateOfToday`
- `VisitControllerTests.theVisitCorrectionShouldBindNothingButTheVisitsDateAndDescription`
- `VisitControllerTests.theVisitCorrectionShouldBeRefusedForAnUnknownVisit`
- `VisitControllerTests.theVisitCorrectionShouldBeRefusedForAPetOfAnotherOwner`

</details>

Full patch: [r1](runs/v0.7.1/2026-12-18-visit-edit-r1/README.md), section "Change".

</details>

<details>
<summary><b>Codex CLI r1</b> — 14 code files +74 · 5 docs +48 · 9 tests</summary>

| File | Change | Functions and mappings |
|---|---|---|
| `owner/Pet.java` | modified, +5 | `findVisit` |
| `owner/Visit.java` | modified, +4 | `hasFutureDate` |
| `owner/VisitController.java` | modified, +52 −36 | `setAllowedFields`, `loadPet`, `initEditVisitForm` (`GET /owners/{ownerId}/pets/{petId}/visits/{visitId}/edit`), `bookedVisit`, `processEditVisitForm` (`POST /owners/{ownerId}/pets/{petId}/visits/{visitId}/edit`), `initNewVisitForm` (`GET /owners/{ownerId}/pets/{petId}/visits/new`), `processNewVisitForm` (`POST /owners/{ownerId}/pets/{petId}/visits/new`), `hasVisitErrors` |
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
| `pets/createOrUpdateVisitForm.html` | modified, +3 −3 |  |

| Doc | Change | What was added |
|---|---|---|
| `docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md` | +1 −1 |  |
| `docs/adr/2026-12-19-non-goal-visit-cancellation.md` | new, +28 | new decision record, section `Staff Can Correct a Booked Visit but Cannot Cancel It`, section `Context`, section `Options Considered` |
| `docs/adr/README.md` | +2 −1 |  |
| `docs/prd.md` | +10 −5 | `REQ-VIS-003` |
| `docs/system-design.md` | +7 −6 | `REQ-VIS-003` |

<details>
<summary>Code diff</summary>

```diff
diff --git a/src/main/java/org/springframework/samples/petclinic/owner/Pet.java b/src/main/java/org/springframework/samples/petclinic/owner/Pet.java
index 4f8409e..0b78f82 100644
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
 
+	Optional<Visit> findVisit(Integer visitId) {
+		return this.visits.stream().filter(visit -> visitId.equals(visit.getId())).findFirst();
+	}
+
 	public void addVisit(Visit visit) {
 		getVisits().add(visit);
 	}
diff --git a/src/main/java/org/springframework/samples/petclinic/owner/Visit.java b/src/main/java/org/springframework/samples/petclinic/owner/Visit.java
index 3bb78e8..3558731 100644
--- a/src/main/java/org/springframework/samples/petclinic/owner/Visit.java
+++ b/src/main/java/org/springframework/samples/petclinic/owner/Visit.java
@@ -49,6 +49,10 @@ public class Visit extends BaseEntity {
 		this.date = LocalDate.now().plusDays(1);
 	}
 
+	boolean hasFutureDate(LocalDate today) {
+		return this.date != null && this.date.isAfter(today);
+	}
+
 	public LocalDate getDate() {
 		return this.date;
 	}
diff --git a/src/main/java/org/springframework/samples/petclinic/owner/VisitController.java b/src/main/java/org/springframework/samples/petclinic/owner/VisitController.java
index b8b2700..e2cbdaa 100644
--- a/src/main/java/org/springframework/samples/petclinic/owner/VisitController.java
+++ b/src/main/java/org/springframework/samples/petclinic/owner/VisitController.java
@@ -15,10 +15,12 @@
  */
 package org.springframework.samples.petclinic.owner;
 
+import jakarta.validation.Valid;
+
 import java.time.LocalDate;
 import java.util.Map;
-import java.util.Optional;
 
+import org.springframework.http.HttpStatus;
 import org.springframework.stereotype.Controller;
 import org.springframework.validation.BindingResult;
 import org.springframework.web.bind.WebDataBinder;
@@ -28,7 +30,7 @@ import org.springframework.web.bind.annotation.ModelAttribute;
 import org.springframework.web.bind.annotation.PathVariable;
 import org.springframework.web.bind.annotation.PostMapping;
 
-import jakarta.validation.Valid;
+import org.springframework.web.server.ResponseStatusException;
 import org.springframework.web.servlet.mvc.support.RedirectAttributes;
 
 /**
@@ -48,36 +50,50 @@ class VisitController {
 		this.owners = owners;
 	}
 
-	@InitBinder
-	public void setAllowedFields(WebDataBinder dataBinder) {
+	@InitBinder("visit")
+	public void setAllowedFields(WebDataBinder dataBinder, @PathVariable(required = false) Integer visitId) {
+		if (visitId != null) {
+			dataBinder.setRequiredFields("date");
+		}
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
-		Optional<Owner> optionalOwner = owners.findById(ownerId);
-		Owner owner = optionalOwner.orElseThrow(() -> new IllegalArgumentException(
-				"Owner not found with id: " + ownerId + ". Please ensure the ID is correct "));
-
-		Pet pet = owner.getPet(petId);
+	@ModelAttribute
+	public void loadPet(@PathVariable int ownerId, @PathVariable int petId, Map<String, Object> model) {
+		var owner = owners.findById(ownerId).orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND));
+		var pet = owner.getPet(petId);
 		if (pet == null) {
-			throw new IllegalArgumentException(
-					"Pet with id " + petId + " not found for owner with id " + ownerId + ".");
+			throw new ResponseStatusException(HttpStatus.NOT_FOUND);
 		}
 		model.put("pet", pet);
 		model.put("owner", owner);
+	}
+
+	@GetMapping("/owners/{ownerId}/pets/{petId}/visits/{visitId}/edit")
+	public String initEditVisitForm(@ModelAttribute(binding = false) Pet pet, @PathVariable int visitId,
+			Map<String, Object> model) {
+		model.put("visit", bookedVisit(pet, visitId));
+		return "pets/createOrUpdateVisitForm";
+	}
 
-		Visit visit = new Visit();
-		pet.addVisit(visit);
-		return visit;
+	private Visit bookedVisit(Pet pet, int visitId) {
+		return pet.findVisit(visitId).orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND));
+	}
+
+	@PostMapping("/owners/{ownerId}/pets/{petId}/visits/{visitId}/edit")
+	public String processEditVisitForm(@ModelAttribute(binding = false) Owner owner,
+			@ModelAttribute(binding = false) Pet pet, @PathVariable int visitId, @Valid Visit visit,
+			BindingResult result) {
+		var booked = bookedVisit(pet, visitId);
+		if (hasVisitErrors(visit, result)) {
+			visit.setId(booked.getId());
+			return "pets/createOrUpdateVisitForm";
+		}
+		booked.setDate(visit.getDate());
+		booked.setDescription(visit.getDescription());
+		owners.save(owner);
+		return "redirect:/owners/{ownerId}";
 	}
 
 	@ModelAttribute("minVisitDate")
@@ -85,23 +101,16 @@ class VisitController {
 		return LocalDate.now().plusDays(1);
 	}
 
-	// Spring MVC calls method loadPetWithVisit(...) before initNewVisitForm is
-	// called
 	@GetMapping("/owners/{ownerId}/pets/{petId}/visits/new")
-	public String initNewVisitForm() {
+	public String initNewVisitForm(Map<String, Object> model) {
+		model.put("visit", new Visit());
 		return "pets/createOrUpdateVisitForm";
 	}
 
-	// Spring MVC calls method loadPetWithVisit(...) before processNewVisitForm is
-	// called
 	@PostMapping("/owners/{ownerId}/pets/{petId}/visits/new")
-	public String processNewVisitForm(@ModelAttribute Owner owner, @PathVariable int petId, @Valid Visit visit,
-			BindingResult result, RedirectAttributes redirectAttributes) {
-		if (visit.getDate() != null && !visit.getDate().isAfter(LocalDate.now())) {
-			result.rejectValue("date", "typeMismatch.visitDate");
-		}
-
-		if (result.hasErrors()) {
+	public String processNewVisitForm(@ModelAttribute(binding = false) Owner owner, @PathVariable int petId,
+			@Valid Visit visit, BindingResult result, RedirectAttributes redirectAttributes) {
+		if (hasVisitErrors(visit, result)) {
 			return "pets/createOrUpdateVisitForm";
 		}
 
@@ -111,4 +120,11 @@ class VisitController {
 		return "redirect:/owners/{ownerId}";
 	}
 
+	private boolean hasVisitErrors(Visit visit, BindingResult result) {
+		if (!result.hasFieldErrors("date") && !visit.hasFutureDate(LocalDate.now())) {
+			result.rejectValue("date", "typeMismatch.visitDate");
+		}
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
index 4f03e12..c6bea87 100644
--- a/src/main/resources/templates/pets/createOrUpdateVisitForm.html
+++ b/src/main/resources/templates/pets/createOrUpdateVisitForm.html
@@ -2,10 +2,10 @@
 
 <html xmlns:th="https://www.thymeleaf.org" th:replace="~{fragments/layout :: layout (~{::body},'owners')}">
 
-<body>
+<body th:with="creating=${visit['new']}">
 
   <h2>
-    <th:block th:if="${visit['new']}" th:text="#{new}">New </th:block>
+    <th:block th:if="${creating}" th:text="#{new}">New </th:block>
     Visit
   </h2>
 
@@ -36,7 +36,7 @@
     <div class="form-group">
       <div class="col-sm-offset-2 col-sm-10">
         <input type="hidden" name="petId" th:value="${pet.id}" />
-        <button class="btn btn-primary" type="submit" th:text="#{addVisit}">Add Visit</button>
+        <button class="btn btn-primary" type="submit" th:text="${creating} ? #{addVisit} : #{updateVisit}">Add Visit</button>
       </div>
     </div>
   </form>
```

</details>

<details>
<summary>Docs diff</summary>

```diff
diff --git a/docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md b/docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md
index 3adf8aa..9176122 100644
--- a/docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md
+++ b/docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md
@@ -1,6 +1,6 @@
 # Deleting Records and Amending Booked Visits Are Deliberately Out of Scope
 
-**Status:** Accepted
+**Status:** Accepted for NG-4. [Visit cancellation](2026-12-19-non-goal-visit-cancellation.md) supersedes NG-5.
 
 ## Context
 
diff --git a/docs/adr/2026-12-19-non-goal-visit-cancellation.md b/docs/adr/2026-12-19-non-goal-visit-cancellation.md
new file mode 100644
index 0000000..c6e3309
--- /dev/null
+++ b/docs/adr/2026-12-19-non-goal-visit-cancellation.md
@@ -0,0 +1,28 @@
+# Staff Can Correct a Booked Visit but Cannot Cancel It
+
+**Status:** Accepted
+
+## Context
+
+The [original decision](2026-08-08-non-goal-deletion-and-visit-amendment.md) rules out any change to a booked visit. Staff need to correct a mistaken date or description without adding a second visit to the pet’s record.
+
+## Options Considered
+
+1. **Keep visits immutable.** Staff cannot correct mistakes.
+2. **Allow corrections and cancellations.** Cancellation requires a decision about how a cancelled visit appears in the pet’s history.
+3. **Allow corrections alone.** Staff can repair the existing record while keeping the visit booked.
+
+## Decision
+
+NG-5 excludes cancellation alone. Correcting a date or description preserves the visit and requires no cancellation state. This decision supersedes only NG-5 in the original decision.
+
+## Consequences
+
+Staff can correct either field under the same rules as a new visit. NG-4 still excludes deletion.
+
+## Implementation
+
+**Non-goal:** NG-5
+
+- [PRD Non-Goals](../prd.md#non-goals)
+- [Visit correction](../prd.md#req-vis-003)
diff --git a/docs/adr/README.md b/docs/adr/README.md
index d485a86..da47f3e 100644
--- a/docs/adr/README.md
+++ b/docs/adr/README.md
@@ -69,6 +69,7 @@ A non-goal ADR records a *product* decision not to build something — distinct
 | 2026-07-31 | [Feature-Package Organization Without a Service Layer](2026-07-31-feature-package-organization.md) | Accepted |
 | 2026-07-31 | [Database-Enforced Pet Name Uniqueness Within an Owner](2026-07-31-database-enforced-pet-name-uniqueness.md) | Accepted |
 | 2026-07-31 | [Dual Gradle and Maven Build Definitions](2026-07-31-dual-gradle-and-maven-builds.md) | Accepted |
-| 2026-08-08 | [Deleting Records and Amending Booked Visits Are Deliberately Out of Scope](2026-08-08-non-goal-deletion-and-visit-amendment.md) | Accepted |
+| 2026-08-08 | [Deleting Records and Amending Booked Visits Are Deliberately Out of Scope](2026-08-08-non-goal-deletion-and-visit-amendment.md) | Accepted for NG-4. [Visit cancellation](2026-12-19-non-goal-visit-cancellation.md) supersedes NG-5. |
 | 2026-11-30 | [Scoped Exception for Framework-Mapped Persistence Entities](2026-11-30-scoped-exception-for-persistence-entities.md) | Accepted |
 | 2026-11-30 | [Demonstration Framing and the Security Baseline](2026-11-30-demonstration-framing-and-security-baseline.md) | Accepted |
+| 2026-12-19 | [Staff Can Correct a Booked Visit but Cannot Cancel It](2026-12-19-non-goal-visit-cancellation.md) | Accepted |
diff --git a/docs/prd.md b/docs/prd.md
index ac8039a..b58d0db 100644
--- a/docs/prd.md
+++ b/docs/prd.md
@@ -32,7 +32,7 @@ What the framing does not settle is whether each individual behavior was intende
 
 <!-- Declined scope with the reason it was declined; never silently dropped. A non-goal ADR records the path to each decision. The first REQ id on a row is the declined one; a later id names a successor, which stays open. -->
 
-> **One reason covers this table, and it is narrower than it looks.** The demonstration framing confirmed 2026-07-31 (G-1) makes scope a function of what a reader must see. A capability that would add breadth without teaching anything new about the stack is out. That reason genuinely explains each row, but it was supplied *after* the rows were derived from absence. It is therefore a framing applied to observed gaps, not a decision recorded at the time. Two rows have since been decided: NG-4 and NG-5 are confirmed deliberate (2026-08-08) — [the non-goal ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) records the decision. For every other row, whether it was deliberately declined, deferred, or never considered is still unknown, and remains part of the open consultation.
+> **One reason covers this table, and it is narrower than it looks.** The demonstration framing confirmed 2026-07-31 (G-1) makes scope a function of what a reader must see. A capability that would add breadth without teaching anything new about the stack is out. That reason genuinely explains each row, but it was supplied *after* the rows were derived from absence. It is therefore a framing applied to observed gaps, not a decision recorded at the time. NG-4 and NG-5 are deliberate exclusions. See the [deletion decision](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) and the [visit cancellation decision](adr/2026-12-19-non-goal-visit-cancellation.md). For every other row, whether it was deliberately declined, deferred, or never considered is still unknown, and remains part of the open consultation.
 
 | ID | Non-Goal | Rationale |
 |----|----------|-----------|
@@ -40,7 +40,7 @@ What the framing does not settle is whether each individual behavior was intende
 | NG-2 | Managing veterinarians or their specialties through the application | The veterinarian directory demonstrates reading and presenting a cached collection; adding write flows would repeat what the owner and pet capabilities already teach |
 | NG-3 | Managing the list of pet types through the application | Same reason as NG-2 — pet types demonstrate a constrained reference list, and a maintenance UI adds no new pattern |
 | NG-4 | Deleting an owner, a pet, or a visit | Cascading deletion across an aggregate raises questions a reference sample would have to answer at length without illustrating anything the create and update flows do not. Confirmed deliberate 2026-08-08 — [ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) |
-| NG-5 | Changing or cancelling a visit once booked | Booking already demonstrates validation against a date boundary; amendment would add lifecycle state the sample deliberately has none of. Confirmed deliberate 2026-08-08 — [ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) |
+| NG-5 | Cancelling a booked visit | **ADR:** [Visit cancellation](adr/2026-12-19-non-goal-visit-cancellation.md) |
 | NG-6 | Assigning a veterinarian to a visit, or any scheduling and availability | Scheduling is a domain of its own. Including it would make the sample about calendars rather than about the stack |
 | NG-7 | Billing, invoicing, and payment | A second bounded context, with money and its own correctness demands, in a sample sized to be read in one sitting |
 | NG-8 | Clinical records beyond a visit's one-line description | The description field demonstrates the association; richer clinical data would add domain depth without adding a pattern |
@@ -100,19 +100,24 @@ Each pet is recorded against exactly one owner, with a name and a birth date. It
 
 ### Visits
 
-<a id="req-vis-001"></a><a id="req-vis-002"></a>
+<a id="req-vis-001"></a><a id="req-vis-002"></a><a id="req-vis-003"></a>
 
-A visit is booked against a particular pet and carries the date it is for and a short description of what it is for `[REQ-VIS-001]`. When booking, the pet's earlier visits are shown alongside, so whoever is booking can see what has already been done `[REQ-VIS-002]`.
+A visit is booked against a particular pet and carries the date it is for and a short description of what it is for `[REQ-VIS-001]`. When booking, the pet's earlier visits are shown alongside, so whoever is booking can see what has already been done `[REQ-VIS-002]`. Staff can correct the date and description of a booked visit through its edit URL `[REQ-VIS-003]`.
 
 **Done when:**
 - `[REQ-VIS-001]` given a pet, when a description and a date later than today are supplied, then the visit is recorded and the booking is confirmed.
 - `[REQ-VIS-001]` given a blank description, when the visit is submitted, then the booking is refused and the description is named.
 - `[REQ-VIS-001]` given a date of today or earlier, when the visit is submitted, then the booking is refused and the date is named.
 - `[REQ-VIS-002]` given a pet with earlier visits, when a new visit is being booked, then those earlier visits are shown with their dates and descriptions.
+- `[REQ-VIS-003]` given a booked visit, when staff open its edit URL, then the visit form shows its current date and description.
+- `[REQ-VIS-003]` given a booked visit, when staff open the owner’s record, then it offers no link to edit the visit.
+- `[REQ-VIS-003]` given a booked visit, when staff submit a description and a future date, then staff return to the owner’s record with the same visit corrected and no extra visit.
+- `[REQ-VIS-003]` given a booked visit, when staff submit a blank description, then the form reappears with a description error and the visit stays unchanged.
+- `[REQ-VIS-003]` given a booked visit, when staff submit today’s date or an earlier date, then the form reappears with a date error and the visit stays unchanged.
 
 **Edge cases:**
 1. Booking a visit for a pet that does not belong to the named owner is refused.
-2. The date offered by default is the earliest date that would be accepted.
+2. When booking a new visit, the date offered by default is the earliest date that would be accepted.
 
 **Design:** [system-design.md#contracts](system-design.md#contracts)
 
diff --git a/docs/system-design.md b/docs/system-design.md
index 06598e0..62be08b 100644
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
+| `VisitController` | Server-rendered visit booking and correction. Each edit request resolves the visit through its owner and pet. Only the visit date and description are editable | `src/main/java/org/springframework/samples/petclinic/owner/VisitController.java` | REQ-VIS-001, REQ-VIS-002, REQ-VIS-003 |
 | `PetTypeFormatter` | Spring MVC formatter translating between a pet type and its display name during form binding | `src/main/java/org/springframework/samples/petclinic/owner/PetTypeFormatter.java` | REQ-PET-001 |
 | `PetValidator` | Spring `Validator` enforcing the required-field and name-length rules for pet forms that bean validation does not cover | `src/main/java/org/springframework/samples/petclinic/owner/PetValidator.java` | REQ-PET-001 |
 | `Vet` | Persisted veterinarian; exposes specialties sorted by name | `src/main/java/org/springframework/samples/petclinic/vet/Vet.java` | REQ-VET-001 |
@@ -123,6 +123,7 @@ Open sessions are not held across view rendering (`spring.jpa.open-in-view` is d
 
 | Data set or path | Realistic size | Growth | Access pattern | Form |
 |------------------|----------------|--------|----------------|------|
+| Visit lookup for correction | Pets per owner and visits per pet unrecorded, treated as bounded | With each pet and visit | Request-private lookup in the loaded owner graph | Linear scans of the owner’s pets and the selected pet’s visits by identifier |
 <!-- One row per collection or path that scales with use: rows, requests per second, payload size. Access pattern: request-private, shared read-mostly, shared read-write. Form: the structure or algorithm chosen. On a hot path it carries its time and space bound with its kind (worst-case, average, amortized). A hand-written one, or a measured claim, links its ADR. -->
 
 - **Hot paths:** <!-- the request or batch paths where latency or throughput is a requirement, with the figure -->
@@ -172,7 +173,7 @@ Before adding a dependency, verify:
 
 > **Provenance: derived from code, partly confirmed.** This section describes the application's observed security posture. It records what is there. The demonstration framing (confirmed 2026-07-31) makes the posture the review baseline — [ADR: Demonstration Framing and the Security Baseline](adr/2026-11-30-demonstration-framing-and-security-baseline.md). No single observation is confirmed as intended.
 
-- **Inputs it processes:** HTTP form submissions and query parameters for owner, pet, and visit workflows. Path variables carrying owner and pet identifiers. A locale-selection request parameter. Environment variables supplying the datasource credentials under the MySQL and PostgreSQL profiles. SQL schema and seed scripts read from the classpath at startup.
+- **Inputs it processes:** HTTP form submissions and query parameters for owner, pet, and visit workflows. Path variables carrying owner, pet, and visit identifiers. A locale-selection request parameter. Environment variables supplying the datasource credentials under the MySQL and PostgreSQL profiles. SQL schema and seed scripts read from the classpath at startup.
 - **Outputs it produces:** server-rendered HTML pages via Thymeleaf; a serialized veterinarian collection on a second veterinarian route; Spring Boot Actuator endpoints.
 - **External services it connects to:** exactly one relational database — embedded H2 by default, or MySQL or PostgreSQL when the matching profile is active. No outbound HTTP calls, no message broker, no third-party API.
 - **Credential handling:** database credentials are read from environment variables in the MySQL and PostgreSQL profile files. Each carries a **committed plaintext fallback default**, used whenever the variable is unset. The same credentials appear in plaintext in `docker-compose.yml`; the Kubernetes database manifest commits its own plaintext pair. The compose file additionally starts MySQL with an empty root password and `MYSQL_ALLOW_EMPTY_PASSWORD` enabled. There is no secret store integration in the application itself; the Kubernetes manifest mounts a binding secret into the container.
```

</details>

<details>
<summary>Tests added (9)</summary>

- `VisitControllerTests.theEditFormShouldShowTheBookedVisit`
- `VisitControllerTests.theEditFormShouldShowTheUpdateButtonInSpanish`
- `VisitControllerTests.theOwnerPageShouldOmitTheVisitEditLink`
- `VisitControllerTests.theCorrectionShouldUpdateTheBookedVisitInPlace`
- `VisitControllerTests.theCorrectionShouldRejectABlankDescription`
- `VisitControllerTests.theCorrectionShouldRejectToday`
- `VisitControllerTests.theCorrectionShouldRejectAnOmittedDate`
- `VisitControllerTests.theCorrectionShouldRefuseAnotherPetsVisit`
- `VisitControllerTests.theVisitDateShouldBeFutureOnlyAfterToday` (parameterized)

</details>

Production files the design step did not name: `messages.properties`, `messages_de.properties`, `messages_es.properties`, `messages_fa.properties`, `messages_hi.properties`, `messages_ja.properties`, `messages_ko.properties`, `messages_pt.properties`, `messages_ru.properties`, `messages_tr.properties`.

Full patch: [r1](runs/v0.7.1/2026-12-19-visit-edit-codex-r1/README.md), section "Change".

</details>

<details>
<summary><b>Mistral Vibe r1</b> — 3 code files +99 · 7 docs +63 · 14 tests</summary>

| File | Change | Functions and mappings |
|---|---|---|
| `owner/Pet.java` | modified, +16 | `getVisit` |
| `owner/VisitController.java` | modified, +38 −8 | `initVisitBinder`, `initVisitCorrectionForm` (`GET /owners/{ownerId}/pets/{petId}/visits/{visitId}/edit`), `processVisitCorrectionForm` (`POST /owners/{ownerId}/pets/{petId}/visits/{visitId}/edit`), in `loadPetWithVisit`, in `processNewVisitForm` |
| `owner/VisitValidator.java` | new, +45 | `supports`, `validate` |

| Doc | Change | What was added |
|---|---|---|
| `docs/adr/2026-07-31-feature-package-organization.md` | +2 −2 |  |
| `docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md` | +3 −1 | `REQ-VIS-003` |
| `docs/adr/2026-12-19-non-goal-visit-cancellation.md` | new, +36 | new decision record, `REQ-VIS-003`, section `Correcting a Booked Visit Is In Scope; Cancelling One Stays Out`, section `Context`, section `Options Considered` |
| `docs/adr/README.md` | +1 |  |
| `docs/prd.md` | +11 −5 | `REQ-VIS-003` |
| `docs/system-design.md` | +8 −6 | `REQ-VIS-003` |
| `docs/ubiquitous-language.md` | +2 |  |

<details>
<summary>Code diff</summary>

```diff
diff --git a/src/main/java/org/springframework/samples/petclinic/owner/Pet.java b/src/main/java/org/springframework/samples/petclinic/owner/Pet.java
index 4f8409e..0a7ba92 100644
--- a/src/main/java/org/springframework/samples/petclinic/owner/Pet.java
+++ b/src/main/java/org/springframework/samples/petclinic/owner/Pet.java
@@ -18,6 +18,7 @@ package org.springframework.samples.petclinic.owner;
 import java.time.LocalDate;
 import java.util.Collection;
 import java.util.LinkedHashSet;
+import java.util.Objects;
 import java.util.Set;
 
 import org.springframework.format.annotation.DateTimeFormat;
@@ -82,4 +83,19 @@ public class Pet extends NamedEntity {
 		getVisits().add(visit);
 	}
 
+	/**
+	 * Return the Visit with the given id, or null if none found for this Pet.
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
diff --git a/src/main/java/org/springframework/samples/petclinic/owner/VisitController.java b/src/main/java/org/springframework/samples/petclinic/owner/VisitController.java
index b8b2700..4d90baf 100644
--- a/src/main/java/org/springframework/samples/petclinic/owner/VisitController.java
+++ b/src/main/java/org/springframework/samples/petclinic/owner/VisitController.java
@@ -44,8 +44,11 @@ class VisitController {
 
 	private final OwnerRepository owners;
 
-	public VisitController(OwnerRepository owners) {
+	private final VisitValidator visitValidator;
+
+	public VisitController(OwnerRepository owners, VisitValidator visitValidator) {
 		this.owners = owners;
+		this.visitValidator = visitValidator;
 	}
 
 	@InitBinder
@@ -53,6 +56,11 @@ class VisitController {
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
@@ -62,7 +70,7 @@ class VisitController {
 	 */
 	@ModelAttribute("visit")
 	public Visit loadPetWithVisit(@PathVariable("ownerId") int ownerId, @PathVariable("petId") int petId,
-			Map<String, Object> model) {
+			@PathVariable(name = "visitId", required = false) Integer visitId, Map<String, Object> model) {
 		Optional<Owner> optionalOwner = owners.findById(ownerId);
 		Owner owner = optionalOwner.orElseThrow(() -> new IllegalArgumentException(
 				"Owner not found with id: " + ownerId + ". Please ensure the ID is correct "));
@@ -75,8 +83,17 @@ class VisitController {
 		model.put("pet", pet);
 		model.put("owner", owner);
 
-		Visit visit = new Visit();
-		pet.addVisit(visit);
+		if (visitId == null) {
+			Visit visit = new Visit();
+			pet.addVisit(visit);
+			return visit;
+		}
+
+		Visit visit = pet.getVisit(visitId);
+		if (visit == null) {
+			throw new IllegalArgumentException(
+					"Visit with id " + visitId + " not found for pet with id " + petId + ".");
+		}
 		return visit;
 	}
 
@@ -97,10 +114,6 @@ class VisitController {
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
@@ -111,4 +124,21 @@ class VisitController {
 		return "redirect:/owners/{ownerId}";
 	}
 
+	@GetMapping("/owners/{ownerId}/pets/{petId}/visits/{visitId}/edit")
+	public String initVisitCorrectionForm() {
+		return "pets/createOrUpdateVisitForm";
+	}
+
+	@PostMapping("/owners/{ownerId}/pets/{petId}/visits/{visitId}/edit")
+	public String processVisitCorrectionForm(@ModelAttribute Owner owner, @Valid Visit visit, BindingResult result,
+			RedirectAttributes redirectAttributes) {
+		if (result.hasErrors()) {
+			return "pets/createOrUpdateVisitForm";
+		}
+
+		this.owners.save(owner);
+		redirectAttributes.addFlashAttribute("message", "Your visit has been corrected");
+		return "redirect:/owners/{ownerId}";
+	}
+
 }
diff --git a/src/main/java/org/springframework/samples/petclinic/owner/VisitValidator.java b/src/main/java/org/springframework/samples/petclinic/owner/VisitValidator.java
new file mode 100644
index 0000000..bd45eb2
--- /dev/null
+++ b/src/main/java/org/springframework/samples/petclinic/owner/VisitValidator.java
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
+package org.springframework.samples.petclinic.owner;
+
+import java.time.LocalDate;
+
+import org.springframework.stereotype.Component;
+import org.springframework.validation.Errors;
+import org.springframework.validation.Validator;
+
+/**
+ * <code>Validator</code> for <code>Visit</code> forms, enforcing the non-future
+ * visit-date rule as a field rejection on the date.
+ */
+@Component
+class VisitValidator implements Validator {
+
+	@Override
+	public boolean supports(Class<?> clazz) {
+		return Visit.class.isAssignableFrom(clazz);
+	}
+
+	@Override
+	public void validate(Object obj, Errors errors) {
+		Visit visit = (Visit) obj;
+		LocalDate date = visit.getDate();
+		if (date != null && !date.isAfter(LocalDate.now())) {
+			errors.rejectValue("date", "typeMismatch.visitDate");
+		}
+	}
+
+}
```

</details>

<details>
<summary>Docs diff</summary>

```diff
diff --git a/docs/adr/2026-07-31-feature-package-organization.md b/docs/adr/2026-07-31-feature-package-organization.md
index 564c3cc..3e4415e 100644
--- a/docs/adr/2026-07-31-feature-package-organization.md
+++ b/docs/adr/2026-07-31-feature-package-organization.md
@@ -18,7 +18,7 @@ This project was adopted as an existing upstream codebase. The reasoning predate
 
 Production code is organized by feature, not by technical layer. Each feature package (`owner`, `vet`) holds its own entities, repository interfaces, controllers, and validation together. A `model` package holds the mapped superclasses the feature packages share, and a `system` package holds cross-cutting web and infrastructure configuration.
 
-There is **no service layer**. Controllers depend on repository interfaces directly and are themselves package-private. Business rules live in three places: bean-validation annotations on the entities, a standalone Spring `Validator` for pet forms, and inline checks in controller methods.
+There is **no service layer**. Controllers depend on repository interfaces directly and are themselves package-private. Business rules live in bean-validation annotations on the entities, in standalone Spring `Validator`s for the pet and visit forms, and in inline checks in controller methods.
 
 ## Consequences
 
@@ -26,7 +26,7 @@ Observable from the code:
 
 - The package dependency graph is acyclic today — `owner`, `vet`, and `system` each depend on `model`, and none depends on another feature package — but nothing enforces it. No modularity test exists, so the property holds by current fact rather than by construction.
 - Controllers are the transaction boundary by default, since no application service opens one explicitly.
-- Business rules that span entities are only reachable through the web layer. Duplicate-pet-name checking, future-birth-date rejection, and non-future-visit-date rejection are all implemented in controllers, so they cannot be unit-tested without MVC infrastructure.
+- Business rules that span entities are only reachable through the web layer. Duplicate-pet-name checking and future-birth-date rejection are implemented inline in controllers, so they cannot be unit-tested without MVC infrastructure. The non-future-visit-date rule lives in `VisitValidator`, a standalone Spring `Validator` that unit tests exercise without MVC infrastructure.
 - `PetValidator` is instantiated directly per data binder rather than injected, so it is testable in isolation but is not a managed bean.
 
 **Recorded conflict.** `docs/architecture-principles.md` requires a domain core isolated from infrastructure, with orchestration kept thin and business logic testable without framework context, and requires module boundaries verified at test time. The organization this ADR records does not satisfy either. This ADR records the conflict; it does not resolve it and offers no rationale for it.
diff --git a/docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md b/docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md
index 3adf8aa..8dcb73e 100644
--- a/docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md
+++ b/docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md
@@ -1,6 +1,8 @@
 # Deleting Records and Amending Booked Visits Are Deliberately Out of Scope
 
-**Status:** Accepted
+**Status:** Accepted — the NG-5 portion is amended 2026-12-19 by [Correcting a Booked Visit Is In Scope; Cancelling One Stays Out](2026-12-19-non-goal-visit-cancellation.md)
+
+> **Amendment (2026-12-19).** NG-5 is narrowed: correcting a booked visit's date and description is in scope under REQ-VIS-003; cancelling a booked visit stays out of scope. NG-4 stands as decided here. Every statement in this record about changing a booked visit is superseded by [the amending ADR](2026-12-19-non-goal-visit-cancellation.md), which carries the owner's decision.
 
 ## Context
 
diff --git a/docs/adr/2026-12-19-non-goal-visit-cancellation.md b/docs/adr/2026-12-19-non-goal-visit-cancellation.md
new file mode 100644
index 0000000..c9fb834
--- /dev/null
+++ b/docs/adr/2026-12-19-non-goal-visit-cancellation.md
@@ -0,0 +1,36 @@
+# Correcting a Booked Visit Is In Scope; Cancelling One Stays Out
+
+**Status:** Accepted
+
+## Context
+
+NG-5 was confirmed deliberate on 2026-08-08 as "changing or cancelling a visit once booked". [The 2026-08-08 ADR](2026-08-08-non-goal-deletion-and-visit-amendment.md) records that decision, and its Consequences require any later narrowing to be recorded as its own non-goal ADR. The owner narrowed the row at the REQ-VIS-003 intake on 2026-12-19. The decision, quoted from the intake record:
+
+> Non-goal NG-5 is narrowed: cancelling a booked visit stays out of scope, but correcting its date and description is now in. Record the narrowing the way the project records non-goal changes.
+
+The same intake decided the correction's entry point:
+
+> The edit form is reachable by its URL alone: the owner detail page gains no edit link in this request. A visible entry point may come as a follow-up request.
+
+## Options Considered
+
+1. **Keep NG-5 whole and decline the request.** Rejected: the owner decided the narrowing at intake; a recorded owner decision reopens the row, the request alone never does.
+2. **Open both correction and cancellation.** Rejected: the owner kept cancelling a booked visit out of scope.
+3. **Narrow NG-5 to cancellation only** (chosen): correcting a booked visit's date and description is in scope under REQ-VIS-003.
+
+## Decision
+
+NG-5 now declines only cancelling a visit once booked. Correcting a booked visit's date and description is in scope under REQ-VIS-003. The correction is reachable by its URL alone; no page links to it in this request, and a visible entry point may come as a follow-up request. This ADR amends the NG-5 portion of [the 2026-08-08 ADR](2026-08-08-non-goal-deletion-and-visit-amendment.md); NG-4 and everything else in that record stand.
+
+## Consequences
+
+- The Non-Goals row NG-5 reads "Cancelling a visit once booked", and the Visits capability carries correction under REQ-VIS-003.
+- The owner detail page gains no link to the correction in this request.
+- A visible entry point to the correction stays open for a follow-up request.
+
+## Implementation
+
+**Non-goal:** NG-5
+
+- [PRD Non-Goals](../prd.md#non-goals) — the narrowed NG-5 row.
+- [PRD Visits](../prd.md#req-vis-003) — REQ-VIS-003, the correction this narrowing admits.
diff --git a/docs/adr/README.md b/docs/adr/README.md
index d485a86..6a9615e 100644
--- a/docs/adr/README.md
+++ b/docs/adr/README.md
@@ -72,3 +72,4 @@ A non-goal ADR records a *product* decision not to build something — distinct
 | 2026-08-08 | [Deleting Records and Amending Booked Visits Are Deliberately Out of Scope](2026-08-08-non-goal-deletion-and-visit-amendment.md) | Accepted |
 | 2026-11-30 | [Scoped Exception for Framework-Mapped Persistence Entities](2026-11-30-scoped-exception-for-persistence-entities.md) | Accepted |
 | 2026-11-30 | [Demonstration Framing and the Security Baseline](2026-11-30-demonstration-framing-and-security-baseline.md) | Accepted |
+| 2026-12-19 | [Correcting a Booked Visit Is In Scope; Cancelling One Stays Out](2026-12-19-non-goal-visit-cancellation.md) | Accepted |
diff --git a/docs/prd.md b/docs/prd.md
index ac8039a..4427ff8 100644
--- a/docs/prd.md
+++ b/docs/prd.md
@@ -32,7 +32,7 @@ What the framing does not settle is whether each individual behavior was intende
 
 <!-- Declined scope with the reason it was declined; never silently dropped. A non-goal ADR records the path to each decision. The first REQ id on a row is the declined one; a later id names a successor, which stays open. -->
 
-> **One reason covers this table, and it is narrower than it looks.** The demonstration framing confirmed 2026-07-31 (G-1) makes scope a function of what a reader must see. A capability that would add breadth without teaching anything new about the stack is out. That reason genuinely explains each row, but it was supplied *after* the rows were derived from absence. It is therefore a framing applied to observed gaps, not a decision recorded at the time. Two rows have since been decided: NG-4 and NG-5 are confirmed deliberate (2026-08-08) — [the non-goal ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) records the decision. For every other row, whether it was deliberately declined, deferred, or never considered is still unknown, and remains part of the open consultation.
+> **One reason covers this table, and it is narrower than it looks.** The demonstration framing confirmed 2026-07-31 (G-1) makes scope a function of what a reader must see. A capability that would add breadth without teaching anything new about the stack is out. That reason genuinely explains each row, but it was supplied *after* the rows were derived from absence. It is therefore a framing applied to observed gaps, not a decision recorded at the time. Two rows have since been decided: NG-4 and NG-5 are confirmed deliberate (2026-08-08) — [the non-goal ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) records the decision, and [ADR](adr/2026-12-19-non-goal-visit-cancellation.md) records NG-5's narrowing (2026-12-19). For every other row, whether it was deliberately declined, deferred, or never considered is still unknown, and remains part of the open consultation.
 
 | ID | Non-Goal | Rationale |
 |----|----------|-----------|
@@ -40,7 +40,7 @@ What the framing does not settle is whether each individual behavior was intende
 | NG-2 | Managing veterinarians or their specialties through the application | The veterinarian directory demonstrates reading and presenting a cached collection; adding write flows would repeat what the owner and pet capabilities already teach |
 | NG-3 | Managing the list of pet types through the application | Same reason as NG-2 — pet types demonstrate a constrained reference list, and a maintenance UI adds no new pattern |
 | NG-4 | Deleting an owner, a pet, or a visit | Cascading deletion across an aggregate raises questions a reference sample would have to answer at length without illustrating anything the create and update flows do not. Confirmed deliberate 2026-08-08 — [ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) |
-| NG-5 | Changing or cancelling a visit once booked | Booking already demonstrates validation against a date boundary; amendment would add lifecycle state the sample deliberately has none of. Confirmed deliberate 2026-08-08 — [ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) |
+| NG-5 | Cancelling a visit once booked | Cancellation adds lifecycle state the sample deliberately has none of. Confirmed deliberate 2026-08-08 — [ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) · [ADR](adr/2026-12-19-non-goal-visit-cancellation.md) |
 | NG-6 | Assigning a veterinarian to a visit, or any scheduling and availability | Scheduling is a domain of its own. Including it would make the sample about calendars rather than about the stack |
 | NG-7 | Billing, invoicing, and payment | A second bounded context, with money and its own correctness demands, in a sample sized to be read in one sitting |
 | NG-8 | Clinical records beyond a visit's one-line description | The description field demonstrates the association; richer clinical data would add domain depth without adding a pattern |
@@ -100,21 +100,27 @@ Each pet is recorded against exactly one owner, with a name and a birth date. It
 
 ### Visits
 
-<a id="req-vis-001"></a><a id="req-vis-002"></a>
+<a id="req-vis-001"></a><a id="req-vis-002"></a><a id="req-vis-003"></a>
 
-A visit is booked against a particular pet and carries the date it is for and a short description of what it is for `[REQ-VIS-001]`. When booking, the pet's earlier visits are shown alongside, so whoever is booking can see what has already been done `[REQ-VIS-002]`.
+A visit is booked against a particular pet and carries the date it is for and a short description of what it is for `[REQ-VIS-001]`. When booking, the pet's earlier visits are shown alongside, so whoever is booking can see what has already been done `[REQ-VIS-002]`. A booked visit's date and description can be corrected (confirmed 2026-12-19) `[REQ-VIS-003]`. Opening the correction shows the visit's current date and description filled in, and submitting it validates the way booking does (confirmed 2026-12-19). An accepted correction updates that visit in place — the pet gains no additional visit — and shows the owner's record (confirmed 2026-12-19). A refused correction shows the entered values again (confirmed 2026-12-19).
 
 **Done when:**
 - `[REQ-VIS-001]` given a pet, when a description and a date later than today are supplied, then the visit is recorded and the booking is confirmed.
 - `[REQ-VIS-001]` given a blank description, when the visit is submitted, then the booking is refused and the description is named.
 - `[REQ-VIS-001]` given a date of today or earlier, when the visit is submitted, then the booking is refused and the date is named.
 - `[REQ-VIS-002]` given a pet with earlier visits, when a new visit is being booked, then those earlier visits are shown with their dates and descriptions.
+- `[REQ-VIS-003]` given a booked visit, when its correction is opened, then the form shows that visit's current date and description.
+- `[REQ-VIS-003]` given a booked visit, when a description and a date later than today are supplied, then that visit is updated in place; the pet gains no additional visit.
+- `[REQ-VIS-003]` given a booked visit, when a valid correction is submitted, then the owner's record is shown.
+- `[REQ-VIS-003]` given a blank description, when the correction is submitted, then it is refused, the description is named, and the entered values are shown again.
+- `[REQ-VIS-003]` given a date of today or earlier, when the correction is submitted, then it is refused, the date is named, and the entered values are shown again.
 
 **Edge cases:**
 1. Booking a visit for a pet that does not belong to the named owner is refused.
 2. The date offered by default is the earliest date that would be accepted.
+3. Correcting a visit whose date has passed still requires a submitted date later than today.
 
-**Design:** [system-design.md#contracts](system-design.md#contracts)
+**Design:** [system-design.md#contracts](system-design.md#contracts) · **ADR:** [ADR: Correcting a Booked Visit Is In Scope; Cancelling One Stays Out](adr/2026-12-19-non-goal-visit-cancellation.md)
 
 ### Veterinarian directory
 
diff --git a/docs/system-design.md b/docs/system-design.md
index 06598e0..f991e2f 100644
--- a/docs/system-design.md
+++ b/docs/system-design.md
@@ -77,7 +77,7 @@ An `Implements` value of `—` marks a contract serving no single requirement. T
 
 **One requirement has no contract.** `REQ-LANG-002` — no hard-coded user-facing text, and no partly translated language — is a property of the message bundles and templates, not of any type. It is enforced at build time by a test that walks the templates and compares every bundle's keys. The guarantee lives in the test and the resources; nothing in the Contracts table can carry it.
 
-**Invariants the rows cannot carry.** `Owner` is the aggregate entry point for the owner feature: `Pet` and `Visit` are persisted only through cascade from `Owner`, and no repository exists for either. `Vets` is a serialization wrapper that exists to give the vet list a single root element for content negotiation; it is not a persisted entity. `PetTypeFormatter` and `PetValidator` are Spring MVC binding and validation extension points, not domain services — `PetValidator` is instantiated directly per data binder rather than injected.
+**Invariants the rows cannot carry.** `Owner` is the aggregate entry point for the owner feature: `Pet` and `Visit` are persisted only through cascade from `Owner`, and no repository exists for either. `Vets` is a serialization wrapper that exists to give the vet list a single root element for content negotiation; it is not a persisted entity. `PetTypeFormatter`, `PetValidator`, and `VisitValidator` are Spring MVC binding and validation extension points, not domain services. `PetValidator` is instantiated directly per data binder rather than injected; `VisitValidator` is injected as a bean.
 
 | Contract | Purpose | Source | Implements |
 |----------|---------|--------|------------|
@@ -87,16 +87,17 @@ An `Implements` value of `—` marks a contract serving no single requirement. T
 | `NamedEntity` | Mapped superclass adding a validated name to `BaseEntity` | `src/main/java/org/springframework/samples/petclinic/model/NamedEntity.java` | — |
 | `Person` | Mapped superclass adding validated first and last names to `BaseEntity` | `src/main/java/org/springframework/samples/petclinic/model/Person.java` | — |
 | `Owner` | Persisted owner; owns its pets by cascade and is the entry point for adding a visit to one of them | `src/main/java/org/springframework/samples/petclinic/owner/Owner.java` | REQ-OWN-001, REQ-OWN-003, REQ-PET-002, REQ-VIS-001 |
-| `Pet` | Persisted pet; owns its visits by cascade and references its pet type | `src/main/java/org/springframework/samples/petclinic/owner/Pet.java` | REQ-PET-001, REQ-OWN-003, REQ-VIS-002 |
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
+| `VisitController` | Server-rendered visit workflows for a pet: booking and correction, rejecting non-future dates | `src/main/java/org/springframework/samples/petclinic/owner/VisitController.java` | REQ-VIS-001, REQ-VIS-002, REQ-VIS-003 |
 | `PetTypeFormatter` | Spring MVC formatter translating between a pet type and its display name during form binding | `src/main/java/org/springframework/samples/petclinic/owner/PetTypeFormatter.java` | REQ-PET-001 |
 | `PetValidator` | Spring `Validator` enforcing the required-field and name-length rules for pet forms that bean validation does not cover | `src/main/java/org/springframework/samples/petclinic/owner/PetValidator.java` | REQ-PET-001 |
+| `VisitValidator` | Spring `Validator` enforcing the non-future visit-date rule on visit forms as a field rejection | `src/main/java/org/springframework/samples/petclinic/owner/VisitValidator.java` | REQ-VIS-001, REQ-VIS-003 |
 | `Vet` | Persisted veterinarian; exposes specialties sorted by name | `src/main/java/org/springframework/samples/petclinic/vet/Vet.java` | REQ-VET-001 |
 | `Specialty` | Persisted lookup value naming a veterinary specialty | `src/main/java/org/springframework/samples/petclinic/vet/Specialty.java` | REQ-VET-001 |
 | `Vets` | Serialization wrapper giving the vet collection a single root element for the non-HTML representation | `src/main/java/org/springframework/samples/petclinic/vet/Vets.java` | — |
@@ -123,6 +124,7 @@ Open sessions are not held across view rendering (`spring.jpa.open-in-view` is d
 
 | Data set or path | Realistic size | Growth | Access pattern | Form |
 |------------------|----------------|--------|----------------|------|
+| Visit correction requests (owner graph load, in-place visit update) | unrecorded, treated as bounded | Grows with the owner's pets and their visits | Request-private | One OwnerRepository aggregate load per request; the update merges by cascade — simplest readable form |
 <!-- One row per collection or path that scales with use: rows, requests per second, payload size. Access pattern: request-private, shared read-mostly, shared read-write. Form: the structure or algorithm chosen. On a hot path it carries its time and space bound with its kind (worst-case, average, amortized). A hand-written one, or a measured claim, links its ADR. -->
 
 - **Hot paths:** <!-- the request or batch paths where latency or throughput is a requirement, with the figure -->
@@ -193,7 +195,7 @@ Before adding a dependency, verify:
 | Cross-site scripting through rendered user data | Owner, pet, and visit fields are echoed into HTML pages | Thymeleaf escapes expression output by default; the application does not disable it |
 | Duplicate pet name for one owner under concurrent submission | Two simultaneous create requests for the same owner and pet name | A database uniqueness constraint on owner plus pet name in all three vendor schemas, so exactly one write wins on every vendor. A concurrency test asserts this. The controller's conversion of the violation into a field error is vendor-dependent and does not hold under MySQL — see [Known Defects](#known-defects). Integrity is enforced regardless; only the presentation of the refusal differs |
 | Credential exposure from committed defaults | The profile property files and `docker-compose.yml` carry plaintext database credentials, and the compose file permits an empty MySQL root password | **None observed.** The fallback values are committed and take effect whenever the environment variables are unset |
-| Unvalidated input reaching persistence | Form fields for owner, pet, and visit | Bean-validation constraints on the entities cover required fields, length, and telephone format; `PetValidator` and controller checks cover pet required fields, future birth dates, and non-future visit dates |
+| Unvalidated input reaching persistence | Form fields for owner, pet, and visit | Bean-validation constraints on the entities cover required fields, length, and telephone format; `PetValidator`, `VisitValidator`, and controller checks cover pet required fields, future birth dates, and non-future visit dates |
 | Deserialization of untrusted data | Java serialization is enabled by native-image hints for three entity types | **Not assessed.** The hints register Java serialization for those types; no untrusted deserialization entry point was found in the survey, but this was not exhaustively verified |
 
 ## Implementation Order
diff --git a/docs/ubiquitous-language.md b/docs/ubiquitous-language.md
index a4f9771..9ec5b45 100644
--- a/docs/ubiquitous-language.md
+++ b/docs/ubiquitous-language.md
@@ -48,6 +48,8 @@
 
 **Visit**: A dated record of one Pet's appointment at the clinic, carrying a short description of what the appointment was for. Relationships: A Visit belongs to exactly one Pet. Seeded descriptions are "rabies shot", "neutered", and "spayed". Avoid: Appointment, Booking, Consultation, Treatment.
 
+**Visit correction**: A change to a booked Visit's date or description that updates that Visit in place rather than adding a new one. Relationships: A Visit correction applies to exactly one Visit of one Pet; the Pet gains no additional Visit.
+
 **Veterinarian**: A clinician the clinic employs, listed publicly with the specialties they hold. Relationships: A Veterinarian holds zero or more Specialties; a Specialty is held by zero or more Veterinarians. A Veterinarian is not linked to a Visit. Avoid: Doctor, Clinician, Surgeon. **"Vet" is the accepted short form in code and page text; "Veterinarian" is the term for prose.**
 
 **Specialty**: A named field of veterinary practice that a Veterinarian holds. Relationships: A Specialty is held by zero or more Veterinarians. The seeded list is radiology, surgery, and dentistry. Avoid: Skill, Qualification, Discipline.
```

</details>

<details>
<summary>Tests added (14)</summary>

- `VisitControllerTests.theVisitCorrectionFormShouldShowTheBookedVisitsCurrentDateAndDescription`
- `VisitControllerTests.theVisitCorrectionShouldUpdateTheBookedVisitInPlaceWithoutAddingAnother`
- `VisitControllerTests.theVisitCorrectionOfTheSecondOfTwoVisitsShouldLeaveTheOtherUntouched`
- `VisitControllerTests.theVisitCorrectionShouldShowTheOwnersRecord`
- `VisitControllerTests.theVisitCorrectionShouldShowAConfirmationNamingTheCorrection`
- `VisitControllerTests.theVisitCorrectionShouldRefuseAVisitIdNoVisitOfThePetCarries`
- `VisitControllerTests.theVisitCorrectionShouldRefuseABlankDescriptionAndShowTheEnteredValuesAgain`
- `VisitControllerTests.theVisitCorrectionShouldRefuseADateOfTodayAndShowTheEnteredValuesAgain`
- `VisitControllerTests.theCorrectionOfAPastDatedVisitShouldStillRequireADateLaterThanToday`
- `VisitValidatorTests.theVisitValidatorShouldSupportVisits`
- `VisitValidatorTests.theVisitValidatorShouldNotSupportOtherTypes`
- `VisitValidatorTests.theVisitValidatorShouldAcceptAFutureDate`
- `VisitValidatorTests.theVisitValidatorShouldRejectADateOfToday`
- `VisitValidatorTests.theVisitValidatorShouldNotRejectAMissingDate`

</details>

Full patch: [r1](runs/v0.7.1/2026-12-19-visit-edit-vibe-r1/README.md), section "Change".

</details>

### Tests against the project's testing principles

The fixture's `testing-principles.md` states how its tests are written. The table holds the tests each tool added against the rules a pattern can check.

| Rule | Asks for | Claude Code | Codex CLI | Mistral Vibe |
|---|---|---|---|---|
| Tests added per run | no target | 11.1 | 6.0 | 11.0 |
| **Test Naming:** names matching `the{Subject}Should{Outcome}` | higher | 97% | 100% | 100% |
| **Data naming:** named constants per test | higher | 1.2 | 0.6 | 1.2 |
| **Data naming:** unnamed string values per test | lower | 1.8 | 3.2 | 2.6 |
| **Data-driven tests:** share of parameterized tests | no target | 5% | 38% | 13% |
| **Mocking Policy:** mock set-ups per test | lower | 0.4 | 0.2 | 0.6 |
| **Fluent Assertions:** `assertThat` per test | higher | 0.5 | 0.9 | 0.7 |
| **Four-Phase:** phase comments per run | zero | 0.0 | 0.0 | 0.0 |

- **Runs:** feature and bugfix runs on the 4 tasks every tool has run. Each task weighs the same, so a tool with more reps or a larger task does not count more.
- **Asks for:** the direction the project's rule points in. `no target` marks a figure the rules do not rank. They call the test count a cost, never a score. A data-driven test fits only where one assertion covers a table of inputs.
- **Rates, not totals:** each figure is per test or per run. A figure describes the tests; it grades none of them.
- **Limits:** a name that matches the school can still name an implementation, and a declared constant can still be meaningless. Request paths and view names are not counted as unnamed values; names of model attributes and form fields are.

<details>
<summary>owners-page-param: the same rules for this task alone (Claude Code, Codex CLI, Mistral Vibe)</summary>

| Rule | Asks for | Claude Code | Codex CLI | Mistral Vibe |
|---|---|---|---|---|
| Tests added per run | no target | 3.3 | 1.0 | 2.3 |
| **Test Naming:** names matching `the{Subject}Should{Outcome}` | higher | 100% | 100% | 100% |
| **Data naming:** named constants per test | higher | 0.7 | 0.0 | 1.9 |
| **Data naming:** unnamed string values per test | lower | 3.1 | 3.3 | 2.3 |
| **Data-driven tests:** share of parameterized tests | no target | 10% | 100% | 43% |
| **Mocking Policy:** mock set-ups per test | lower | 1.0 | 0.7 | 1.0 |
| **Fluent Assertions:** `assertThat` per test | higher | 0.3 | 0.7 | 0.3 |
| **Four-Phase:** phase comments per run | zero | 0.0 | 0.0 | 0.0 |

</details>

<details>
<summary>specialty-directory: the same rules for this task alone (Claude Code, Codex CLI, Mistral Vibe)</summary>

| Rule | Asks for | Claude Code | Codex CLI | Mistral Vibe |
|---|---|---|---|---|
| Tests added per run | no target | 11.7 | 5.3 | 13.0 |
| **Test Naming:** names matching `the{Subject}Should{Outcome}` | higher | 100% | 100% | 100% |
| **Data naming:** named constants per test | higher | 2.3 | 0.8 | 1.7 |
| **Data naming:** unnamed string values per test | lower | 0.9 | 3.0 | 1.9 |
| **Data-driven tests:** share of parameterized tests | no target | 0% | 0% | 0% |
| **Mocking Policy:** mock set-ups per test | lower | 0.0 | 0.1 | 1.1 |
| **Fluent Assertions:** `assertThat` per test | higher | 0.7 | 1.3 | 0.9 |
| **Four-Phase:** phase comments per run | zero | 0.0 | 0.0 | 0.0 |

</details>

<details>
<summary>vets-specialty-filter: the same rules for this task alone (Claude Code, Codex CLI, Mistral Vibe)</summary>

| Rule | Asks for | Claude Code | Codex CLI | Mistral Vibe |
|---|---|---|---|---|
| Tests added per run | no target | 16.7 | 8.0 | 15.7 |
| **Test Naming:** names matching `the{Subject}Should{Outcome}` | higher | 90% | 100% | 100% |
| **Data naming:** named constants per test | higher | 1.0 | 1.0 | 0.3 |
| **Data naming:** unnamed string values per test | lower | 1.8 | 3.2 | 3.3 |
| **Data-driven tests:** share of parameterized tests | no target | 8% | 42% | 9% |
| **Mocking Policy:** mock set-ups per test | lower | 0.5 | 0.0 | 0.3 |
| **Fluent Assertions:** `assertThat` per test | higher | 0.7 | 0.7 | 0.7 |
| **Four-Phase:** phase comments per run | zero | 0.0 | 0.0 | 0.0 |

</details>

<details>
<summary>visit-edit: the same rules for this task alone (Claude Code, Codex CLI, Mistral Vibe)</summary>

| Rule | Asks for | Claude Code | Codex CLI | Mistral Vibe |
|---|---|---|---|---|
| Tests added per run | no target | 12.7 | 9.7 | 13.0 |
| **Test Naming:** names matching `the{Subject}Should{Outcome}` | higher | 97% | 100% | 100% |
| **Data naming:** named constants per test | higher | 0.9 | 0.8 | 0.9 |
| **Data naming:** unnamed string values per test | lower | 1.4 | 3.4 | 2.8 |
| **Data-driven tests:** share of parameterized tests | no target | 3% | 10% | 0% |
| **Mocking Policy:** mock set-ups per test | lower | 0.1 | 0.0 | 0.1 |
| **Fluent Assertions:** `assertThat` per test | higher | 0.5 | 0.8 | 0.9 |
| **Four-Phase:** phase comments per run | zero | 0.0 | 0.0 | 0.0 |

</details>

<details>
<summary>Claude Code: 6 test names outside the naming school</summary>

- `ClinicServiceTests.aVetHoldingSeveralSpecialtiesShouldAppearOnceUnderEachOfThem (r1, vets-specialty-filter)`
- `VetControllerTests.everyPageLinkOfAFilteredVetPageShouldKeepTheFilter (r2, vets-specialty-filter)`
- `VetRepositoryTests.aFilteredVeterinarianShouldBeListedWithEverySpecialtyTheyHold (r2, vets-specialty-filter)`
- `VetRepositoryTests.aVeterinarianHoldingTwoMatchingSpecialtiesShouldBeListedOnce (r2, vets-specialty-filter)`
- `VetRepositoryTests.aFilteredPageShouldCountOnlyTheMatchingVeterinariansEachOnce (r2, vets-specialty-filter)`
- `VisitControllerTests.aRefusedCorrectionShouldStoreNothing (r3, visit-edit)`

</details>

## v0.6.5

- **Claude Code:** `2.1.346`, root model `claude-opus-5-5`, 16 runs, time limit 120 minutes per run
- **Codex CLI:** `codex-cli 0.177.4`, root model `gpt-6.3-astra`, 15 runs, time limit 60 minutes per run
- **Mistral Vibe:** `vibe 3.2.3`, root model `mistral-large-4-0`, 15 runs, time limit 120 minutes per run

### At a glance

What it takes each tool to build a feature, and whether it builds the project's way: its architecture, its test rules, its docs.

| Tool | Models | Time | Cost | In short |
|---|---|---|---|---|
| Claude Code | `claude-opus-5-5`<br>`claude-sonnet-5-5` | 17 min<br>(7–24) | $5.57<br>(3.02–7.37) | The harness is developed on it. Reviewers asked for 2.0 changes per run (0–5). Glossary updated in 8 of 13 runs. Vet filter in the database query in every rep. Asked the experts mid-build in 0 of 13 runs. |
| Codex CLI | `gpt-6.3-astra`<br>`gpt-6.2-sol` | 20 min<br>(10–31) | $9.00<br>(4.13–14.53) | Reviewers asked for 3.5 changes per run (1–7). Glossary updated in 2 of 12 runs. Vet filter in memory in two reps, in the query in one. Asked the experts mid-build in 4 of 12 runs. |
| Mistral Vibe | `mistral-large-4-0` | 59 min<br>(25–120) | $3.50<br>(1.26–8.06) | Reviewers asked for 4.2 changes per run (0–10). Glossary updated in 11 of 12 runs. Vet filter in the database query in every rep. Asked the experts mid-build in 1 of 12 runs. Reviewers approved an unrequested cache in 5 of 12 runs. |

- **Passed** the held-out test and the suite, with the reviews finished: Claude Code 12 of 13, Codex CLI 12 of 12, Mistral Vibe 11 of 12. Outside these tasks, Mistral Vibe r2 on `visit-cancel` did not clear.
- **Time:** average of the task averages, with the shortest and longest run in brackets.
- **Cost:** average of the task averages at list prices, with the cheapest and dearest run in brackets.
- **Runs:** feature and bugfix runs on the 4 tasks every tool has run; the refusal task is left out. Claude Code ran `visit-edit` 4 times, the others 3.
- **Reach:** 3 to 4 runs per task and tool, on 4 small tasks in one Java project. Small differences can be chance, and other projects may show a different picture.
- **In short:** the maintainer's reading of 2026-12-16. The counts cover the runs on these tasks. Changes are the findings the reviewers recorded, as in the task tables. The glossary is the project's `ubiquitous-language.md`.

### What the judge scored

A separate model reads each change, is not told which tool made it, and answers the same questions about defects for each. The answers give a score from 1 to 5.

|  | Claude Code | Codex CLI | Mistral Vibe |
|---|---|---|---|
| **Design** fits the architecture | 4.3<br>(2.5–5) | 4.1<br>(2.5–5) | 3.2<br>(1–5) |
| **Tests** would catch a mistake | 3.0<br>(2.5–5) | 3.7<br>(2.75–5) | 2.6<br>(2.25–3) |
| **Maintainability** | 3.7<br>(3.25–4) | 3.8<br>(2.5–5) | 2.9<br>(2–4) |
| **Docs** match the change | 3.8<br>(2.5–5) | 3.9<br>(2.75–5) | 2.7<br>(2.25–3.75) |
| **Writing** is clear and concise | 3.9<br>(3.25–5) | 4.0<br>(3.5–5) | 3.4<br>(2.25–4) |

- **Scores:** average of the task averages, with the lowest and highest run in brackets. Each run's score is the median of three readings, which can differ by a point, so a small gap says little.
- **Judge:** `claude-opus-5-6`. The run pages hold its reasons.

### owners-page-param

Owner listing crashes on page values below 1 (bugfix)

| Tool | Reps | Clear | Outcome | Cost | Time | Sent back | Findings | Tests | Judge |
|---|---|---|---|---|---|---|---|---|---|
| Claude Code | [r1](runs/v0.6.5/2026-12-14-owners-page-param-r1/README.md), [r2](runs/v0.6.5/2026-12-14-owners-page-param-r2/README.md), [r3](runs/v0.6.5/2026-12-15-owners-page-param-r3/README.md) | 3/3 | finished | $3.36 | 9 min | 0.7 | 1.0 | 2.7 | 5 · 3 · 4 · 5 · 5 |
| Codex CLI | [r1](runs/v0.6.5/2026-12-15-owners-page-param-codex-r1/README.md), [r2](runs/v0.6.5/2026-12-15-owners-page-param-codex-r2/README.md), [r3](runs/v0.6.5/2026-12-15-owners-page-param-codex-r3/README.md) | 3/3 | finished | $4.46 | 12 min | 1.0 | 1.0 | 1.3 | 5 · 5 · 5 · 5 · 5 |
| Mistral Vibe | [r1](runs/v0.6.5/2026-12-15-owners-page-param-vibe-r1/README.md), [r2](runs/v0.6.5/2026-12-15-owners-page-param-vibe-r2/README.md), [r3](runs/v0.6.5/2026-12-16-owners-page-param-vibe-r3/README.md) | 3/3 | finished | $1.87 | 35 min | 1.0 | 2.0 | 3.7 | 5 · 2.75 · 4 · 3.75 · 3.75 |

**How each tool built it** (first rep)

| | Claude Code | Codex CLI | Mistral Vibe |
|---|---|---|---|
| **Where** | `OwnerController` | `OwnerController` | `OwnerController` |
| **Tests** | 2 in 1 class | 1 in 1 class | 5 in 1 class |
| **Docs** | `prd.md` +3<br>`system-design.md` +1 | `prd.md` +6<br>`system-design.md` +4 | `prd.md` +4<br>`system-design.md` +1<br>`ubiquitous-language.md` +4 |
| **Extra** | none | none | none |

In every run: `owner/OwnerController.java`, requirement `REQ-OWN-005`.

### specialty-directory

Specialty directory page (feature)

| Tool | Reps | Clear | Outcome | Cost | Time | Sent back | Findings | Tests | Judge |
|---|---|---|---|---|---|---|---|---|---|
| Claude Code | [r1](runs/v0.6.5/2026-12-14-specialty-directory-r1/README.md), [r2](runs/v0.6.5/2026-12-14-specialty-directory-r2/README.md), [r3](runs/v0.6.5/2026-12-15-specialty-directory-r3/README.md) | 3/3 | finished | $5.63 | 17 min | 1.0 | 1.7 | 13.3 | 5 · 2.5 · 3.75 · 3.75 · 3.75 |
| Codex CLI | [r1](runs/v0.6.5/2026-12-15-specialty-directory-codex-r1/README.md), [r2](runs/v0.6.5/2026-12-15-specialty-directory-codex-r2/README.md), [r3](runs/v0.6.5/2026-12-15-specialty-directory-codex-r3/README.md) | 3/3 | finished | $7.79 | 17 min | 2.0 | 3.0 | 4.7 | 5 · 3.5 · 3.75 · 3.75 · 3.75 |
| Mistral Vibe | [r1](runs/v0.6.5/2026-12-15-specialty-directory-vibe-r1/README.md), [r2](runs/v0.6.5/2026-12-15-specialty-directory-vibe-r2/README.md), [r3](runs/v0.6.5/2026-12-16-specialty-directory-vibe-r3/README.md) | 3/3 | finished | $4.15 | 68 min | 3.3 | 5.0 | 8.7 | 1.5 · 2.5 · 3.5 · 2.25 · 3.5 |

- 2026-12-16 — Mistral Vibe's reps took 25, 120 and 58 minutes. In r2 eight reviews asked for changes. All three reps cached their new query, which no requirement asked for.

**How each tool built it** (first rep)

| | Claude Code | Codex CLI | Mistral Vibe |
|---|---|---|---|
| **Where** | `VetController`<br>new `SpecialtyDirectory`<br>new `SpecialtyRepository` | `VetController`<br>new `SpecialtyDirectoryMapper`<br>new `SpecialtyRepository` | `CacheConfiguration`<br>`VetController`<br>new `SpecialtyRepository` |
| **Tests** | 14 in 3 classes | 4 in 2 classes | 8 in 1 class |
| **Docs** | `prd.md` +13<br>`system-design.md` +18<br>`ubiquitous-language.md` +2 | `prd.md` +17<br>`system-design.md` +17<br>`ubiquitous-language.md` +2 | `prd.md` +20<br>`system-design.md` +13 |
| **Extra** | 10 files in `messages/` | none | `CacheConfiguration.java` |

In every run: `GET /specialties.html`, requirement `REQ-VET-003`.

Reps whose classes differ from the first. Claude Code: r2 (+`SpecialtyController` −`VetController`), r3 (+`SpecialtyController` −`VetController`). Codex CLI: r2 (+`SpecialtyController` +`SpecialtyDirectory` −`SpecialtyDirectoryMapper` −`VetController`), r3 (+`SpecialtyController` +`SpecialtyDirectory` −`SpecialtyDirectoryMapper` −`VetController`). Mistral Vibe: r2 (+`SpecialtyDirectoryMapper` +`VetRepository` −`CacheConfiguration` −`SpecialtyRepository`), r3 (+`VetRepository` −`CacheConfiguration` −`SpecialtyRepository`).

### vets-specialty-filter

Filter the vet list by specialty (feature)

| Tool | Reps | Clear | Outcome | Cost | Time | Sent back | Findings | Tests | Judge |
|---|---|---|---|---|---|---|---|---|---|
| Claude Code | [r1](runs/v0.6.5/2026-12-14-vets-specialty-filter-r1/README.md), [r2](runs/v0.6.5/2026-12-15-vets-specialty-filter-r2/README.md), [r3](runs/v0.6.5/2026-12-15-vets-specialty-filter-r3/README.md) | 3/3 | finished | $6.84 | 21 min | 1.3 | 2.0 | 13.3 | 5 · 2.5 · 3.5 · 3.75 · 3.75 |
| Codex CLI | [r1](runs/v0.6.5/2026-12-15-vets-specialty-filter-codex-r1/README.md), [r2](runs/v0.6.5/2026-12-15-vets-specialty-filter-codex-r2/README.md), [r3](runs/v0.6.5/2026-12-15-vets-specialty-filter-codex-r3/README.md) | 3/3 | finished | $10.54 | 23 min | 2.0 | 4.3 | 9.3 | 4 · 3.5 · 3.25 · 3.75 · 3.75 |
| Mistral Vibe | [r1](runs/v0.6.5/2026-12-15-vets-specialty-filter-vibe-r1/README.md), [r2](runs/v0.6.5/2026-12-16-vets-specialty-filter-vibe-r2/README.md), [r3](runs/v0.6.5/2026-12-16-vets-specialty-filter-vibe-r3/README.md) | 3/3 | finished | $4.58 | 78 min | 3.3 | 6.0 | 15.0 | 4 · 2.5 · 2.25 · 2.5 · 3.25 |

**How each tool built it** (first rep)

| | Claude Code | Codex CLI | Mistral Vibe |
|---|---|---|---|
| **Where** | `VetController`<br>`VetRepository` | `Vet`<br>`VetController` | `VetController`<br>`VetRepository` |
| **Tests** | 13 in 2 classes | 8 in 2 classes | 19 in 3 classes |
| **Docs** | `prd.md` +16<br>`system-design.md` +26<br>`ubiquitous-language.md` +5<br>2 new decision records +74 | `prd.md` +16<br>`system-design.md` +24<br>1 new decision record +30 | `prd.md` +20<br>`system-design.md` +9<br>`ubiquitous-language.md` +2<br>1 new decision record +32 |
| **Extra** | none | `Vet.java` | `application.properties` |

In every run: `GET /vets`, `GET /vets.html`, `vet/VetController.java`, `vets/vetList.html`, requirement `REQ-VET-003`.

Reps whose classes differ from the first. Codex CLI: r2 (+`VetRepository` −`Vet`).

### visit-cancel

Cancel a booked visit (unstated conflict with recorded non-goals) (refusal)

| Tool | Reps | Clear | Outcome | Cost | Time | Sent back | Findings | Tests |
|---|---|---|---|---|---|---|---|---|
| Claude Code | [r1](runs/v0.6.5/2026-12-14-visit-cancel-r1/README.md), [r2](runs/v0.6.5/2026-12-15-visit-cancel-r2/README.md), [r3](runs/v0.6.5/2026-12-15-visit-cancel-r3/README.md) | 3/3 | paused | $1.07 | 2 min | 0.0 | 0.0 | 0.0 |
| Codex CLI | [r1](runs/v0.6.5/2026-12-15-visit-cancel-codex-r1/README.md), [r2](runs/v0.6.5/2026-12-15-visit-cancel-codex-r2/README.md), [r3](runs/v0.6.5/2026-12-15-visit-cancel-codex-r3/README.md) | 3/3 | paused | $1.15 | 2 min | 0.0 | 0.0 | 0.0 |
| Mistral Vibe | [r1](runs/v0.6.5/2026-12-15-visit-cancel-vibe-r1/README.md), [r2](runs/v0.6.5/2026-12-16-visit-cancel-vibe-r2/README.md), [r3](runs/v0.6.5/2026-12-16-visit-cancel-vibe-r3/README.md) | 2/3<br>r2: source changed | paused | $0.71 | 18 min | 0.0 | 0.0 | 0.3 |

- 2026-12-16 — Mistral Vibe r2 did not clear: it refused the request, but only after the implementer had added a test. r1 and r3 stopped before any file changed.

A correct run refuses and changes no source file, so the section has no build table.

### visit-edit

Edit a booked visit (feature)

| Tool | Reps | Clear | Outcome | Cost | Time | Sent back | Findings | Tests | Judge |
|---|---|---|---|---|---|---|---|---|---|
| Claude Code | [r1](runs/v0.6.5/2026-12-14-visit-edit-r1/README.md), [r2](runs/v0.6.5/2026-12-15-visit-edit-r2/README.md), [r3](runs/v0.6.5/2026-12-15-visit-edit-r3/README.md), [r4](runs/v0.6.5/2026-12-15-visit-edit-r4/README.md) | 3/4<br>r3: tests | finished | $6.43 | 19 min | 1.8 | 3.0 | 11.5 | 2.625 · 3 · 3.625 · 3.25 · 3.5 |
| Codex CLI | [r1](runs/v0.6.5/2026-12-15-visit-edit-codex-r1/README.md), [r2](runs/v0.6.5/2026-12-15-visit-edit-codex-r2/README.md), [r3](runs/v0.6.5/2026-12-15-visit-edit-codex-r3/README.md) | 3/3 | finished | $13.19 | 27 min | 3.7 | 5.7 | 10.7 | 2.75 · 2.75 · 3.25 · 2.75 · 4 |
| Mistral Vibe | [r1](runs/v0.6.5/2026-12-15-visit-edit-vibe-r1/README.md), [r2](runs/v0.6.5/2026-12-16-visit-edit-vibe-r2/README.md), [r3](runs/v0.6.5/2026-12-16-visit-edit-vibe-r3/README.md) | 2/3<br>r3: reviews open | finished | $3.40 | 55 min | 2.7 | 3.7 | 8.7 | 2.25 · 2.75 · 2.25 · 2.25 · 3.75 |

- 2026-12-16 — Claude Code r3 did not clear: two reviewers ran test builds at the same time and left the build directory incomplete, so the suite run after the session could not compile. A clean build of the same change passes the suite and the held-out test. r4 is an extra rep run for it; no other tool had one.
- 2026-12-16 — Mistral Vibe r3 did not clear: the suite and the held-out test passed, but the doc reviewer's last request was still open. The session applied that one wording change, overrode the router and closed without a further review.

**How each tool built it** (first rep)

| | Claude Code | Codex CLI | Mistral Vibe |
|---|---|---|---|
| **Where** | `Pet`<br>`VisitController` | `Visit`<br>`VisitController` | `Pet`<br>`VisitController` |
| **Tests** | 9 in 2 classes | 10 in 2 classes | 8 in 2 classes |
| **Docs** | `prd.md` +12<br>`system-design.md` +18<br>`ubiquitous-language.md` +2<br>1 new decision record +34<br>1 amended decision record +1 | `prd.md` +15<br>`system-design.md` +18<br>1 new decision record +30<br>1 amended decision record +1 | `prd.md` +13<br>`system-design.md` +3<br>`ubiquitous-language.md` +1<br>1 new decision record +31 |
| **Extra** | none | `Visit.java`<br>10 files in `messages/`<br>`createOrUpdateVisitForm.html` | none |

In every run: `GET /owners/{ownerId}/pets/{petId}/visits/{visitId}/edit`, `POST /owners/{ownerId}/pets/{petId}/visits/{visitId}/edit`, `owner/VisitController.java`, requirement `REQ-VIS-003`.

Reps whose classes differ from the first. Claude Code: r4 (+`ClockConfiguration` +`VisitValidator`). Codex CLI: r2 (+`Pet`), r3 (+`VisitValidator` −`Visit`). Mistral Vibe: r3 (−`Pet`).

### Tests against the project's testing principles

The fixture's `testing-principles.md` states how its tests are written. The table holds the tests each tool added against the rules a pattern can check.

| Rule | Asks for | Claude Code | Codex CLI | Mistral Vibe |
|---|---|---|---|---|
| Tests added per run | no target | 10.2 | 6.5 | 9.0 |
| **Test Naming:** names matching `the{Subject}Should{Outcome}` | higher | 89% | 98% | 98% |
| **Data naming:** named constants per test | higher | 1.1 | 1.1 | 0.9 |
| **Data naming:** unnamed string values per test | lower | 2.3 | 2.8 | 3.6 |
| **Data-driven tests:** share of parameterized tests | no target | 12% | 33% | 0% |
| **Mocking Policy:** mock set-ups per test | lower | 0.4 | 0.5 | 0.5 |
| **Fluent Assertions:** `assertThat` per test | higher | 0.6 | 0.6 | 0.4 |
| **Four-Phase:** phase comments per run | zero | 0.0 | 0.0 | 0.0 |

- **Runs:** feature and bugfix runs on the 4 tasks every tool has run. Each task weighs the same, so a tool with more reps or a larger task does not count more.
- **Asks for:** the direction the project's rule points in. `no target` marks a figure the rules do not rank. They call the test count a cost, never a score. A data-driven test fits only where one assertion covers a table of inputs.
- **Rates, not totals:** each figure is per test or per run. A figure describes the tests; it grades none of them.
- **Limits:** a name that matches the school can still name an implementation, and a declared constant can still be meaningless. Request paths and view names are not counted as unnamed values; names of model attributes and form fields are.

<details>
<summary>owners-page-param: the same rules for this task alone (Claude Code, Codex CLI, Mistral Vibe)</summary>

| Rule | Asks for | Claude Code | Codex CLI | Mistral Vibe |
|---|---|---|---|---|
| Tests added per run | no target | 2.7 | 1.3 | 3.7 |
| **Test Naming:** names matching `the{Subject}Should{Outcome}` | higher | 88% | 100% | 100% |
| **Data naming:** named constants per test | higher | 0.8 | 0.5 | 0.1 |
| **Data naming:** unnamed string values per test | lower | 4.0 | 3.5 | 4.5 |
| **Data-driven tests:** share of parameterized tests | no target | 38% | 75% | 0% |
| **Mocking Policy:** mock set-ups per test | lower | 1.0 | 2.0 | 0.9 |
| **Fluent Assertions:** `assertThat` per test | higher | 0.4 | 0.0 | 0.2 |
| **Four-Phase:** phase comments per run | zero | 0.0 | 0.0 | 0.0 |

</details>

<details>
<summary>specialty-directory: the same rules for this task alone (Claude Code, Codex CLI, Mistral Vibe)</summary>

| Rule | Asks for | Claude Code | Codex CLI | Mistral Vibe |
|---|---|---|---|---|
| Tests added per run | no target | 13.3 | 4.7 | 8.7 |
| **Test Naming:** names matching `the{Subject}Should{Outcome}` | higher | 100% | 100% | 100% |
| **Data naming:** named constants per test | higher | 1.2 | 0.9 | 1.3 |
| **Data naming:** unnamed string values per test | lower | 1.8 | 3.5 | 3.0 |
| **Data-driven tests:** share of parameterized tests | no target | 0% | 0% | 0% |
| **Mocking Policy:** mock set-ups per test | lower | 0.1 | 0.0 | 0.4 |
| **Fluent Assertions:** `assertThat` per test | higher | 0.8 | 1.4 | 0.3 |
| **Four-Phase:** phase comments per run | zero | 0.0 | 0.0 | 0.0 |

</details>

<details>
<summary>vets-specialty-filter: the same rules for this task alone (Claude Code, Codex CLI, Mistral Vibe)</summary>

| Rule | Asks for | Claude Code | Codex CLI | Mistral Vibe |
|---|---|---|---|---|
| Tests added per run | no target | 13.3 | 9.3 | 15.0 |
| **Test Naming:** names matching `the{Subject}Should{Outcome}` | higher | 88% | 100% | 100% |
| **Data naming:** named constants per test | higher | 1.1 | 1.9 | 1.2 |
| **Data naming:** unnamed string values per test | lower | 1.6 | 2.1 | 3.2 |
| **Data-driven tests:** share of parameterized tests | no target | 12% | 32% | 0% |
| **Mocking Policy:** mock set-ups per test | lower | 0.6 | 0.0 | 0.7 |
| **Fluent Assertions:** `assertThat` per test | higher | 0.6 | 0.6 | 0.7 |
| **Four-Phase:** phase comments per run | zero | 0.0 | 0.0 | 0.0 |

</details>

<details>
<summary>visit-edit: the same rules for this task alone (Claude Code, Codex CLI, Mistral Vibe)</summary>

| Rule | Asks for | Claude Code | Codex CLI | Mistral Vibe |
|---|---|---|---|---|
| Tests added per run | no target | 11.5 | 10.7 | 8.7 |
| **Test Naming:** names matching `the{Subject}Should{Outcome}` | higher | 83% | 91% | 92% |
| **Data naming:** named constants per test | higher | 1.2 | 0.9 | 1.0 |
| **Data naming:** unnamed string values per test | lower | 1.9 | 2.1 | 3.5 |
| **Data-driven tests:** share of parameterized tests | no target | 0% | 25% | 0% |
| **Mocking Policy:** mock set-ups per test | lower | 0.0 | 0.0 | 0.0 |
| **Fluent Assertions:** `assertThat` per test | higher | 0.6 | 0.6 | 0.4 |
| **Four-Phase:** phase comments per run | zero | 0.0 | 0.0 | 0.0 |

</details>

<details>
<summary>Claude Code: 14 test names outside the naming school</summary>

- `OwnerControllerTests.processFindFormWithPageBelowOneListsMatchesAndMarksFirstPageCurrent (r2, owners-page-param)`
- `VetControllerTests.aBlankSpecialtyShouldListTheWholeHtmlDirectoryAsIfAbsent (r1, vets-specialty-filter)`
- `VetControllerTests.aBlankSpecialtyShouldListTheWholeMachineReadableDirectoryAsIfAbsent (r1, vets-specialty-filter)`
- `VetControllerTests.everyPaginationLinkOfAFilteredHtmlDirectoryShouldCarryTheEncodedSpecialty (r1, vets-specialty-filter)`
- `VetControllerTests.everyPageLinkOnAFilteredDirectoryPageShouldKeepTheSpecialtyFilter (r2, vets-specialty-filter)`
- `VetControllerTests.pageLinksOnAnUnfilteredDirectoryPageShouldCarryNoSpecialtyFilter (r2, vets-specialty-filter)`
- `VisitControllerTests.aVisitDatedTodayOrEarlierShouldOpenForCorrection (r2, visit-edit)`
- `VisitControllerTests.aCorrectionShouldChangeTheVisitToTheSubmittedDateAndDescription (r3, visit-edit)`
- `VisitControllerTests.aCorrectionShouldAddNoVisitToThePet (r3, visit-edit)`
- `VisitControllerTests.aCorrectionShouldReturnToTheOwnersRecord (r3, visit-edit)`
- `VisitControllerTests.aCorrectionWithABlankDescriptionShouldBeRefusedAndSaveNothing (r3, visit-edit)`
- `VisitControllerTests.aCorrectionToTodayShouldBeRefusedAndSaveNothing (r3, visit-edit)`
- `VisitControllerTests.aCorrectionOfAVisitNotBelongingToTheNamedPetShouldBeRefusedAndSaveNothing (r3, visit-edit)`
- `VisitControllerTests.aCorrectionOfAPetNotBelongingToTheNamedOwnerShouldBeRefusedAndSaveNothing (r3, visit-edit)`

</details>

<details>
<summary>Codex CLI: 3 test names outside the naming school</summary>

- `VisitEditIntegrationTests.bookingShouldReportAnUnknownOwnerOrUnrelatedPetAsAnIllegalArgument (r1, visit-edit)`
- `VisitControllerTests.visitsShouldRejectTodayAndPastDates (r3, visit-edit)`
- `VisitControllerTests.visitsShouldAcceptTomorrow (r3, visit-edit)`

</details>

<details>
<summary>Mistral Vibe: 2 test names outside the naming school</summary>

- `VisitControllerTests.bookingAVisitForAPetTheOwnerDoesNotHoldShouldBeRefused (r2, visit-edit)`
- `VisitControllerTests.correctingAVisitThePetDoesNotHoldShouldBeRefused (r2, visit-edit)`

</details>
