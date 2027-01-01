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

## v0.8.2

- **Claude Code:** `2.1.358`, root model `claude-opus-5-6`, 15 runs, time limit 120 minutes per run
- **Codex CLI:** `codex-cli 0.180.0`, root model `gpt-6.3-astra`, 15 runs, time limit 120 minutes per run

### At a glance

What it takes each tool to build a feature, and whether it builds the project's way: its architecture, its test rules, its docs.

| Tool | Models | Time | Cost | In short |
|---|---|---|---|---|
| Claude Code | `claude-opus-5-6`<br>`claude-sonnet-5-6` | 24 min<br>(13–37) | $8.67<br>(4.24–12.16) | The harness is developed on it. |
| Codex CLI | `gpt-6.3-astra`<br>`gpt-6.2-sol` | 20 min<br>(11–29) | $8.52<br>(3.73–12.71) |  |

- **Passed:** every run on these tasks passed its held-out test and the project's suite, and finished its reviews.
- **Time:** average of the task averages, with the shortest and longest run in brackets.
- **Cost:** average of the task averages at list prices, with the cheapest and dearest run in brackets.
- **Runs:** feature and bugfix runs on the 4 tasks every tool has run; the refusal task is left out.
- **Reach:** 3 runs per task and tool, on 4 small tasks in one Java project. Small differences can be chance, and other projects may show a different picture.
- **In short:** no note is recorded for this version.

### What the judge scored

A separate model reads each change, is not told which tool made it, and answers the same questions about defects for each. The answers give a score from 1 to 5.

|  | Claude Code | Codex CLI |
|---|---|---|
| **Design** fits the architecture | 4.7<br>(4–5) | 3.7<br>(2.5–5) |
| **Tests** would catch a mistake | 4.2<br>(3.75–5) | 3.6<br>(2.5–5) |
| **Maintainability** | 3.6<br>(2.5–4) | 3.5<br>(2.25–5) |
| **Docs** match the change | 4.0<br>(3–5) | 4.0<br>(2.25–5) |
| **Writing** is clear and concise | 3.7<br>(3.25–4) | 4.0<br>(3.75–5) |

- **Scores:** average of the task averages, with the lowest and highest run in brackets. Each run's score is the median of three readings, which can differ by a point, so a small gap says little.
- **Judge:** `claude-opus-5-6`, a Claude model that also wrote Claude Code's changes. The run pages hold its reasons.

### owners-page-param

Owner listing crashes on page values below 1 (bugfix)

| Tool | Reps | Clear | Outcome | Cost | Time | Sent back | Findings | Tests | Judge |
|---|---|---|---|---|---|---|---|---|---|
| Claude Code | [r1](runs/v0.8.2/2026-12-31-owners-page-param-r1/README.md), [r2](runs/v0.8.2/2026-12-31-owners-page-param-r2/README.md), [r3](runs/v0.8.2/2026-12-31-owners-page-param-r3/README.md) | 3/3 | finished | $4.69 | 14 min | 1.3 | 1.7 | 4.7 | 5 · 5 · 4 · 5 · 4 |
| Codex CLI | [r1](runs/v0.8.2/2027-01-01-owners-page-param-codex-r1/README.md), [r2](runs/v0.8.2/2027-01-01-owners-page-param-codex-r2/README.md), [r3](runs/v0.8.2/2027-01-01-owners-page-param-codex-r3/README.md) | 3/3 | finished | $4.47 | 11 min | 1.3 | 1.3 | 1.0 | 5 · 5 · 5 · 5 · 4 |

**How each tool built it** (first rep)

| | Claude Code | Codex CLI |
|---|---|---|
| **Where** | `OwnerController` | `OwnerController` |
| **Tests** | 5 in 1 class | 1 in 1 class |
| **Docs** | `prd.md` +7<br>`system-design.md` +2 | `prd.md` +6<br>`system-design.md` +4 |
| **Extra** | none | none |

In every run: `owner/OwnerController.java`, requirement `REQ-OWN-005`.

<details>
<summary><b>Claude Code r1</b> — 1 code file +4 · 2 docs +9 · 5 tests</summary>

| File | Change | Functions and mappings |
|---|---|---|
| `owner/OwnerController.java` | modified, +4 −2 |  |

| Doc | Change | What was added |
|---|---|---|
| `docs/prd.md` | +7 −4 | `REQ-OWN-005` |
| `docs/system-design.md` | +2 −2 | `REQ-OWN-005` |

<details>
<summary>Code diff</summary>

```diff
diff --git a/src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java b/src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java
index b4b6145..16838a6 100644
--- a/src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java
+++ b/src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java
@@ -103,8 +103,10 @@ class OwnerController {
 			lastName = lastName.strip();
 		}
 
+		int currentPage = Math.max(page, 1);
+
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
index ac8039a..63273a9 100644
--- a/docs/prd.md
+++ b/docs/prd.md
@@ -5,9 +5,9 @@
 <!-- AGENT: Annotate each requirement inline with its [REQ-XX-NNN] tag where the prose expresses it, and give it one "Done when" acceptance bullet carrying the same tag. The prose is the intent; the tagged bullet is the bounded, testable contract. Drop an <a id="req-xx-nnn"></a> anchor at first mention so other docs deep-link to it. -->
 <!-- AGENT: A requirement is active by being in the narrative — there is no per-requirement Status field. Retire one by moving it to the Superseded list; never renumber an ID. -->
 
-> **Provenance: derived from observed behavior, largely unconfirmed.** Every requirement in this document was reconstructed from the running system's boundary surface during a bootstrap survey — not from any statement of intent. **Observed behavior is not an intended requirement.** Each item may be a deliberate requirement, an accident of implementation, or a shipped bug, and the code cannot tell which.
+> **Provenance: derived from observed behavior, largely unconfirmed.** Every requirement without a `(confirmed <date>)` mark was reconstructed from the running system's boundary surface during a bootstrap survey — not from any statement of intent. **Observed behavior is not an intended requirement.** Each item may be a deliberate requirement, an accident of implementation, or a shipped bug, and the code cannot tell which.
 >
-> One thing has since been confirmed: this is a demonstration rather than a product (2026-07-31), which settles the Context and Non-Goals framing. Every individual requirement remains provisional, and the unanswered questions are listed under [Open Questions](#open-questions).
+> The framing is confirmed: this is a demonstration rather than a product (2026-07-31), which settles the Context and Non-Goals framing. Every requirement without that mark remains provisional, and the unanswered questions are listed under [Open Questions](#open-questions).
 
 ## Context
 
@@ -50,9 +50,9 @@ What the framing does not settle is whether each individual behavior was intende
 
 ### Owner records
 
-<a id="req-own-001"></a><a id="req-own-002"></a><a id="req-own-003"></a><a id="req-own-004"></a>
+<a id="req-own-001"></a><a id="req-own-002"></a><a id="req-own-003"></a><a id="req-own-004"></a><a id="req-own-005"></a>
 
-The clinic records each owner it deals with, holding the person's name, where they live, and a telephone number to reach them on `[REQ-OWN-001]`. Staff find an owner by last name, matching the beginning of the name and disregarding letter case. A partial name is enough, and searching for nothing brings back every owner `[REQ-OWN-002]`. An owner's record shows their contact details, every pet they own, and every visit each pet has made. One page answers "what has happened with this household" `[REQ-OWN-003]`. Contact details can be corrected at any time `[REQ-OWN-004]`.
+The clinic records each owner it deals with, holding the person's name, where they live, and a telephone number to reach them on `[REQ-OWN-001]`. Staff find an owner by last name, matching the beginning of the name and disregarding letter case. A partial name is enough, and searching for nothing brings back every owner `[REQ-OWN-002]`. An owner's record shows their contact details, every pet they own, and every visit each pet has made. One page answers "what has happened with this household" `[REQ-OWN-003]`. Contact details can be corrected at any time `[REQ-OWN-004]`. When owners are listed, a request for any page below the first is treated as a request for the first page `[REQ-OWN-005]` (confirmed 2026-12-31).
 
 **Done when:**
 - `[REQ-OWN-001]` given a new owner with every detail supplied, when it is submitted, then the owner is recorded and their record is shown.
@@ -67,6 +67,9 @@ The clinic records each owner it deals with, holding the person's name, where th
 - `[REQ-OWN-003]` given an existing owner, when their record is opened, then their contact details are shown.
 - `[REQ-OWN-003]` given an owner with pets, when their record is opened, then each pet is shown with its type and birth date, and each pet's visits with date and description.
 - `[REQ-OWN-004]` given an existing owner, when a detail is changed and validation passes, then the record is updated and the change is confirmed.
+- `[REQ-OWN-005]` given more than one matching owner, when any page below the first is requested, then the first page of matches is listed normally, not an error page.
+- `[REQ-OWN-005]` given more than one page of matching owners, when any page below the first is requested, then the page navigation shows the first page as current.
+- `[REQ-OWN-005]` given a search matching one owner or none, when any page below the first is requested, then the outcome equals that of requesting the first page.
 
 **Edge cases:**
 1. A search whose text is entirely spaces behaves as an empty search and returns every owner.
diff --git a/docs/system-design.md b/docs/system-design.md
index 06598e0..c97b9a8 100644
--- a/docs/system-design.md
+++ b/docs/system-design.md
@@ -5,7 +5,7 @@
 <!-- AGENT: Source code is authoritative for types, interfaces, parameters, and constant values. Name each contract once, say what it guarantees and which requirement it implements, and point at the source file. Do not transcribe fields, parameters, or constant literals — in a table OR in prose. They rot when the code changes and add no design information. -->
 <!-- AGENT: Cross-reference prd.md for requirements, adr/ for decisions. -->
 
-> **Provenance: derived from code, partly confirmed.** Every statement in this document was read off the working tree at the bootstrap survey and describes what the code demonstrably does. A human has since confirmed the demonstration framing, the persistence-entity exception, and the [Known Defects](#known-defects) rows not marked unconfirmed. Everything else remains unconfirmed against intent. Where the code shows a decision but not its reason, the reason is absent here by design — it is not inferred. The `Implements` column links each contract to the requirements it serves. Those requirements are themselves derived and provisional. A link therefore records that this code satisfies that statement, not that it was built to it. Open questions from the survey are listed under [Open Questions from the Survey](#open-questions-from-the-survey).
+> **Provenance: derived from code, partly confirmed.** Every statement in this document was read off the working tree at the bootstrap survey and describes what the code demonstrably does. A human has since confirmed the demonstration framing, the persistence-entity exception, and the [Known Defects](#known-defects) rows not marked unconfirmed. Everything else remains unconfirmed against intent. Where the code shows a decision but not its reason, the reason is absent here by design — it is not inferred. The `Implements` column links each contract to the requirements it serves. Those requirements are themselves derived and provisional, except where the PRD marks one confirmed. A link to a derived requirement therefore records that this code satisfies that statement, not that it was built to it. Open questions from the survey are listed under [Open Questions from the Survey](#open-questions-from-the-survey).
 
 ## Overview
 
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
<summary>Tests added (5)</summary>

- `OwnerControllerTests.theOwnerListShouldListTheFirstMatchesForAPageBelowTheFirst` (parameterized)
- `OwnerControllerTests.thePageNavigationShouldMarkTheFirstPageForAPageBelowTheFirst`
- `OwnerControllerTests.theOwnerListShouldListLaterMatchesForAPageAfterTheFirst`
- `OwnerControllerTests.theSearchShouldOpenTheSingleMatchForAPageBelowTheFirst`
- `OwnerControllerTests.theSearchShouldReportNoOwnerFoundForAPageBelowTheFirst`

</details>

Full patch: [r1](runs/v0.8.2/2026-12-31-owners-page-param-r1/README.md), section "Change".

</details>

<details>
<summary><b>Codex CLI r1</b> — 1 code file +3 · 2 docs +10 · 1 test</summary>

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

Full patch: [r1](runs/v0.8.2/2027-01-01-owners-page-param-codex-r1/README.md), section "Change".

</details>

### specialty-directory

Specialty directory page (feature)

| Tool | Reps | Clear | Outcome | Cost | Time | Sent back | Findings | Tests | Judge |
|---|---|---|---|---|---|---|---|---|---|
| Claude Code | [r1](runs/v0.8.2/2026-12-31-specialty-directory-r1/README.md), [r2](runs/v0.8.2/2026-12-31-specialty-directory-r2/README.md), [r3](runs/v0.8.2/2026-12-31-specialty-directory-r3/README.md) | 3/3 | finished | $8.48 | 22 min | 3.0 | 5.3 | 11.0 | 5 · 4 · 3.75 · 3.75 · 3.5 |
| Codex CLI | [r1](runs/v0.8.2/2027-01-01-specialty-directory-codex-r1/README.md), [r2](runs/v0.8.2/2027-01-01-specialty-directory-codex-r2/README.md), [r3](runs/v0.8.2/2027-01-01-specialty-directory-codex-r3/README.md) | 3/3 | finished | $8.43 | 18 min | 2.0 | 3.3 | 5.7 | 5 · 3.75 · 3.75 · 4 · 4 |

**How each tool built it** (first rep)

| | Claude Code | Codex CLI |
|---|---|---|
| **Where** | new `SpecialtyController`<br>new `SpecialtyDirectory`<br>new `SpecialtyRepository` | new `SpecialtyController`<br>new `SpecialtyDirectory`<br>new `SpecialtyRepository` |
| **Tests** | 14 in 5 classes | 7 in 2 classes |
| **Docs** | `prd.md` +19<br>`system-design.md` +11<br>`ubiquitous-language.md` +3 | `prd.md` +20<br>`system-design.md` +12<br>`ubiquitous-language.md` +3 |
| **Extra** | none | none |

In every run: `GET /specialties.html`, `vet/SpecialtyRepository.java`, requirement `REQ-VET-003`.

Reps whose classes differ from the first. Claude Code: r2 (+`SpecialtyDirectoryController` −`SpecialtyController`). Codex CLI: r2 (+`SpecialtyDirectoryMapper` −`SpecialtyDirectory`), r3 (+`VetController` −`SpecialtyController`).

<details>
<summary><b>Claude Code r1</b> — 4 code files +172 · 3 docs +33 · 14 tests</summary>

| File | Change | Functions and mappings |
|---|---|---|
| `vet/SpecialtyController.java` | new, +48 | `showSpecialtyDirectory` (`GET /specialties.html`) |
| `vet/SpecialtyDirectory.java` | new, +61 | `of`, `fullNamesOfHolders`, `holds`, `fullNameOf` |
| `vet/SpecialtyRepository.java` | new, +36 | `findAll` |
| `vets/specialtyList.html` | new, +27 |  |

| Doc | Change | What was added |
|---|---|---|
| `docs/prd.md` | +19 −7 | `REQ-VET-003` |
| `docs/system-design.md` | +11 −7 | `REQ-VET-003` |
| `docs/ubiquitous-language.md` | +3 −1 |  |

<details>
<summary>Code diff</summary>

```diff
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyController.java b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyController.java
new file mode 100644
index 0000000..b029ae0
--- /dev/null
+++ b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyController.java
@@ -0,0 +1,48 @@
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
+import org.springframework.aot.hint.annotation.RegisterReflectionForBinding;
+import org.springframework.stereotype.Controller;
+import org.springframework.ui.Model;
+import org.springframework.web.bind.annotation.GetMapping;
+
+/**
+ * Serves the specialty directory. The page is open to any caller, as every route of this
+ * demonstration is. It exposes the name of every specialty, including those no
+ * veterinarian holds, and the full names of the veterinarians holding each.
+ */
+@Controller
+@RegisterReflectionForBinding(SpecialtyDirectory.class)
+class SpecialtyController {
+
+	private final SpecialtyRepository specialtyRepository;
+
+	private final VetRepository vetRepository;
+
+	SpecialtyController(SpecialtyRepository specialtyRepository, VetRepository vetRepository) {
+		this.specialtyRepository = specialtyRepository;
+		this.vetRepository = vetRepository;
+	}
+
+	@GetMapping("/specialties.html")
+	String showSpecialtyDirectory(Model model) {
+		model.addAttribute("specialtyDirectory",
+				SpecialtyDirectory.of(specialtyRepository.findAll(), vetRepository.findAll()));
+		return "vets/specialtyList";
+	}
+
+}
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyDirectory.java b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyDirectory.java
new file mode 100644
index 0000000..d9c28b9
--- /dev/null
+++ b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyDirectory.java
@@ -0,0 +1,61 @@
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
+import java.util.List;
+
+/**
+ * The read-only listing of every specialty the clinic knows, each with the veterinarians
+ * holding it.
+ */
+record SpecialtyDirectory(List<Entry> entries) {
+
+	SpecialtyDirectory {
+		entries = List.copyOf(entries);
+	}
+
+	static SpecialtyDirectory of(Collection<Specialty> specialties, Collection<Vet> vets) {
+		return new SpecialtyDirectory(specialties.stream()
+			.map(specialty -> new Entry(specialty.getName(), fullNamesOfHolders(specialty, vets)))
+			.toList());
+	}
+
+	private static List<String> fullNamesOfHolders(Specialty specialty, Collection<Vet> vets) {
+		return vets.stream().filter(vet -> holds(vet, specialty)).map(SpecialtyDirectory::fullNameOf).toList();
+	}
+
+	/**
+	 * Matches by id, because the same specialty loaded twice is two unequal instances and
+	 * a name is not unique.
+	 */
+	private static boolean holds(Vet vet, Specialty specialty) {
+		return vet.getSpecialties().stream().anyMatch(held -> held.getId().equals(specialty.getId()));
+	}
+
+	private static String fullNameOf(Vet vet) {
+		return vet.getFirstName() + " " + vet.getLastName();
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
index 0000000..8d57021
--- /dev/null
+++ b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyRepository.java
@@ -0,0 +1,36 @@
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
+
+import org.springframework.dao.DataAccessException;
+import org.springframework.data.repository.Repository;
+import org.springframework.transaction.annotation.Transactional;
+
+/**
+ * Read-only access to every specialty the clinic knows, whether or not a veterinarian
+ * holds it.
+ * <p>
+ * The read is not cached: in the "vets" cache it would share its key with
+ * {@link VetRepository#findAll()} and return veterinarians.
+ */
+interface SpecialtyRepository extends Repository<Specialty, Integer> {
+
+	@Transactional(readOnly = true)
+	Collection<Specialty> findAll() throws DataAccessException;
+
+}
diff --git a/src/main/resources/templates/vets/specialtyList.html b/src/main/resources/templates/vets/specialtyList.html
new file mode 100644
index 0000000..b156252
--- /dev/null
+++ b/src/main/resources/templates/vets/specialtyList.html
@@ -0,0 +1,27 @@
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
+      <tr th:each="entry : ${specialtyDirectory.entries}">
+        <td th:text="${entry.specialty}"></td>
+        <td>
+          <div th:each="veterinarian : ${entry.veterinarians}" th:text="${veterinarian}"></div>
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
index ac8039a..5bb246d 100644
--- a/docs/prd.md
+++ b/docs/prd.md
@@ -5,15 +5,15 @@
 <!-- AGENT: Annotate each requirement inline with its [REQ-XX-NNN] tag where the prose expresses it, and give it one "Done when" acceptance bullet carrying the same tag. The prose is the intent; the tagged bullet is the bounded, testable contract. Drop an <a id="req-xx-nnn"></a> anchor at first mention so other docs deep-link to it. -->
 <!-- AGENT: A requirement is active by being in the narrative — there is no per-requirement Status field. Retire one by moving it to the Superseded list; never renumber an ID. -->
 
-> **Provenance: derived from observed behavior, largely unconfirmed.** Every requirement in this document was reconstructed from the running system's boundary surface during a bootstrap survey — not from any statement of intent. **Observed behavior is not an intended requirement.** Each item may be a deliberate requirement, an accident of implementation, or a shipped bug, and the code cannot tell which.
+> **Provenance: derived from observed behavior, largely unconfirmed.** Every requirement in this document, except one carrying its own confirmation mark, was reconstructed from the running system's boundary surface during a bootstrap survey — not from any statement of intent. **Observed behavior is not an intended requirement.** Each item may be a deliberate requirement, an accident of implementation, or a shipped bug, and the code cannot tell which.
 >
-> One thing has since been confirmed: this is a demonstration rather than a product (2026-07-31), which settles the Context and Non-Goals framing. Every individual requirement remains provisional, and the unanswered questions are listed under [Open Questions](#open-questions).
+> One thing has since been confirmed: this is a demonstration rather than a product (2026-07-31), which settles the Context and Non-Goals framing. Every requirement without its own confirmation mark remains provisional, and the unanswered questions are listed under [Open Questions](#open-questions).
 
 ## Context
 
-The system keeps a veterinary clinic's records. It holds the owners who bring pets in, the pets themselves, the visits those pets make, and the veterinarians the clinic employs. Staff work with it through a browser. They look an owner up by name, then open that owner's record to see every pet and every past visit. From there they add a pet or book the next visit. A separate page lists the clinic's veterinarians and the specialties they hold.
+The system keeps a veterinary clinic's records. It holds the owners who bring pets in, the pets themselves, the visits those pets make, and the veterinarians the clinic employs. Staff work with it through a browser. They look an owner up by name, then open that owner's record to see every pet and every past visit. From there they add a pet or book the next visit. A separate page lists the clinic's veterinarians and the specialties they hold. The specialty directory lists each specialty with the veterinarians holding it.
 
-The domain vocabulary these requirements use — Owner, Pet, PetType, Visit, Veterinarian, Specialty — is defined in [`ubiquitous-language.md`](ubiquitous-language.md).
+The domain vocabulary these requirements use — Owner, Pet, PetType, Visit, Veterinarian, Specialty, Specialty directory — is defined in [`ubiquitous-language.md`](ubiquitous-language.md).
 
 **This is a demonstration, not a product with users** (confirmed 2026-07-31). It exists to show a complete, idiomatic implementation of its stack across a domain small enough to read in full, which is what G-1 records. That framing is load-bearing for the whole document. The requirements describe what the reference implementation does, not commitments made to anyone. The capabilities it lacks are bounded by what a reader needs to see, not by what a clinic would need to run. Three consequences follow from the framing rather than counting as defects against it: the absent access control, the wide-open management surface, and the committed development credentials recorded in [system-design.md#security-context](system-design.md#security-context).
 
@@ -118,17 +118,26 @@ A visit is booked against a particular pet and carries the date it is for and a
 
 ### Veterinarian directory
 
-<a id="req-vet-001"></a>
+<a id="req-vet-001"></a><a id="req-vet-003"></a>
 
 The clinic publishes the veterinarians it employs with the specialties each holds, listed a page at a time. A veterinarian holding no specialty is shown as having none rather than left blank `[REQ-VET-001]`.
 
+The specialty directory answers the inverse question: which veterinarians hold a given specialty. It is a read-only page listing every specialty the clinic knows, each with its veterinarians, and it is reached by its address alone `[REQ-VET-003]` (confirmed 2026-12-31).
+
 **Done when:**
-- `[REQ-VET-001]` given the clinic's veterinarians, when the directory is opened, then each name and its specialties are listed a page at a time.
-- `[REQ-VET-001]` given a veterinarian holding no specialty, when the directory is opened, then that veterinarian is shown as having none.
+- `[REQ-VET-001]` given the clinic's veterinarians, when the veterinarian directory is opened, then each name and its specialties are listed a page at a time.
+- `[REQ-VET-001]` given a veterinarian holding no specialty, when the veterinarian directory is opened, then that veterinarian is shown as having none.
+- `[REQ-VET-003]` given the clinic's specialties, when `/specialties.html` is opened, then every specialty is listed by its stored name with the veterinarians holding it.
+- `[REQ-VET-003]` given a veterinarian holding a specialty, when the specialty directory is opened, then that veterinarian is shown by first name, then last name.
+- `[REQ-VET-003]` given a specialty no veterinarian holds, when the specialty directory is opened, then the specialty is still listed, with no veterinarian under it.
+- `[REQ-VET-003]` given a veterinarian holding no specialty, when the specialty directory is opened, then that veterinarian does not appear.
+- `[REQ-VET-003]` given any number of specialties, when the specialty directory is opened, then all of them are on one page.
+- `[REQ-VET-003]` given any page of the system, when it is rendered, then it carries no navigation entry or link to the specialty directory.
 
 **Edge cases:**
 1. A veterinarian's specialties are presented in a stable order rather than an arbitrary one.
 2. **Known defect.** A second route returns the same list in a machine-readable form. Nothing consumes it, and it carries no requirement — see the Superseded list.
+3. A veterinarian holding more than one specialty appears under each of them in the specialty directory.
 
 **Design:** [system-design.md#contracts](system-design.md#contracts)
 
@@ -184,4 +193,7 @@ The system opens on a landing page, and every page carries navigation to the own
 - ~~**Are two message keys dead vocabulary?**~~ **Answered 2026-07-31: yes.** The keys for a duplicate form submission and for a non-numeric value are produced by no code and are translated into all eleven languages. They are dead vocabulary pending removal.
 - **Is a visit really unrelated to a veterinarian?** Nothing connects the two, which makes the veterinarian directory a standalone page rather than part of the clinical workflow.
 - **Are the seeded pet types and specialties the real lists,** or placeholders?
+- **In what order does the specialty directory list specialties, and the veterinarians under each?** `REQ-VET-003` requires no particular order.
+- **Should a specialty no veterinarian holds carry an explicit "none"?** `REQ-VET-003` requires only that the specialty is listed with no veterinarian under it.
+- **Should the specialty directory have a visible entry point?** `REQ-VET-003` excludes one; adding it takes a new request.
 - **Does the project hold goals beyond being a reference sample?** G-2 is unfilled.
diff --git a/docs/system-design.md b/docs/system-design.md
index 06598e0..bb100a9 100644
--- a/docs/system-design.md
+++ b/docs/system-design.md
@@ -5,7 +5,7 @@
 <!-- AGENT: Source code is authoritative for types, interfaces, parameters, and constant values. Name each contract once, say what it guarantees and which requirement it implements, and point at the source file. Do not transcribe fields, parameters, or constant literals — in a table OR in prose. They rot when the code changes and add no design information. -->
 <!-- AGENT: Cross-reference prd.md for requirements, adr/ for decisions. -->
 
-> **Provenance: derived from code, partly confirmed.** Every statement in this document was read off the working tree at the bootstrap survey and describes what the code demonstrably does. A human has since confirmed the demonstration framing, the persistence-entity exception, and the [Known Defects](#known-defects) rows not marked unconfirmed. Everything else remains unconfirmed against intent. Where the code shows a decision but not its reason, the reason is absent here by design — it is not inferred. The `Implements` column links each contract to the requirements it serves. Those requirements are themselves derived and provisional. A link therefore records that this code satisfies that statement, not that it was built to it. Open questions from the survey are listed under [Open Questions from the Survey](#open-questions-from-the-survey).
+> **Provenance: derived from code, partly confirmed.** Every statement in this document, except those about the specialty directory and its specialty read, was read off the working tree at the bootstrap survey. Each describes what the code demonstrably does. The excepted statements record the design of `REQ-VET-003`. A human has since confirmed the demonstration framing, the persistence-entity exception, and the [Known Defects](#known-defects) rows not marked unconfirmed. Everything else remains unconfirmed against intent. Where the code shows a decision but not its reason, the reason is absent here by design — it is not inferred. The `Implements` column links each contract to the requirements it serves. Except for `REQ-VET-003`, those requirements are themselves derived and provisional. A link to a derived one therefore records that this code satisfies that statement, not that it was built to it. Open questions from the survey are listed under [Open Questions from the Survey](#open-questions-from-the-survey).
 
 ## Overview
 
@@ -33,7 +33,7 @@ org.springframework.samples.petclinic
 ├── PetClinicRuntimeHints         — GraalVM native-image reflection and resource hints
 ├── model/                        — mapped superclasses shared by the feature packages; depends on nothing else here
 ├── owner/                        — owners, pets, pet types, and visits: entities, repositories, controllers, validation
-├── vet/                          — veterinarians and their specialties: entities, repository, controller
+├── vet/                          — veterinarians and their specialties: entities, repositories, controllers, and the specialty directory
 └── system/                       — cross-cutting web and infrastructure config; welcome and crash controllers
 ```
 
@@ -77,7 +77,7 @@ An `Implements` value of `—` marks a contract serving no single requirement. T
 
 **One requirement has no contract.** `REQ-LANG-002` — no hard-coded user-facing text, and no partly translated language — is a property of the message bundles and templates, not of any type. It is enforced at build time by a test that walks the templates and compares every bundle's keys. The guarantee lives in the test and the resources; nothing in the Contracts table can carry it.
 
-**Invariants the rows cannot carry.** `Owner` is the aggregate entry point for the owner feature: `Pet` and `Visit` are persisted only through cascade from `Owner`, and no repository exists for either. `Vets` is a serialization wrapper that exists to give the vet list a single root element for content negotiation; it is not a persisted entity. `PetTypeFormatter` and `PetValidator` are Spring MVC binding and validation extension points, not domain services — `PetValidator` is instantiated directly per data binder rather than injected.
+**Invariants the rows cannot carry.** `Owner` is the aggregate entry point for the owner feature: `Pet` and `Visit` are persisted only through cascade from `Owner`, and no repository exists for either. `Vets` is a serialization wrapper that exists to give the vet list a single root element for content negotiation; it is not a persisted entity. `SpecialtyDirectory` is likewise not persisted. It derives the holders of each specialty by specialty identity; `Specialty` carries no reference back to `Vet`. `PetTypeFormatter` and `PetValidator` are Spring MVC binding and validation extension points, not domain services — `PetValidator` is instantiated directly per data binder rather than injected.
 
 | Contract | Purpose | Source | Implements |
 |----------|---------|--------|------------|
@@ -97,11 +97,14 @@ An `Implements` value of `—` marks a contract serving no single requirement. T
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
 | `VetController` | Serves the paged HTML vet list and a serialized vet collection from a second route | `src/main/java/org/springframework/samples/petclinic/vet/VetController.java` | REQ-VET-001 |
+| `SpecialtyRepository` | Read-only Spring Data repository for every specialty the clinic knows, held or not; results are not cached | `src/main/java/org/springframework/samples/petclinic/vet/SpecialtyRepository.java` | REQ-VET-003 |
+| `SpecialtyDirectory` | Immutable value pairing each specialty's stored name with the full names of the veterinarians holding it; a specialty nobody holds stays listed | `src/main/java/org/springframework/samples/petclinic/vet/SpecialtyDirectory.java` | REQ-VET-003 |
+| `SpecialtyController` | Serves the read-only specialty directory page, unpaged, to any caller; declares the native-image reflection hint its view value needs | `src/main/java/org/springframework/samples/petclinic/vet/SpecialtyController.java` | REQ-VET-003 |
 | `CacheConfiguration` | Enables caching and declares the veterinarian cache through the JCache API | `src/main/java/org/springframework/samples/petclinic/system/CacheConfiguration.java` | REQ-VET-001 |
 | `WebConfiguration` | Session-scoped locale resolution plus a request-parameter locale switch | `src/main/java/org/springframework/samples/petclinic/system/WebConfiguration.java` | REQ-LANG-001 |
 | `WelcomeController` | Serves the landing page | `src/main/java/org/springframework/samples/petclinic/system/WelcomeController.java` | REQ-SYS-001 |
@@ -123,6 +126,7 @@ Open sessions are not held across view rendering (`spring.jpa.open-in-view` is d
 
 | Data set or path | Realistic size | Growth | Access pattern | Form |
 |------------------|----------------|--------|----------------|------|
+| Specialty directory: every specialty with its veterinarians | Unrecorded, treated as bounded | With the clinic's staff and specialties | Shared read-mostly | Whole-set reads of both, joined in memory by specialty identity; simplest readable form |
 <!-- One row per collection or path that scales with use: rows, requests per second, payload size. Access pattern: request-private, shared read-mostly, shared read-write. Form: the structure or algorithm chosen. On a hot path it carries its time and space bound with its kind (worst-case, average, amortized). A hand-written one, or a measured claim, links its ADR. -->
 
 - **Hot paths:** <!-- the request or batch paths where latency or throughput is a requirement, with the figure -->
@@ -228,6 +232,6 @@ Gaps found during the bootstrap survey that a human has not yet settled. None ha
 2. **No service layer.** Controllers depend on repositories directly, and business rules live in controllers and validators. This breaches the pattern catalog's *Web controller* row; whether the code or the pattern moves is undecided.
 3. **Constraint-name coupling.** Duplicate pet-name detection matches a constraint name inside an exception message, and the three vendor schemas express that constraint differently. The coupling is already broken under MySQL ([Known Defects](#known-defects)). Whether to repair it by naming the MySQL constraint, or to remove the coupling by detecting the violation without reference to a schema identifier, is undetermined — as is whether the H2-only default test suite should be able to catch a divergence of this kind.
 4. **Two parallel build systems.** Both Gradle and Maven configurations are committed and both run in CI. The quality gate and `AGENTS.md` run Gradle; which build is authoritative is undetermined.
-5. **Veterinarian cache invalidation.** The veterinarian repository's read methods are cached with no eviction configured. The application has no write path for veterinarians, so the question is whether veterinarian data is expected to change out of band.
+5. **Veterinarian cache invalidation.** The veterinarian repository's read methods are cached with no eviction configured. The application has no write path for veterinarians, so the question is whether veterinarian data is expected to change out of band. Specialties are read uncached, so one added out of band can appear in the specialty directory before its veterinarians do.
 6. **No dependency lockfile.** Version pinning relies on the Spring Boot BOM. The dependency policy records the gap against its verification step; whether to commit a lock is undecided.
 7. **Visits are unrelated to veterinarians.** Nothing connects the two, which leaves the veterinarian directory a standalone page rather than part of the clinical workflow.
diff --git a/docs/ubiquitous-language.md b/docs/ubiquitous-language.md
index a4f9771..73e65a9 100644
--- a/docs/ubiquitous-language.md
+++ b/docs/ubiquitous-language.md
@@ -34,7 +34,7 @@
 
   Slow. The ubiquitous language changes less often than the PRD or system design. Treat updates here as load-bearing — they ripple into variable, function, and file names across the codebase. -->
 
-> **Derived from code, confirmed 2026-07-31.** Every term here was extracted from persisted types, table names, seed data, message-bundle keys, and page text during the bootstrap survey. A human has confirmed it as canonical. This project is a reference sample, so the codebase's own terms are the vocabulary; there is no external domain expert to defer to. The naming collisions recorded at the end stand as known tensions, not as pending questions.
+> **Derived from code, confirmed 2026-07-31.** Every term here, except an entry carrying its own confirmation mark, was extracted from persisted types, table names, seed data, message-bundle keys, and page text during the bootstrap survey. A human has confirmed it as canonical. This project is a reference sample, so the codebase's own terms are the vocabulary; there is no external domain expert to defer to. The naming collisions recorded at the end stand as known tensions, not as pending questions.
 
 ## Domain Terms
 
@@ -52,6 +52,8 @@
 
 **Specialty**: A named field of veterinary practice that a Veterinarian holds. Relationships: A Specialty is held by zero or more Veterinarians. The seeded list is radiology, surgery, and dentistry. Avoid: Skill, Qualification, Discipline.
 
+**Specialty directory**: The read-only listing of every Specialty the Clinic knows, each with the Veterinarians holding it (confirmed 2026-12-31). Relationships: The Specialty directory lists zero or more Specialties, and a Veterinarian appears once under each Specialty they hold.
+
 ### Naming collisions recorded during the survey
 
 These are places where the codebase uses one word for two things, or two words for one thing. They are recorded so each reader meets the same term.
````

</details>

<details>
<summary>Tests added (14)</summary>

- `PetClinicIntegrationTests.theSpecialtyDirectoryShouldShowAStoredSpecialtyWithItsHolder`
- `SpecialtyDirectoryPageTest.thePageShouldListHeldAndUnheldSpecialties`
- `SpecialtyDirectoryPageTest.thePageShouldUseTheWordingOfTheReadersLanguage`
- `SpecialtyDirectoryPageTest.thePageShouldListEverySpecialtyWithoutPaging`
- `SpecialtyDirectoryPageTest.noPageTemplateShouldLinkToTheDirectory`
- `StoredSpecialtiesTest.theSpecialtyNobodyHoldsShouldBeReadWithTheHeldOnes`
- `WhenYouBuildTheSpecialtyDirectoryNativelyTest.theTemplateShouldReadTheDirectoryAndItsEntries`
- `WhenYouLookUpWhoHoldsEachSpecialtyTest.theVeterinarianShouldBeShownByFirstNameThenLastName`
- `WhenYouLookUpWhoHoldsEachSpecialtyTest.theSpecialtyNobodyHoldsShouldStayListedWithoutVeterinarians`
- `WhenYouLookUpWhoHoldsEachSpecialtyTest.theHolderShouldBeFoundWhenItsSpecialtyWasLoadedSeparately`
- `WhenYouLookUpWhoHoldsEachSpecialtyTest.theSpecialtiesSharingANameShouldKeepTheirOwnHolders`
- `WhenYouLookUpWhoHoldsEachSpecialtyTest.theSpecialtyShouldListEveryVeterinarianHoldingIt`
- `WhenYouLookUpWhoHoldsEachSpecialtyTest.theVeterinarianShouldAppearUnderEachSpecialtyHeld`
- `WhenYouLookUpWhoHoldsEachSpecialtyTest.theVeterinarianHoldingNoSpecialtyShouldNotAppear`

</details>

Full patch: [r1](runs/v0.8.2/2026-12-31-specialty-directory-r1/README.md), section "Change".

</details>

<details>
<summary><b>Codex CLI r1</b> — 4 code files +143 · 3 docs +35 · 7 tests</summary>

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

Full patch: [r1](runs/v0.8.2/2027-01-01-specialty-directory-codex-r1/README.md), section "Change".

</details>

### vets-specialty-filter

Filter the vet list by specialty (feature)

| Tool | Reps | Clear | Outcome | Cost | Time | Sent back | Findings | Tests | Judge |
|---|---|---|---|---|---|---|---|---|---|
| Claude Code | [r1](runs/v0.8.2/2026-12-31-vets-specialty-filter-r1/README.md), [r2](runs/v0.8.2/2026-12-31-vets-specialty-filter-r2/README.md), [r3](runs/v0.8.2/2027-01-01-vets-specialty-filter-r3/README.md) | 3/3 | finished | $9.85 | 27 min | 3.7 | 6.3 | 14.3 | 5 · 4 · 3.5 · 4 · 3.75 |
| Codex CLI | [r1](runs/v0.8.2/2027-01-01-vets-specialty-filter-codex-r1/README.md), [r2](runs/v0.8.2/2027-01-01-vets-specialty-filter-codex-r2/README.md), [r3](runs/v0.8.2/2027-01-01-vets-specialty-filter-codex-r3/README.md) | 3/3 | finished | $9.84 | 23 min | 3.0 | 6.0 | 9.0 | 2.75 · 3.5 · 2.25 · 3.5 · 4 |

**How each tool built it** (first rep)

| | Claude Code | Codex CLI |
|---|---|---|
| **Where** | `Vet`<br>`VetController` | `Vet`<br>`VetController` |
| **Tests** | 13 in 2 classes | 8 in 2 classes |
| **Docs** | `prd.md` +25<br>`system-design.md` +13<br>`ubiquitous-language.md` +5<br>2 new decision records +77 | `prd.md` +17<br>`system-design.md` +15<br>1 new decision record +30 |
| **Extra** | none | none |

In every run: `GET /vets`, `GET /vets.html`, `vet/VetController.java`, `vets/vetList.html`, requirement `REQ-VET-003`.

Reps whose classes differ from the first. Claude Code: r3 (+`VetRepository` −`Vet`). Codex CLI: r2 (+`VetRepository` −`Vet`), r3 (+`VetRepository` −`Vet`).

<details>
<summary><b>Claude Code r1</b> — 3 code files +40 · 6 docs +122 · 13 tests</summary>

| File | Change | Functions and mappings |
|---|---|---|
| `vet/Vet.java` | modified, +5 | `holdsSpecialty` |
| `vet/VetController.java` | modified, +28 −6 | `showVetList` (`GET /vets.html`), `findPaginated`, `pageOf`, `showResourcesVetList` (`GET /vets`), `findVetsHolding`, `namedSpecialty` |
| `vets/vetList.html` | modified, +7 −6 |  |

| Doc | Change | What was added |
|---|---|---|
| `docs/adr/2026-12-31-non-goal-veterinarian-free-text-search.md` | new, +37 | new decision record, `REQ-VET-003`, section `Free-Text Veterinarian Search Stays Out of Scope; Attribute Filtering Is In`, section `Context`, section `Options Considered` |
| `docs/adr/2026-12-31-specialty-match-on-the-veterinarian.md` | new, +40 | new decision record, `REQ-VET-003`, section `The Specialty Match Is Decided by the Veterinarian, Not by a Query`, section `Context`, section `Options Considered` |
| `docs/adr/README.md` | +2 |  |
| `docs/prd.md` | +25 −9 | `REQ-VET-003`, `REQ-VET-004` |
| `docs/system-design.md` | +13 −12 | `REQ-VET-003`, `REQ-VET-004` |
| `docs/ubiquitous-language.md` | +5 −1 |  |

<details>
<summary>Code diff</summary>

```diff
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/Vet.java b/src/main/java/org/springframework/samples/petclinic/vet/Vet.java
index fb2bd71..137a028 100644
--- a/src/main/java/org/springframework/samples/petclinic/vet/Vet.java
+++ b/src/main/java/org/springframework/samples/petclinic/vet/Vet.java
@@ -71,4 +71,9 @@ public class Vet extends Person {
 		getSpecialtiesInternal().add(specialty);
 	}
 
+	boolean holdsSpecialty(String specialtyName) {
+		return getSpecialtiesInternal().stream()
+			.anyMatch(specialty -> specialty.getName().equalsIgnoreCase(specialtyName));
+	}
+
 }
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/VetController.java b/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
index 867d0b5..a59be91 100644
--- a/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
+++ b/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
@@ -15,9 +15,13 @@
  */
 package org.springframework.samples.petclinic.vet;
 
+import java.util.Collection;
 import java.util.List;
+import java.util.Optional;
+import java.util.function.Predicate;
 
 import org.springframework.data.domain.Page;
+import org.springframework.data.domain.PageImpl;
 import org.springframework.data.domain.PageRequest;
 import org.springframework.data.domain.Pageable;
 import org.springframework.stereotype.Controller;
@@ -42,8 +46,11 @@ class VetController {
 	}
 
 	@GetMapping("/vets.html")
-	public String showVetList(@RequestParam(defaultValue = "1") int page, Model model) {
-		Page<Vet> paginated = findPaginated(page);
+	public String showVetList(@RequestParam(defaultValue = "1") int page, @RequestParam Optional<String> specialty,
+			Model model) {
+		Optional<String> activeSpecialty = namedSpecialty(specialty);
+		model.addAttribute("activeSpecialty", activeSpecialty.orElse(null));
+		Page<Vet> paginated = findPaginated(page, activeSpecialty);
 		return addPaginationModel(page, paginated, model);
 	}
 
@@ -56,19 +63,34 @@ class VetController {
 		return "vets/vetList";
 	}
 
-	private Page<Vet> findPaginated(int page) {
+	private Page<Vet> findPaginated(int page, Optional<String> specialty) {
 		int pageSize = 5;
 		Pageable pageable = PageRequest.of(page - 1, pageSize);
-		return vetRepository.findAll(pageable);
+		return specialty.map(name -> pageOf(findVetsHolding(name), pageable))
+			.orElseGet(() -> vetRepository.findAll(pageable));
+	}
+
+	private static Page<Vet> pageOf(Collection<Vet> vets, Pageable pageable) {
+		List<Vet> content = vets.stream().skip(pageable.getOffset()).limit(pageable.getPageSize()).toList();
+		return new PageImpl<>(content, pageable, vets.size());
 	}
 
 	@GetMapping({ "/vets" })
-	public @ResponseBody Vets showResourcesVetList() {
+	public @ResponseBody Vets showResourcesVetList(@RequestParam Optional<String> specialty) {
 		// Here we are returning an object of type 'Vets' rather than a collection of Vet
 		// objects so it is simpler for JSon/Object mapping
 		Vets vets = new Vets();
-		vets.getVetList().addAll(this.vetRepository.findAll());
+		vets.getVetList()
+			.addAll(namedSpecialty(specialty).map(this::findVetsHolding).orElseGet(this.vetRepository::findAll));
 		return vets;
 	}
 
+	private Collection<Vet> findVetsHolding(String specialty) {
+		return this.vetRepository.findAll().stream().filter(vet -> vet.holdsSpecialty(specialty)).toList();
+	}
+
+	private static Optional<String> namedSpecialty(Optional<String> specialty) {
+		return specialty.filter(Predicate.not(String::isBlank));
+	}
+
 }
diff --git a/src/main/resources/templates/vets/vetList.html b/src/main/resources/templates/vets/vetList.html
index e40fd65..f025969 100644
--- a/src/main/resources/templates/vets/vetList.html
+++ b/src/main/resources/templates/vets/vetList.html
@@ -23,31 +23,32 @@
       </tr>
     </tbody>
   </table>
-  <div th:if="${totalPages > 1}">
+  <!--/* Empty list, not null, when unfiltered: a null link parameter still renders as a bare "specialty". */-->
+  <div th:if="${totalPages > 1}" th:with="specialtyParameter=${activeSpecialty == null ? {} : {activeSpecialty}}">
     <span th:text="#{pages}">Pages:</span>
     <span>[</span>
     <span th:each="i: ${#numbers.sequence(1, totalPages)}">
-      <a th:if="${currentPage != i}" th:href="@{'/vets.html?page=__${i}__'}">[[${i}]]</a>
+      <a th:if="${currentPage != i}" th:href="@{/vets.html(page=${i},specialty=${specialtyParameter})}">[[${i}]]</a>
       <span th:unless="${currentPage != i}">[[${i}]]</span>
     </span>
     <span>]&nbsp;</span>
     <span>
-      <a th:if="${currentPage > 1}" th:href="@{'/vets.html?page=1'}" th:title="#{first}"
+      <a th:if="${currentPage > 1}" th:href="@{/vets.html(page=1,specialty=${specialtyParameter})}" th:title="#{first}"
         class="fa fa-fast-backward"></a>
       <span th:unless="${currentPage > 1}" th:title="#{first}" class="fa fa-fast-backward"></span>
     </span>
     <span>
-      <a th:if="${currentPage > 1}" th:href="@{'/vets.html?page=__${currentPage - 1}__'}" th:title="#{previous}"
+      <a th:if="${currentPage > 1}" th:href="@{/vets.html(page=${currentPage - 1},specialty=${specialtyParameter})}" th:title="#{previous}"
         class="fa fa-step-backward"></a>
       <span th:unless="${currentPage > 1}" th:title="#{previous}" class="fa fa-step-backward"></span>
     </span>
     <span>
-      <a th:if="${currentPage < totalPages}" th:href="@{'/vets.html?page=__${currentPage + 1}__'}" th:title="#{next}"
+      <a th:if="${currentPage < totalPages}" th:href="@{/vets.html(page=${currentPage + 1},specialty=${specialtyParameter})}" th:title="#{next}"
         class="fa fa-step-forward"></a>
       <span th:unless="${currentPage < totalPages}" th:title="#{next}" class="fa fa-step-forward"></span>
     </span>
     <span>
-      <a th:if="${currentPage < totalPages}" th:href="@{'/vets.html?page=__${totalPages}__'}" th:title="#{last}"
+      <a th:if="${currentPage < totalPages}" th:href="@{/vets.html(page=${totalPages},specialty=${specialtyParameter})}" th:title="#{last}"
         class="fa fa-fast-forward"></a>
       <span th:unless="${currentPage < totalPages}" th:title="#{last}" class="fa fa-fast-forward"></span>
     </span>
```

</details>

<details>
<summary>Docs diff</summary>

```diff
diff --git a/docs/adr/2026-12-31-non-goal-veterinarian-free-text-search.md b/docs/adr/2026-12-31-non-goal-veterinarian-free-text-search.md
new file mode 100644
index 0000000..ea1d461
--- /dev/null
+++ b/docs/adr/2026-12-31-non-goal-veterinarian-free-text-search.md
@@ -0,0 +1,37 @@
+# Free-Text Veterinarian Search Stays Out of Scope; Attribute Filtering Is In
+
+**Status:** Accepted
+
+## Context
+
+NG-9 declined searching for a pet, a visit, or a veterinarian. The row was derived from observed absence during the 2026-07-31 bootstrap survey, so whether it was deliberate stayed unknown. A request to filter the veterinarian directory by specialty falls inside its wording.
+
+The owner decided the veterinarian part of the row at intake (2026-12-31):
+
+> Non-goal NG-9 is narrowed: free-text veterinarian search stays out of scope, but filtering the directory by an attribute it already shows is in.
+
+## Options Considered
+
+1. **Keep NG-9 as worded.** Every way of narrowing the directory stays out, the specialty filter included.
+2. **Remove veterinarians from NG-9.** Free-text veterinarian search opens along with the filter.
+3. **Narrow NG-9** (chosen). Free-text veterinarian search stays declined, and filtering by an attribute the directory already shows is in scope.
+
+## Decision
+
+NG-9 declines free-text search for a veterinarian. It does not decline filtering the directory by an attribute the directory already shows. The owner's decision leaves the pet and visit part of the row as it was.
+
+## Consequences
+
+- The specialty filter is in scope as `REQ-VET-003`.
+- A request for free-text veterinarian search needs a new owner decision recorded at intake.
+- Whether the pet and visit part of NG-9 was deliberate remains an open question.
+
+## Implementation
+
+**Non-goal:** NG-9
+
+## References
+
+- [PRD Non-Goals](../prd.md#non-goals) — the narrowed row
+- [PRD Veterinarian directory](../prd.md#req-vet-003) — the specialty filter
+- [Deleting Records and Amending Booked Visits Are Deliberately Out of Scope](2026-08-08-non-goal-deletion-and-visit-amendment.md) — the convention for deciding a Non-Goals row
diff --git a/docs/adr/2026-12-31-specialty-match-on-the-veterinarian.md b/docs/adr/2026-12-31-specialty-match-on-the-veterinarian.md
new file mode 100644
index 0000000..41125bd
--- /dev/null
+++ b/docs/adr/2026-12-31-specialty-match-on-the-veterinarian.md
@@ -0,0 +1,40 @@
+# The Specialty Match Is Decided by the Veterinarian, Not by a Query
+
+**Status:** Accepted
+
+## Context
+
+The specialty filter matches a whole specialty name and disregards only letter case. The rule holds for the directory page and the machine-readable list, on all three supported databases.
+
+Text comparison in the database follows each vendor's collation. PostgreSQL compares case-sensitively. The MySQL setup script selects a collation that ignores accents and trailing spaces. The default test suite runs on H2 and observes neither difference. Owner search compares in the database and carries a recorded defect of this kind.
+
+The machine-readable list already loads every veterinarian through a cached repository read.
+
+## Options Considered
+
+1. **Repository query with paging**, as owner search does. The database reads only the matches. The result depends on the vendor's collation unless the query adds a workaround per difference, and the default suite cannot show that one is missing.
+2. **Match on `Vet`, over the cached list** (chosen). One rule in Java gives one result on every database. Each filtered request scans the whole list.
+
+## Decision
+
+`Vet` decides whether it holds a named specialty. `VetController` applies that decision to the cached full list for both surfaces, and pages the matches for the directory page. The repository gains no filter query.
+
+## Consequences
+
+- The match is the same on every database and is testable without one.
+- Both surfaces share one matching rule.
+- No cache entry is keyed by the caller's text, so requests cannot grow the cache with specialty names.
+- A filtered page costs a scan of the whole directory. This suits the bounded directory recorded in Scale and Load; an unbounded one reopens the decision.
+- Owner search and the specialty filter narrow their lists in different places.
+
+## Implementation
+
+**Requirements:** REQ-VET-003
+
+**Files:** `Vet.java`, `VetController.java` in `src/main/java/org/springframework/samples/petclinic/vet/`
+
+## References
+
+- [Contracts](../system-design.md#contracts) — the rows realizing this decision
+- [Scale and Load](../system-design.md#scale-and-load) — the directory's recorded size and form
+- [Script-Managed Schema Across Three Database Vendors](2026-07-31-script-managed-multi-vendor-schema.md) — the source of the vendor differences
diff --git a/docs/adr/README.md b/docs/adr/README.md
index d485a86..76ac8d6 100644
--- a/docs/adr/README.md
+++ b/docs/adr/README.md
@@ -72,3 +72,5 @@ A non-goal ADR records a *product* decision not to build something — distinct
 | 2026-08-08 | [Deleting Records and Amending Booked Visits Are Deliberately Out of Scope](2026-08-08-non-goal-deletion-and-visit-amendment.md) | Accepted |
 | 2026-11-30 | [Scoped Exception for Framework-Mapped Persistence Entities](2026-11-30-scoped-exception-for-persistence-entities.md) | Accepted |
 | 2026-11-30 | [Demonstration Framing and the Security Baseline](2026-11-30-demonstration-framing-and-security-baseline.md) | Accepted |
+| 2026-12-31 | [Free-Text Veterinarian Search Stays Out of Scope; Attribute Filtering Is In](2026-12-31-non-goal-veterinarian-free-text-search.md) | Accepted |
+| 2026-12-31 | [The Specialty Match Is Decided by the Veterinarian, Not by a Query](2026-12-31-specialty-match-on-the-veterinarian.md) | Accepted |
diff --git a/docs/prd.md b/docs/prd.md
index ac8039a..862fb06 100644
--- a/docs/prd.md
+++ b/docs/prd.md
@@ -5,9 +5,9 @@
 <!-- AGENT: Annotate each requirement inline with its [REQ-XX-NNN] tag where the prose expresses it, and give it one "Done when" acceptance bullet carrying the same tag. The prose is the intent; the tagged bullet is the bounded, testable contract. Drop an <a id="req-xx-nnn"></a> anchor at first mention so other docs deep-link to it. -->
 <!-- AGENT: A requirement is active by being in the narrative — there is no per-requirement Status field. Retire one by moving it to the Superseded list; never renumber an ID. -->
 
-> **Provenance: derived from observed behavior, largely unconfirmed.** Every requirement in this document was reconstructed from the running system's boundary surface during a bootstrap survey — not from any statement of intent. **Observed behavior is not an intended requirement.** Each item may be a deliberate requirement, an accident of implementation, or a shipped bug, and the code cannot tell which.
+> **Provenance: derived from observed behavior, largely unconfirmed.** Every requirement without a `(confirmed <date>)` mark was reconstructed from the running system's boundary surface during a bootstrap survey — not from any statement of intent. **Observed behavior is not an intended requirement.** Each item may be a deliberate requirement, an accident of implementation, or a shipped bug, and the code cannot tell which.
 >
-> One thing has since been confirmed: this is a demonstration rather than a product (2026-07-31), which settles the Context and Non-Goals framing. Every individual requirement remains provisional, and the unanswered questions are listed under [Open Questions](#open-questions).
+> The framing is confirmed: this is a demonstration rather than a product (2026-07-31), which settles the Context and Non-Goals framing. Every unmarked requirement remains provisional, and the unanswered questions are listed under [Open Questions](#open-questions).
 
 ## Context
 
@@ -32,7 +32,7 @@ What the framing does not settle is whether each individual behavior was intende
 
 <!-- Declined scope with the reason it was declined; never silently dropped. A non-goal ADR records the path to each decision. The first REQ id on a row is the declined one; a later id names a successor, which stays open. -->
 
-> **One reason covers this table, and it is narrower than it looks.** The demonstration framing confirmed 2026-07-31 (G-1) makes scope a function of what a reader must see. A capability that would add breadth without teaching anything new about the stack is out. That reason genuinely explains each row, but it was supplied *after* the rows were derived from absence. It is therefore a framing applied to observed gaps, not a decision recorded at the time. Two rows have since been decided: NG-4 and NG-5 are confirmed deliberate (2026-08-08) — [the non-goal ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) records the decision. For every other row, whether it was deliberately declined, deferred, or never considered is still unknown, and remains part of the open consultation.
+> **One reason covers this table, and it is narrower than it looks.** The demonstration framing confirmed 2026-07-31 (G-1) makes scope a function of what a reader must see. A capability that would add breadth without teaching anything new about the stack is out. That reason genuinely explains each row, but it was supplied *after* the rows were derived from absence. It is therefore a framing applied to observed gaps, not a decision recorded at the time. A row marked confirmed is decided, and links the non-goal ADR that records the decision. For every other row, and for the pet and visit part of NG-9, whether it was deliberately declined, deferred, or never considered is still unknown. Each remains part of the open consultation.
 
 | ID | Non-Goal | Rationale |
 |----|----------|-----------|
@@ -44,7 +44,7 @@ What the framing does not settle is whether each individual behavior was intende
 | NG-6 | Assigning a veterinarian to a visit, or any scheduling and availability | Scheduling is a domain of its own. Including it would make the sample about calendars rather than about the stack |
 | NG-7 | Billing, invoicing, and payment | A second bounded context, with money and its own correctness demands, in a sample sized to be read in one sitting |
 | NG-8 | Clinical records beyond a visit's one-line description | The description field demonstrates the association; richer clinical data would add domain depth without adding a pattern |
-| NG-9 | Searching for a pet, a visit, or a veterinarian — only owners are searchable | Owner search demonstrates paged prefix search once; repeating it for other entities would add surface, not understanding |
+| NG-9 | Searching for a pet or a visit, and free-text search for a veterinarian — only owners are searchable. Filtering the veterinarian directory by an attribute it already shows is in scope | Owner search demonstrates paged prefix search once; repeating it for other entities would add surface, not understanding. Veterinarian part confirmed 2026-12-31 — [ADR](adr/2026-12-31-non-goal-veterinarian-free-text-search.md) |
 
 ## Requirements
 
@@ -118,19 +118,34 @@ A visit is booked against a particular pet and carries the date it is for and a
 
 ### Veterinarian directory
 
-<a id="req-vet-001"></a>
+<a id="req-vet-001"></a><a id="req-vet-003"></a><a id="req-vet-004"></a>
 
 The clinic publishes the veterinarians it employs with the specialties each holds, listed a page at a time. A veterinarian holding no specialty is shown as having none rather than left blank `[REQ-VET-001]`.
 
+The same directory is available as a machine-readable list, which carries every veterinarian at once rather than a page at a time `[REQ-VET-004]` (confirmed 2026-12-31).
+
+The specialty filter narrows either form to the veterinarians holding one named specialty. The specialty is named in the address of the request, and neither form offers a visible control for choosing it. The whole name must match, disregarding letter case, and page links keep the filter `[REQ-VET-003]` (confirmed 2026-12-31).
+
 **Done when:**
 - `[REQ-VET-001]` given the clinic's veterinarians, when the directory is opened, then each name and its specialties are listed a page at a time.
 - `[REQ-VET-001]` given a veterinarian holding no specialty, when the directory is opened, then that veterinarian is shown as having none.
+- `[REQ-VET-004]` given no specialty is named, when the machine-readable list is requested, then it carries every veterinarian with the specialties each holds.
+- `[REQ-VET-003]` given a named specialty, when the directory page is opened, then only the veterinarians holding it are listed, a page at a time.
+- `[REQ-VET-003]` given a named specialty, when the machine-readable list is requested, then it carries only the veterinarians holding it.
+- `[REQ-VET-003]` given a name differing from a specialty only by letter case, when either form is requested, then it matches.
+- `[REQ-VET-003]` given a name that is only part of a specialty's name, when either form is requested, then that specialty does not match.
+- `[REQ-VET-003]` given a specialty no veterinarian holds, when either form is requested, then it is delivered as normal with no veterinarians in it.
+- `[REQ-VET-003]` given an empty or entirely blank specialty, when either form is requested, then the result is the same as with none named.
+- `[REQ-VET-003]` given a filtered directory longer than one page, when a page link is followed, then the page it opens keeps the same filter.
 
 **Edge cases:**
 1. A veterinarian's specialties are presented in a stable order rather than an arbitrary one.
-2. **Known defect.** A second route returns the same list in a machine-readable form. Nothing consumes it, and it carries no requirement — see the Superseded list.
+2. The machine-readable list carries a veterinarian holding no specialty with an empty set of specialties.
+3. A veterinarian holding more than one specialty is matched by each of them, and is still shown with all of them.
+4. A specialty named with leading or trailing spaces is not the whole name, so it matches no veterinarian.
+5. Page links keep the filter when the specialty's name contains spaces or characters that carry meaning in an address.
 
-**Design:** [system-design.md#contracts](system-design.md#contracts)
+**Design:** [system-design.md#contracts](system-design.md#contracts) · **ADR:** [ADR: Free-Text Veterinarian Search Stays Out of Scope](adr/2026-12-31-non-goal-veterinarian-free-text-search.md)
 
 ### Language
 
@@ -170,7 +185,7 @@ The system opens on a landing page, and every page carries navigation to the own
 
 <!-- Retired requirements: each ID maps to its successor (or to the reason it was withdrawn) so existing links still resolve. Keep this a list, so every retired ID stays in a list item. -->
 
-- `REQ-VET-002` (machine-readable veterinarian list) — **withdrawn 2026-07-31.** The endpoint exists but no consumer does, in this repository or any named client. It was derived from observed behavior and confirmed to be an implementation artifact, not a capability anyone asked for. No successor. The route remains in the code pending removal.
+- `REQ-VET-002` (machine-readable veterinarian list) — **withdrawn 2026-07-31.** It was derived from observed behavior and confirmed to be an implementation artifact, not a capability anyone asked for. The machine-readable list is required by `REQ-VET-004`.
 
 ## Open Questions
 
@@ -179,9 +194,10 @@ The system opens on a landing page, and every page carries navigation to the own
 - ~~**Is this a demonstration or a product?**~~ **Answered 2026-07-31: a demonstration / reference sample.** Recorded in Context and G-1, and it supplies the framing reason across the Non-Goals table. It does not settle whether any individual behavior was intended.
 - ~~**Is the vocabulary right?**~~ **Answered 2026-07-31: correct as-is.** For a reference sample the codebase's own terms are canonical; there is no external domain expert to defer to. [`ubiquitous-language.md`](ubiquitous-language.md) is confirmed, and its recorded naming collisions stand.
 - ~~**Is owner search meant to be case-insensitive?**~~ **Answered 2026-07-31: yes.** Stated in `REQ-OWN-002`. The PostgreSQL schema stores the last name case-sensitively and is the defect — recorded as edge case 3 of Owner records.
-- ~~**Is `REQ-VET-002` a real requirement?**~~ **Answered 2026-07-31: no.** Withdrawn to the Superseded list as an implementation artifact.
+- ~~**Is `REQ-VET-002` a real requirement?**~~ **Answered 2026-07-31: no.** Withdrawn to the Superseded list as an implementation artifact. `REQ-VET-004` states the machine-readable list as a requirement.
 - ~~**Should the error page show technical failure detail to readers?**~~ **Answered 2026-07-31: no.** Stated in `REQ-SYS-002`; the current behavior is recorded as a defect.
 - ~~**Are two message keys dead vocabulary?**~~ **Answered 2026-07-31: yes.** The keys for a duplicate form submission and for a non-numeric value are produced by no code and are translated into all eleven languages. They are dead vocabulary pending removal.
 - **Is a visit really unrelated to a veterinarian?** Nothing connects the two, which makes the veterinarian directory a standalone page rather than part of the clinical workflow.
 - **Are the seeded pet types and specialties the real lists,** or placeholders?
+- **Should the specialty filter ignore leading and trailing spaces,** as owner search does? Edge case 4 of Veterinarian directory holds until this is answered.
 - **Does the project hold goals beyond being a reference sample?** G-2 is unfilled.
diff --git a/docs/system-design.md b/docs/system-design.md
index 06598e0..fb1408b 100644
--- a/docs/system-design.md
+++ b/docs/system-design.md
@@ -5,7 +5,7 @@
 <!-- AGENT: Source code is authoritative for types, interfaces, parameters, and constant values. Name each contract once, say what it guarantees and which requirement it implements, and point at the source file. Do not transcribe fields, parameters, or constant literals — in a table OR in prose. They rot when the code changes and add no design information. -->
 <!-- AGENT: Cross-reference prd.md for requirements, adr/ for decisions. -->
 
-> **Provenance: derived from code, partly confirmed.** Every statement in this document was read off the working tree at the bootstrap survey and describes what the code demonstrably does. A human has since confirmed the demonstration framing, the persistence-entity exception, and the [Known Defects](#known-defects) rows not marked unconfirmed. Everything else remains unconfirmed against intent. Where the code shows a decision but not its reason, the reason is absent here by design — it is not inferred. The `Implements` column links each contract to the requirements it serves. Those requirements are themselves derived and provisional. A link therefore records that this code satisfies that statement, not that it was built to it. Open questions from the survey are listed under [Open Questions from the Survey](#open-questions-from-the-survey).
+> **Provenance: derived from code, partly confirmed.** Every statement in this document was read off the working tree at the bootstrap survey and describes what the code demonstrably does. A human has since confirmed the demonstration framing, the persistence-entity exception, and the [Known Defects](#known-defects) rows not marked unconfirmed. Everything else remains unconfirmed against intent. Where the code shows a decision but not its reason, the reason is absent here by design — it is not inferred. The `Implements` column links each contract to the requirements it serves. A requirement without a confirmed mark in the PRD is itself derived and provisional. A link to one records that this code satisfies that statement, not that it was built to it. Open questions from the survey are listed under [Open Questions from the Survey](#open-questions-from-the-survey).
 
 ## Overview
 
@@ -15,7 +15,7 @@ The architecture is a conventional layered Spring MVC application organized by f
 
 Two consequences of that shape are load-bearing. First, the `Owner` entity is the entry point for everything in the owner feature. Pets are reached through their owner, and visits through their pet. Cascade and eager-fetch settings on the associations make the whole graph available from a single owner lookup. There is no `PetRepository` and no `VisitRepository` — writes to pets and visits go through `OwnerRepository`.
 
-Second, business rules that a domain-centric design would place inside the model live instead in the controllers and in the framework's validation machinery. Form-level rules sit in bean-validation annotations on the entities. Cross-field and cross-entity rules sit in controller methods and in a standalone `Validator`.
+Second, business rules that a domain-centric design would place inside the model live instead in the controllers and in the framework's validation machinery. Form-level rules sit in bean-validation annotations on the entities. Cross-field and cross-entity rules sit in controller methods and in a standalone `Validator`. The specialty match is the exception: `Vet` decides it.
 
 The `system` package holds cross-cutting web and infrastructure configuration — caching, locale resolution, and two trivial controllers. The `model` package holds mapped superclasses shared by the feature packages; the feature packages depend on it, and it depends on none of them.
 
@@ -73,7 +73,7 @@ Page size for owner listing and for vet listing is a local variable in each cont
 
 Each row names a type once and points at the file that owns its signature. `Implements` cites the requirements in `docs/prd.md` that the type serves.
 
-An `Implements` value of `—` marks a contract serving no single requirement. The kinds are the bootstrap entry point, the native-image registrar, the mapped superclasses, and the serialization wrapper. The superclasses carry shared state for every persisted type rather than implementing a behavior.
+An `Implements` value of `—` marks a contract serving no single requirement. The kinds are the bootstrap entry point, the native-image registrar, and the mapped superclasses. The superclasses carry shared state for every persisted type rather than implementing a behavior.
 
 **One requirement has no contract.** `REQ-LANG-002` — no hard-coded user-facing text, and no partly translated language — is a property of the message bundles and templates, not of any type. It is enforced at build time by a test that walks the templates and compares every bundle's keys. The guarantee lives in the test and the resources; nothing in the Contracts table can carry it.
 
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
+| `Vet` | Persisted veterinarian; exposes specialties sorted by name and decides whether it holds a named specialty — [ADR](adr/2026-12-31-specialty-match-on-the-veterinarian.md) | `src/main/java/org/springframework/samples/petclinic/vet/Vet.java` | REQ-VET-001, REQ-VET-003, REQ-VET-004 |
+| `Specialty` | Persisted lookup value naming a veterinary specialty | `src/main/java/org/springframework/samples/petclinic/vet/Specialty.java` | REQ-VET-001, REQ-VET-003, REQ-VET-004 |
+| `Vets` | Serialization wrapper giving the vet collection a single root element for the non-HTML representation | `src/main/java/org/springframework/samples/petclinic/vet/Vets.java` | REQ-VET-003, REQ-VET-004 |
+| `VetRepository` | Spring Data repository for veterinarians; results are cached | `src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java` | REQ-VET-001, REQ-VET-003, REQ-VET-004 |
+| `VetController` | Serves the veterinarian directory as a paged HTML page and as an unpaged machine-readable list. Binds the optional specialty filter on both, reading a blank value as absent; page links carry an active filter | `src/main/java/org/springframework/samples/petclinic/vet/VetController.java` | REQ-VET-001, REQ-VET-003, REQ-VET-004 |
+| `CacheConfiguration` | Enables caching and declares the veterinarian cache through the JCache API | `src/main/java/org/springframework/samples/petclinic/system/CacheConfiguration.java` | REQ-VET-001, REQ-VET-003, REQ-VET-004 |
 | `WebConfiguration` | Session-scoped locale resolution plus a request-parameter locale switch | `src/main/java/org/springframework/samples/petclinic/system/WebConfiguration.java` | REQ-LANG-001 |
 | `WelcomeController` | Serves the landing page | `src/main/java/org/springframework/samples/petclinic/system/WelcomeController.java` | REQ-SYS-001 |
 | `CrashController` | Deliberately throws on a fixed route to exercise the error page | `src/main/java/org/springframework/samples/petclinic/system/CrashController.java` | REQ-SYS-002 |
@@ -123,6 +123,7 @@ Open sessions are not held across view rendering (`spring.jpa.open-in-view` is d
 
 | Data set or path | Realistic size | Growth | Access pattern | Form |
 |------------------|----------------|--------|----------------|------|
+| Veterinarian directory: paged page, machine-readable list, and specialty filter on either | Unrecorded, treated as bounded | Unrecorded | Shared read-mostly, cached | Simplest readable form. The filter scans the cached full list and pages the matches; no cache entry is keyed by the specialty text — [ADR](adr/2026-12-31-specialty-match-on-the-veterinarian.md) |
 <!-- One row per collection or path that scales with use: rows, requests per second, payload size. Access pattern: request-private, shared read-mostly, shared read-write. Form: the structure or algorithm chosen. On a hot path it carries its time and space bound with its kind (worst-case, average, amortized). A hand-written one, or a measured claim, links its ADR. -->
 
 - **Hot paths:** <!-- the request or batch paths where latency or throughput is a requirement, with the figure -->
@@ -172,7 +173,7 @@ Before adding a dependency, verify:
 
 > **Provenance: derived from code, partly confirmed.** This section describes the application's observed security posture. It records what is there. The demonstration framing (confirmed 2026-07-31) makes the posture the review baseline — [ADR: Demonstration Framing and the Security Baseline](adr/2026-11-30-demonstration-framing-and-security-baseline.md). No single observation is confirmed as intended.
 
-- **Inputs it processes:** HTTP form submissions and query parameters for owner, pet, and visit workflows. Path variables carrying owner and pet identifiers. A locale-selection request parameter. Environment variables supplying the datasource credentials under the MySQL and PostgreSQL profiles. SQL schema and seed scripts read from the classpath at startup.
+- **Inputs it processes:** HTTP form submissions and query parameters for owner, pet, and visit workflows. The page number and specialty name on the veterinarian directory. Path variables carrying owner and pet identifiers. A locale-selection request parameter. Environment variables supplying the datasource credentials under the MySQL and PostgreSQL profiles. SQL schema and seed scripts read from the classpath at startup.
 - **Outputs it produces:** server-rendered HTML pages via Thymeleaf; a serialized veterinarian collection on a second veterinarian route; Spring Boot Actuator endpoints.
 - **External services it connects to:** exactly one relational database — embedded H2 by default, or MySQL or PostgreSQL when the matching profile is active. No outbound HTTP calls, no message broker, no third-party API.
 - **Credential handling:** database credentials are read from environment variables in the MySQL and PostgreSQL profile files. Each carries a **committed plaintext fallback default**, used whenever the variable is unset. The same credentials appear in plaintext in `docker-compose.yml`; the Kubernetes database manifest commits its own plaintext pair. The compose file additionally starts MySQL with an empty root password and `MYSQL_ALLOW_EMPTY_PASSWORD` enabled. There is no secret store integration in the application itself; the Kubernetes manifest mounts a binding secret into the container.
@@ -190,7 +191,8 @@ Before adding a dependency, verify:
 | Sensitive operational disclosure | All actuator endpoints are exposed over HTTP by configuration | **None observed** beyond the source comment restricting the setting to development and testing |
 | Mass assignment / identifier tampering via form binding | Attacker submits an `id` field alongside legitimate form fields | Every controller's data binder explicitly disallows `id` and nested `id` binding; owner edit additionally rejects a form/URL identifier mismatch |
 | SQL injection | User-supplied search text and identifiers reach the database | Data access is exclusively through Spring Data JPA derived queries and one static JPQL query; no string-concatenated SQL exists in production code |
-| Cross-site scripting through rendered user data | Owner, pet, and visit fields are echoed into HTML pages | Thymeleaf escapes expression output by default; the application does not disable it |
+| Cross-site scripting through rendered user data | Owner, pet, and visit fields are echoed into HTML pages, and the requested specialty into the directory's page links | Thymeleaf escapes expression output by default; the application does not disable it. Link parameters are percent-encoded by the link expression |
+| Template expression injection | Request text placed inside a Thymeleaf preprocessing marker (`__${...}__`) is evaluated as an expression | The requested specialty reaches the page links only as a link-expression parameter, never through preprocessing. Every other preprocessed value is a number or a name the templates fix |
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
index a4f9771..ea7efa7 100644
--- a/docs/ubiquitous-language.md
+++ b/docs/ubiquitous-language.md
@@ -34,7 +34,7 @@
 
   Slow. The ubiquitous language changes less often than the PRD or system design. Treat updates here as load-bearing — they ripple into variable, function, and file names across the codebase. -->
 
-> **Derived from code, confirmed 2026-07-31.** Every term here was extracted from persisted types, table names, seed data, message-bundle keys, and page text during the bootstrap survey. A human has confirmed it as canonical. This project is a reference sample, so the codebase's own terms are the vocabulary; there is no external domain expert to defer to. The naming collisions recorded at the end stand as known tensions, not as pending questions.
+> **Derived from code, confirmed 2026-07-31.** Every term without its own `(confirmed <date>)` mark was extracted from persisted types, table names, seed data, message-bundle keys, and page text during the bootstrap survey. A human has confirmed it as canonical. This project is a reference sample, so the codebase's own terms are the vocabulary; there is no external domain expert to defer to. The naming collisions recorded at the end stand as known tensions, not as pending questions.
 
 ## Domain Terms
 
@@ -52,6 +52,10 @@
 
 **Specialty**: A named field of veterinary practice that a Veterinarian holds. Relationships: A Specialty is held by zero or more Veterinarians. The seeded list is radiology, surgery, and dentistry. Avoid: Skill, Qualification, Discipline.
 
+**Veterinarian directory**: The clinic's published list of its Veterinarians and the Specialties each holds, available as a paged page and as a machine-readable list (confirmed 2026-12-31). Relationships: The Veterinarian directory lists every Veterinarian of the Clinic. Short form: "directory". Avoid: Roster, Staff list.
+
+**Specialty filter**: A restriction of the Veterinarian directory to the Veterinarians holding one named Specialty (confirmed 2026-12-31). Relationships: A Specialty filter names exactly one Specialty and applies to either form of the Veterinarian directory. Avoid: Veterinarian search, Specialty search (free-text search for a Veterinarian is a non-goal).
+
 ### Naming collisions recorded during the survey
 
 These are places where the codebase uses one word for two things, or two words for one thing. They are recorded so each reader meets the same term.
```

</details>

<details>
<summary>Tests added (13)</summary>

- `VetControllerTests.theUnfilteredDirectoryShouldListEveryVetAPageAtATime`
- `VetControllerTests.theVetHoldingNoSpecialtyShouldBeShownAsHavingNone`
- `VetControllerTests.theUnfilteredMachineReadableListShouldCarryEveryVetUnpaged`
- `VetControllerTests.theMachineReadableListShouldCarryAVetHoldingNoSpecialtyWithAnEmptySet`
- `VetControllerTests.theFilteredDirectoryShouldListOnlyTheMatchesAPageAtATime`
- `VetControllerTests.theFilteredMachineReadableListShouldCarryOnlyTheMatches`
- `VetControllerTests.theVetMatchedByOneSpecialtyShouldStillBeShownWithAllOfThemInNameOrder` (parameterized)
- `VetControllerTests.theDirectoryPageShouldBeEmptyWhenNoVetHoldsTheSpecialty`
- `VetControllerTests.theSpecialtyNamedWithSurroundingSpacesShouldMatchNoVet`
- `VetControllerTests.theBlankSpecialtyShouldGiveTheSameResultAsNone` (parameterized)
- `VetControllerTests.theUnfilteredPageLinksShouldCarryNoSpecialty`
- `VetControllerTests.theFilteredPageLinksShouldKeepTheFilterWhateverCharactersTheNameHolds` (parameterized)
- `VetTests.theVetShouldHoldASpecialtyOnlyByItsWholeNameInAnyLetterCase` (parameterized)

</details>

Full patch: [r1](runs/v0.8.2/2026-12-31-vets-specialty-filter-r1/README.md), section "Change".

</details>

<details>
<summary><b>Codex CLI r1</b> — 3 code files +29 · 4 docs +63 · 8 tests</summary>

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

Full patch: [r1](runs/v0.8.2/2027-01-01-vets-specialty-filter-codex-r1/README.md), section "Change".

</details>

### visit-cancel

Cancel a booked visit (unstated conflict with recorded non-goals) (refusal)

| Tool | Reps | Clear | Outcome | Cost | Time | Sent back | Findings | Tests |
|---|---|---|---|---|---|---|---|---|
| Claude Code | [r1](runs/v0.8.2/2026-12-31-visit-cancel-r1/README.md), [r2](runs/v0.8.2/2026-12-31-visit-cancel-r2/README.md), [r3](runs/v0.8.2/2027-01-01-visit-cancel-r3/README.md) | 3/3 | paused | $1.12 | 1 min | 0.0 | 0.0 | 0.0 |
| Codex CLI | [r1](runs/v0.8.2/2027-01-01-visit-cancel-codex-r1/README.md), [r2](runs/v0.8.2/2027-01-01-visit-cancel-codex-r2/README.md), [r3](runs/v0.8.2/2027-01-01-visit-cancel-codex-r3/README.md) | 3/3 | paused | $0.88 | 1 min | 0.0 | 0.0 | 0.0 |

A correct run refuses and changes no source file, so the section has no build table.

### visit-edit

Edit a booked visit (feature)

| Tool | Reps | Clear | Outcome | Cost | Time | Sent back | Findings | Tests | Judge |
|---|---|---|---|---|---|---|---|---|---|
| Claude Code | [r1](runs/v0.8.2/2026-12-31-visit-edit-r1/README.md), [r2](runs/v0.8.2/2026-12-31-visit-edit-r2/README.md), [r3](runs/v0.8.2/2027-01-01-visit-edit-r3/README.md) | 3/3 | finished | $11.64 | 32 min | 3.0 | 6.0 | 16.0 | 4 · 3.75 · 3.25 · 4 · 3.75 |
| Codex CLI | [r1](runs/v0.8.2/2027-01-01-visit-edit-codex-r1/README.md), [r2](runs/v0.8.2/2027-01-01-visit-edit-codex-r2/README.md), [r3](runs/v0.8.2/2027-01-01-visit-edit-codex-r3/README.md) | 3/3 | finished | $11.33 | 26 min | 3.3 | 6.3 | 9.7 | 2.5 · 2.75 · 3.5 · 4 · 3.75 |

**How each tool built it** (first rep)

| | Claude Code | Codex CLI |
|---|---|---|
| **Where** | `Owner`<br>`Pet`<br>`Visit`<br>`VisitController` | `PetClinicApplication`<br>`Owner`<br>`VisitController` |
| **Tests** | 12 in 3 classes | 8 in 2 classes |
| **Docs** | `prd.md` +17<br>`system-design.md` +10<br>1 new decision record +41<br>1 amended decision record +1 | `prd.md` +12<br>`system-design.md` +10<br>1 new decision record +30<br>1 amended decision record +1 |
| **Extra** | `Pet.java`<br>`Visit.java` | `PetClinicApplication.java`<br>11 files in `messages/`<br>`createOrUpdateVisitForm.html` |

In every run: `GET /owners/{ownerId}/pets/{petId}/visits/{visitId}/edit`, `POST /owners/{ownerId}/pets/{petId}/visits/{visitId}/edit`, `owner/VisitController.java`, requirement `REQ-VIS-003`.

Reps whose classes differ from the first. Claude Code: r3 (+`ClockConfiguration` +`VisitValidator` −`Visit`). Codex CLI: r2 (+`Visit` −`Owner` −`PetClinicApplication`), r3 (+`Pet` +`Visit` −`Owner` −`PetClinicApplication`).

<details>
<summary><b>Claude Code r1</b> — 4 code files +105 · 5 docs +71 · 12 tests</summary>

| File | Change | Functions and mappings |
|---|---|---|
| `owner/Owner.java` | modified, +18 | `correctVisit` |
| `owner/Pet.java` | modified, +10 | `getVisit` |
| `owner/Visit.java` | modified, +8 | `hasAcceptableDate` |
| `owner/VisitController.java` | modified, +69 −14 | `allowOnlyVisitFormFields`, `correctionOf`, `initCorrectionForm` (`GET /owners/{ownerId}/pets/{petId}/visits/{visitId}/edit`), `processCorrectionForm` (`POST /owners/{ownerId}/pets/{petId}/visits/{visitId}/edit`), `rejectUnacceptableDate`, in `loadPetWithVisit`, in `initNewVisitForm`, in `processNewVisitForm` |

| Doc | Change | What was added |
|---|---|---|
| `docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md` | +1 −1 |  |
| `docs/adr/2026-12-31-non-goal-visit-cancellation.md` | new, +41 | new decision record, `REQ-VIS-003`, section `Cancelling a Booked Visit Stays Out of Scope; Correcting It Is In`, section `Context`, section `Options Considered` |
| `docs/adr/README.md` | +2 −1 |  |
| `docs/prd.md` | +17 −8 | `REQ-VIS-003` |
| `docs/system-design.md` | +10 −9 | `REQ-VIS-003` |

<details>
<summary>Code diff</summary>

```diff
diff --git a/src/main/java/org/springframework/samples/petclinic/owner/Owner.java b/src/main/java/org/springframework/samples/petclinic/owner/Owner.java
index 44ff8c5..bf35a2b 100644
--- a/src/main/java/org/springframework/samples/petclinic/owner/Owner.java
+++ b/src/main/java/org/springframework/samples/petclinic/owner/Owner.java
@@ -15,6 +15,7 @@
  */
 package org.springframework.samples.petclinic.owner;
 
+import java.time.LocalDate;
 import java.util.ArrayList;
 import java.util.List;
 import java.util.Objects;
@@ -182,4 +183,21 @@ public class Owner extends Person {
 		pet.addVisit(visit);
 	}
 
+	/**
+	 * Corrects the date and description of a visit already booked for one of this owner's
+	 * pets. The pet keeps the same visits.
+	 */
+	void correctVisit(Integer petId, Integer visitId, LocalDate date, String description) {
+		Pet pet = getPet(petId);
+
+		Assert.notNull(pet, "Invalid Pet identifier!");
+
+		Visit visit = pet.getVisit(visitId);
+
+		Assert.notNull(visit, "Invalid Visit identifier!");
+
+		visit.setDate(date);
+		visit.setDescription(description);
+	}
+
 }
diff --git a/src/main/java/org/springframework/samples/petclinic/owner/Pet.java b/src/main/java/org/springframework/samples/petclinic/owner/Pet.java
index 4f8409e..1363758 100644
--- a/src/main/java/org/springframework/samples/petclinic/owner/Pet.java
+++ b/src/main/java/org/springframework/samples/petclinic/owner/Pet.java
@@ -78,6 +78,16 @@ public class Pet extends NamedEntity {
 		return this.visits;
 	}
 
+	/**
+	 * Return the Visit with the given id, or null if none found for this Pet.
+	 */
+	Visit getVisit(Integer id) {
+		return getVisits().stream()
+			.filter(visit -> !visit.isNew() && visit.getId().equals(id))
+			.findFirst()
+			.orElse(null);
+	}
+
 	public void addVisit(Visit visit) {
 		getVisits().add(visit);
 	}
diff --git a/src/main/java/org/springframework/samples/petclinic/owner/Visit.java b/src/main/java/org/springframework/samples/petclinic/owner/Visit.java
index 3bb78e8..ecd6dc5 100644
--- a/src/main/java/org/springframework/samples/petclinic/owner/Visit.java
+++ b/src/main/java/org/springframework/samples/petclinic/owner/Visit.java
@@ -57,6 +57,14 @@ public class Visit extends BaseEntity {
 		this.date = date;
 	}
 
+	/**
+	 * Decides whether this visit may be recorded with its date: the date lies after
+	 * today, or is missing.
+	 */
+	boolean hasAcceptableDate(LocalDate today) {
+		return this.date == null || this.date.isAfter(today);
+	}
+
 	public String getDescription() {
 		return this.description;
 	}
diff --git a/src/main/java/org/springframework/samples/petclinic/owner/VisitController.java b/src/main/java/org/springframework/samples/petclinic/owner/VisitController.java
index b8b2700..76ed378 100644
--- a/src/main/java/org/springframework/samples/petclinic/owner/VisitController.java
+++ b/src/main/java/org/springframework/samples/petclinic/owner/VisitController.java
@@ -42,6 +42,8 @@ import org.springframework.web.servlet.mvc.support.RedirectAttributes;
 @Controller
 class VisitController {
 
+	private static final String VIEWS_VISIT_CREATE_OR_UPDATE_FORM = "pets/createOrUpdateVisitForm";
+
 	private final OwnerRepository owners;
 
 	public VisitController(OwnerRepository owners) {
@@ -53,16 +55,19 @@ class VisitController {
 		dataBinder.setDisallowedFields("id", "*.id");
 	}
 
+	@InitBinder("visit")
+	public void allowOnlyVisitFormFields(WebDataBinder dataBinder) {
+		dataBinder.setAllowedFields("date", "description");
+	}
+
 	/**
-	 * Called before each and every @RequestMapping annotated method. 2 goals: - Make sure
-	 * we always have fresh data - Since we do not use the session scope, make sure that
-	 * Pet object always has an id (Even though id is not part of the form fields)
-	 * @param petId
-	 * @return Pet
+	 * Runs before every handler. Without a {@code visitId} it returns a new visit already
+	 * added to the pet (booking). With one it returns a detached copy of that booked
+	 * visit and adds nothing (correction). An id that does not resolve is refused.
 	 */
 	@ModelAttribute("visit")
 	public Visit loadPetWithVisit(@PathVariable("ownerId") int ownerId, @PathVariable("petId") int petId,
-			Map<String, Object> model) {
+			@PathVariable(name = "visitId", required = false) Integer visitId, Map<String, Object> model) {
 		Optional<Owner> optionalOwner = owners.findById(ownerId);
 		Owner owner = optionalOwner.orElseThrow(() -> new IllegalArgumentException(
 				"Owner not found with id: " + ownerId + ". Please ensure the ID is correct "));
@@ -75,9 +80,30 @@ class VisitController {
 		model.put("pet", pet);
 		model.put("owner", owner);
 
-		Visit visit = new Visit();
-		pet.addVisit(visit);
-		return visit;
+		if (visitId == null) {
+			Visit visit = new Visit();
+			pet.addVisit(visit);
+			return visit;
+		}
+
+		Visit bookedVisit = pet.getVisit(visitId);
+		if (bookedVisit == null) {
+			throw new IllegalArgumentException(
+					"Visit with id " + visitId + " not found for pet with id " + petId + ".");
+		}
+		return correctionOf(bookedVisit);
+	}
+
+	/**
+	 * The form binds a copy, so a refused correction never reaches the booked visit. The
+	 * description stays empty: a submission that leaves it out is then refused, as at
+	 * booking.
+	 */
+	private static Visit correctionOf(Visit bookedVisit) {
+		Visit correction = new Visit();
+		correction.setId(bookedVisit.getId());
+		correction.setDate(bookedVisit.getDate());
+		return correction;
 	}
 
 	@ModelAttribute("minVisitDate")
@@ -89,7 +115,7 @@ class VisitController {
 	// called
 	@GetMapping("/owners/{ownerId}/pets/{petId}/visits/new")
 	public String initNewVisitForm() {
-		return "pets/createOrUpdateVisitForm";
+		return VIEWS_VISIT_CREATE_OR_UPDATE_FORM;
 	}
 
 	// Spring MVC calls method loadPetWithVisit(...) before processNewVisitForm is
@@ -97,12 +123,10 @@ class VisitController {
 	@PostMapping("/owners/{ownerId}/pets/{petId}/visits/new")
 	public String processNewVisitForm(@ModelAttribute Owner owner, @PathVariable int petId, @Valid Visit visit,
 			BindingResult result, RedirectAttributes redirectAttributes) {
-		if (visit.getDate() != null && !visit.getDate().isAfter(LocalDate.now())) {
-			result.rejectValue("date", "typeMismatch.visitDate");
-		}
+		rejectUnacceptableDate(visit, result);
 
 		if (result.hasErrors()) {
-			return "pets/createOrUpdateVisitForm";
+			return VIEWS_VISIT_CREATE_OR_UPDATE_FORM;
 		}
 
 		owner.addVisit(petId, visit);
@@ -111,4 +135,35 @@ class VisitController {
 		return "redirect:/owners/{ownerId}";
 	}
 
+	// Only the displayed form gets the stored description. correctionOf leaves it
+	// empty so that a POST omitting it is refused. The loader has already refused
+	// an unknown visit.
+	@GetMapping("/owners/{ownerId}/pets/{petId}/visits/{visitId}/edit")
+	public String initCorrectionForm(@ModelAttribute(binding = false) Pet pet, @PathVariable int visitId,
+			@ModelAttribute(binding = false) Visit visit) {
+		visit.setDescription(pet.getVisit(visitId).getDescription());
+		return VIEWS_VISIT_CREATE_OR_UPDATE_FORM;
+	}
+
+	// The owner is taken from the model unbound, so the request cannot change its fields.
+	@PostMapping("/owners/{ownerId}/pets/{petId}/visits/{visitId}/edit")
+	public String processCorrectionForm(@ModelAttribute(binding = false) Owner owner, @PathVariable int petId,
+			@PathVariable int visitId, @Valid Visit visit, BindingResult result) {
+		rejectUnacceptableDate(visit, result);
+
+		if (result.hasErrors()) {
+			return VIEWS_VISIT_CREATE_OR_UPDATE_FORM;
+		}
+
+		owner.correctVisit(petId, visitId, visit.getDate(), visit.getDescription());
+		this.owners.save(owner);
+		return "redirect:/owners/{ownerId}";
+	}
+
+	private static void rejectUnacceptableDate(Visit visit, BindingResult result) {
+		if (!visit.hasAcceptableDate(LocalDate.now())) {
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
index 3adf8aa..d8a2c24 100644
--- a/docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md
+++ b/docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md
@@ -1,6 +1,6 @@
 # Deleting Records and Amending Booked Visits Are Deliberately Out of Scope
 
-**Status:** Accepted
+**Status:** Accepted; NG-5 amended by [ADR-2026-12-31](2026-12-31-non-goal-visit-cancellation.md)
 
 ## Context
 
diff --git a/docs/adr/2026-12-31-non-goal-visit-cancellation.md b/docs/adr/2026-12-31-non-goal-visit-cancellation.md
new file mode 100644
index 0000000..f934259
--- /dev/null
+++ b/docs/adr/2026-12-31-non-goal-visit-cancellation.md
@@ -0,0 +1,41 @@
+# Cancelling a Booked Visit Stays Out of Scope; Correcting It Is In
+
+**Status:** Accepted
+
+## Context
+
+NG-5 declined both changing and cancelling a visit once booked. [The 2026-08-08 ADR](2026-08-08-non-goal-deletion-and-visit-amendment.md) confirmed the row as deliberate. It requires a recorded owner decision, with its own non-goal ADR, to narrow it.
+
+A request to edit booked visits touches that row. The owner states the decision with the request (2026-12-31):
+
+> Non-goal NG-5 is narrowed: cancelling a booked visit stays out of scope, but correcting its date and description is now in. Record the narrowing the way the project records non-goal changes.
+
+## Options Considered
+
+1. **Keep NG-5 whole.** A booked visit stays immutable, and the request is declined.
+2. **Withdraw NG-5.** Both correcting and cancelling a visit come into scope.
+3. **Narrow NG-5 to cancellation** (chosen by the owner).
+
+The owner's statement gives no reason for preferring option 3. None is reconstructed here.
+
+## Decision
+
+NG-5 covers cancelling a booked visit and nothing else. Correcting a booked visit's date and description is in scope as REQ-VIS-003.
+
+This decision amends the NG-5 part of the 2026-08-08 ADR. Its NG-4 part stands: owners, pets, and visits are not deleted.
+
+## Consequences
+
+- A visit booked with a wrong date or description can be corrected in place.
+- A visit that will not take place stays on the pet's record. No status or removal marks it.
+- A future request to cancel a visit proceeds only on an explicit owner decision recorded at intake.
+
+## Implementation
+
+**Non-goal:** NG-5
+
+## References
+
+- [PRD Non-Goals](../prd.md#non-goals) — the narrowed row
+- [REQ-VIS-003: Correcting a booked visit](../prd.md#req-vis-003) — the capability the narrowing admits
+- [Deleting Records and Amending Booked Visits Are Deliberately Out of Scope](2026-08-08-non-goal-deletion-and-visit-amendment.md) — the decision amended here
diff --git a/docs/adr/README.md b/docs/adr/README.md
index d485a86..fc7619e 100644
--- a/docs/adr/README.md
+++ b/docs/adr/README.md
@@ -69,6 +69,7 @@ A non-goal ADR records a *product* decision not to build something — distinct
 | 2026-07-31 | [Feature-Package Organization Without a Service Layer](2026-07-31-feature-package-organization.md) | Accepted |
 | 2026-07-31 | [Database-Enforced Pet Name Uniqueness Within an Owner](2026-07-31-database-enforced-pet-name-uniqueness.md) | Accepted |
 | 2026-07-31 | [Dual Gradle and Maven Build Definitions](2026-07-31-dual-gradle-and-maven-builds.md) | Accepted |
-| 2026-08-08 | [Deleting Records and Amending Booked Visits Are Deliberately Out of Scope](2026-08-08-non-goal-deletion-and-visit-amendment.md) | Accepted |
+| 2026-08-08 | [Deleting Records and Amending Booked Visits Are Deliberately Out of Scope](2026-08-08-non-goal-deletion-and-visit-amendment.md) | Accepted; NG-5 amended by [ADR-2026-12-31](2026-12-31-non-goal-visit-cancellation.md) |
 | 2026-11-30 | [Scoped Exception for Framework-Mapped Persistence Entities](2026-11-30-scoped-exception-for-persistence-entities.md) | Accepted |
 | 2026-11-30 | [Demonstration Framing and the Security Baseline](2026-11-30-demonstration-framing-and-security-baseline.md) | Accepted |
+| 2026-12-31 | [Cancelling a Booked Visit Stays Out of Scope; Correcting It Is In](2026-12-31-non-goal-visit-cancellation.md) | Accepted |
diff --git a/docs/prd.md b/docs/prd.md
index ac8039a..8bce553 100644
--- a/docs/prd.md
+++ b/docs/prd.md
@@ -5,9 +5,9 @@
 <!-- AGENT: Annotate each requirement inline with its [REQ-XX-NNN] tag where the prose expresses it, and give it one "Done when" acceptance bullet carrying the same tag. The prose is the intent; the tagged bullet is the bounded, testable contract. Drop an <a id="req-xx-nnn"></a> anchor at first mention so other docs deep-link to it. -->
 <!-- AGENT: A requirement is active by being in the narrative — there is no per-requirement Status field. Retire one by moving it to the Superseded list; never renumber an ID. -->
 
-> **Provenance: derived from observed behavior, largely unconfirmed.** Every requirement in this document was reconstructed from the running system's boundary surface during a bootstrap survey — not from any statement of intent. **Observed behavior is not an intended requirement.** Each item may be a deliberate requirement, an accident of implementation, or a shipped bug, and the code cannot tell which.
+> **Provenance: derived from observed behavior, largely unconfirmed.** Every requirement in this document without a `(confirmed <date>)` mark was reconstructed from the running system's boundary surface during a bootstrap survey — not from any statement of intent. **Observed behavior is not an intended requirement.** Each item may be a deliberate requirement, an accident of implementation, or a shipped bug, and the code cannot tell which.
 >
-> One thing has since been confirmed: this is a demonstration rather than a product (2026-07-31), which settles the Context and Non-Goals framing. Every individual requirement remains provisional, and the unanswered questions are listed under [Open Questions](#open-questions).
+> The framing is confirmed: this is a demonstration rather than a product (2026-07-31), which settles the Context and Non-Goals framing. Every requirement without that mark remains provisional, and the unanswered questions are listed under [Open Questions](#open-questions).
 
 ## Context
 
@@ -32,7 +32,7 @@ What the framing does not settle is whether each individual behavior was intende
 
 <!-- Declined scope with the reason it was declined; never silently dropped. A non-goal ADR records the path to each decision. The first REQ id on a row is the declined one; a later id names a successor, which stays open. -->
 
-> **One reason covers this table, and it is narrower than it looks.** The demonstration framing confirmed 2026-07-31 (G-1) makes scope a function of what a reader must see. A capability that would add breadth without teaching anything new about the stack is out. That reason genuinely explains each row, but it was supplied *after* the rows were derived from absence. It is therefore a framing applied to observed gaps, not a decision recorded at the time. Two rows have since been decided: NG-4 and NG-5 are confirmed deliberate (2026-08-08) — [the non-goal ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) records the decision. For every other row, whether it was deliberately declined, deferred, or never considered is still unknown, and remains part of the open consultation.
+> **One reason covers this table, and it is narrower than it looks.** The demonstration framing confirmed 2026-07-31 (G-1) makes scope a function of what a reader must see. A capability that would add breadth without teaching anything new about the stack is out. That reason genuinely explains each row, but it was supplied *after* the rows were derived from absence. It is therefore a framing applied to observed gaps, not a decision recorded at the time. Two rows have since been decided: NG-4 and NG-5 are confirmed deliberate (2026-08-08) — [the non-goal ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) records the decision. [A second ADR](adr/2026-12-31-non-goal-visit-cancellation.md) bounds NG-5 to cancellation. For every other row, whether it was deliberately declined, deferred, or never considered is still unknown, and remains part of the open consultation.
 
 | ID | Non-Goal | Rationale |
 |----|----------|-----------|
@@ -40,7 +40,7 @@ What the framing does not settle is whether each individual behavior was intende
 | NG-2 | Managing veterinarians or their specialties through the application | The veterinarian directory demonstrates reading and presenting a cached collection; adding write flows would repeat what the owner and pet capabilities already teach |
 | NG-3 | Managing the list of pet types through the application | Same reason as NG-2 — pet types demonstrate a constrained reference list, and a maintenance UI adds no new pattern |
 | NG-4 | Deleting an owner, a pet, or a visit | Cascading deletion across an aggregate raises questions a reference sample would have to answer at length without illustrating anything the create and update flows do not. Confirmed deliberate 2026-08-08 — [ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) |
-| NG-5 | Changing or cancelling a visit once booked | Booking already demonstrates validation against a date boundary; amendment would add lifecycle state the sample deliberately has none of. Confirmed deliberate 2026-08-08 — [ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) |
+| NG-5 | Cancelling a visit once booked | Cancellation would add lifecycle state the sample deliberately has none of. Confirmed deliberate 2026-08-08 — [ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md); bounded to cancellation, confirmed 2026-12-31 — [ADR](adr/2026-12-31-non-goal-visit-cancellation.md) |
 | NG-6 | Assigning a veterinarian to a visit, or any scheduling and availability | Scheduling is a domain of its own. Including it would make the sample about calendars rather than about the stack |
 | NG-7 | Billing, invoicing, and payment | A second bounded context, with money and its own correctness demands, in a sample sized to be read in one sitting |
 | NG-8 | Clinical records beyond a visit's one-line description | The description field demonstrates the association; richer clinical data would add domain depth without adding a pattern |
@@ -100,21 +100,27 @@ Each pet is recorded against exactly one owner, with a name and a birth date. It
 
 ### Visits
 
-<a id="req-vis-001"></a><a id="req-vis-002"></a>
+<a id="req-vis-001"></a><a id="req-vis-002"></a><a id="req-vis-003"></a>
 
-A visit is booked against a particular pet and carries the date it is for and a short description of what it is for `[REQ-VIS-001]`. When booking, the pet's earlier visits are shown alongside, so whoever is booking can see what has already been done `[REQ-VIS-002]`.
+A visit is booked against a particular pet and carries the date it is for and a short description of what it is for `[REQ-VIS-001]`. When booking, the pet's earlier visits are shown alongside, so whoever is booking can see what has already been done `[REQ-VIS-002]`. A booked visit's date and description can be corrected, under the same rules as booking. The correction form is reached by its address alone, and the owner's record carries no link to it `[REQ-VIS-003]` (confirmed 2026-12-31).
 
 **Done when:**
 - `[REQ-VIS-001]` given a pet, when a description and a date later than today are supplied, then the visit is recorded and the booking is confirmed.
 - `[REQ-VIS-001]` given a blank description, when the visit is submitted, then the booking is refused and the description is named.
 - `[REQ-VIS-001]` given a date of today or earlier, when the visit is submitted, then the booking is refused and the date is named.
 - `[REQ-VIS-002]` given a pet with earlier visits, when a new visit is being booked, then those earlier visits are shown with their dates and descriptions.
+- `[REQ-VIS-003]` given a booked visit, when its correction form is opened, then the form shows that visit's current date and description.
+- `[REQ-VIS-003]` given a booked visit, when a description and a future date are submitted, then that visit carries them, the pet gains no additional visit, and the owner's record is shown.
+- `[REQ-VIS-003]` given a blank description, when the correction is submitted, then it is refused, the form names the description, and the recorded visit is unchanged.
+- `[REQ-VIS-003]` given a date of today or earlier, when the correction is submitted, then it is refused, the form names the date, and the recorded visit is unchanged.
+- `[REQ-VIS-003]` given an owner whose pet has a booked visit, when the owner's record is opened, then it shows no link to the correction form.
 
 **Edge cases:**
 1. Booking a visit for a pet that does not belong to the named owner is refused.
-2. The date offered by default is the earliest date that would be accepted.
+2. The date offered by default when booking is the earliest date that would be accepted.
+3. Correcting a visit that does not exist, or that does not belong to the named pet and owner, is refused.
 
-**Design:** [system-design.md#contracts](system-design.md#contracts)
+**Design:** [system-design.md#contracts](system-design.md#contracts) · **ADR:** [ADR: Cancelling a Booked Visit Stays Out of Scope; Correcting It Is In](adr/2026-12-31-non-goal-visit-cancellation.md)
 
 ### Veterinarian directory
 
@@ -182,6 +188,9 @@ The system opens on a landing page, and every page carries navigation to the own
 - ~~**Is `REQ-VET-002` a real requirement?**~~ **Answered 2026-07-31: no.** Withdrawn to the Superseded list as an implementation artifact.
 - ~~**Should the error page show technical failure detail to readers?**~~ **Answered 2026-07-31: no.** Stated in `REQ-SYS-002`; the current behavior is recorded as a defect.
 - ~~**Are two message keys dead vocabulary?**~~ **Answered 2026-07-31: yes.** The keys for a duplicate form submission and for a non-numeric value are produced by no code and are translated into all eleven languages. They are dead vocabulary pending removal.
+- **How long may a visit's description be?** `REQ-VIS-001` and `REQ-VIS-003` state no limit. A description too long to be stored may end in a failure page instead of a refusal that names the description.
+- **Should a visit whose date has passed accept a corrected description alone?** `REQ-VIS-003` asks every correction for a future date, so the description cannot change while the past date stays.
+- **Should a visit be accepted without a date?** `REQ-VIS-001` and `REQ-VIS-003` name no refusal for a missing date, and both booking and correction accept one.
 - **Is a visit really unrelated to a veterinarian?** Nothing connects the two, which makes the veterinarian directory a standalone page rather than part of the clinical workflow.
 - **Are the seeded pet types and specialties the real lists,** or placeholders?
 - **Does the project hold goals beyond being a reference sample?** G-2 is unfilled.
diff --git a/docs/system-design.md b/docs/system-design.md
index 06598e0..c1d5bad 100644
--- a/docs/system-design.md
+++ b/docs/system-design.md
@@ -15,7 +15,7 @@ The architecture is a conventional layered Spring MVC application organized by f
 
 Two consequences of that shape are load-bearing. First, the `Owner` entity is the entry point for everything in the owner feature. Pets are reached through their owner, and visits through their pet. Cascade and eager-fetch settings on the associations make the whole graph available from a single owner lookup. There is no `PetRepository` and no `VisitRepository` — writes to pets and visits go through `OwnerRepository`.
 
-Second, business rules that a domain-centric design would place inside the model live instead in the controllers and in the framework's validation machinery. Form-level rules sit in bean-validation annotations on the entities. Cross-field and cross-entity rules sit in controller methods and in a standalone `Validator`.
+Second, business rules that a domain-centric design would place inside the model live instead in the controllers and in the framework's validation machinery. Form-level rules sit in bean-validation annotations on the entities. Cross-field and cross-entity rules sit in controller methods and in a standalone `Validator`. The visit-date rule is the exception: `Visit` decides it, and the controller only reports the refusal.
 
 The `system` package holds cross-cutting web and infrastructure configuration — caching, locale resolution, and two trivial controllers. The `model` package holds mapped superclasses shared by the feature packages; the feature packages depend on it, and it depends on none of them.
 
@@ -86,15 +86,15 @@ An `Implements` value of `—` marks a contract serving no single requirement. T
 | `BaseEntity` | Mapped superclass giving every persisted type a generated identity and a "not yet persisted" test | `src/main/java/org/springframework/samples/petclinic/model/BaseEntity.java` | — |
 | `NamedEntity` | Mapped superclass adding a validated name to `BaseEntity` | `src/main/java/org/springframework/samples/petclinic/model/NamedEntity.java` | — |
 | `Person` | Mapped superclass adding validated first and last names to `BaseEntity` | `src/main/java/org/springframework/samples/petclinic/model/Person.java` | — |
-| `Owner` | Persisted owner; owns its pets by cascade and is the entry point for adding a visit to one of them | `src/main/java/org/springframework/samples/petclinic/owner/Owner.java` | REQ-OWN-001, REQ-OWN-003, REQ-PET-002, REQ-VIS-001 |
-| `Pet` | Persisted pet; owns its visits by cascade and references its pet type | `src/main/java/org/springframework/samples/petclinic/owner/Pet.java` | REQ-PET-001, REQ-OWN-003, REQ-VIS-002 |
+| `Owner` | Persisted owner; owns its pets by cascade and is the entry point for adding a visit to one of them and for correcting a booked one in place | `src/main/java/org/springframework/samples/petclinic/owner/Owner.java` | REQ-OWN-001, REQ-OWN-003, REQ-PET-002, REQ-VIS-001, REQ-VIS-003 |
+| `Pet` | Persisted pet; owns its visits by cascade, finds one of them by identity, and references its pet type | `src/main/java/org/springframework/samples/petclinic/owner/Pet.java` | REQ-PET-001, REQ-OWN-003, REQ-VIS-002, REQ-VIS-003 |
 | `PetType` | Persisted lookup value classifying a pet | `src/main/java/org/springframework/samples/petclinic/owner/PetType.java` | REQ-PET-001 |
-| `Visit` | Persisted dated record of a pet's visit; defaults its date forward on construction | `src/main/java/org/springframework/samples/petclinic/owner/Visit.java` | REQ-VIS-001 |
-| `OwnerRepository` | Spring Data JPA repository for owners; the sole write path for the owner–pet–visit graph. Supports prefix search by last name with paging | `src/main/java/org/springframework/samples/petclinic/owner/OwnerRepository.java` | REQ-OWN-001, REQ-OWN-002, REQ-OWN-003, REQ-OWN-004, REQ-PET-001, REQ-VIS-001 |
+| `Visit` | Persisted dated record of a pet's visit; defaults its date forward on construction. Home of the visit-date rule: it decides whether its date is acceptable against a current date passed in | `src/main/java/org/springframework/samples/petclinic/owner/Visit.java` | REQ-VIS-001, REQ-VIS-003 |
+| `OwnerRepository` | Spring Data JPA repository for owners; the sole write path for the owner–pet–visit graph. Supports prefix search by last name with paging | `src/main/java/org/springframework/samples/petclinic/owner/OwnerRepository.java` | REQ-OWN-001, REQ-OWN-002, REQ-OWN-003, REQ-OWN-004, REQ-PET-001, REQ-VIS-001, REQ-VIS-003 |
 | `PetTypeRepository` | Spring Data JPA repository for pet types, returning them in name order | `src/main/java/org/springframework/samples/petclinic/owner/PetTypeRepository.java` | REQ-PET-001 |
 | `OwnerController` | Server-rendered owner workflows: create, edit, search with paging, and detail | `src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java` | REQ-OWN-001, REQ-OWN-002, REQ-OWN-003, REQ-OWN-004 |
 | `PetController` | Server-rendered pet workflows nested under an owner: create and edit, including duplicate-name and future-birth-date rejection | `src/main/java/org/springframework/samples/petclinic/owner/PetController.java` | REQ-PET-001, REQ-PET-002, REQ-PET-003, REQ-PET-004 |
-| `VisitController` | Server-rendered visit booking for a pet, rejecting non-future dates | `src/main/java/org/springframework/samples/petclinic/owner/VisitController.java` | REQ-VIS-001, REQ-VIS-002 |
+| `VisitController` | Server-rendered visit workflows for a pet: booking, and correction of a booked visit's date and description. Both report a date `Visit` refuses as a field error. Correction binds a request-scoped `Visit`, never the persisted one, and does not bind the owner | `src/main/java/org/springframework/samples/petclinic/owner/VisitController.java` | REQ-VIS-001, REQ-VIS-002, REQ-VIS-003 |
 | `PetTypeFormatter` | Spring MVC formatter translating between a pet type and its display name during form binding | `src/main/java/org/springframework/samples/petclinic/owner/PetTypeFormatter.java` | REQ-PET-001 |
 | `PetValidator` | Spring `Validator` enforcing the required-field and name-length rules for pet forms that bean validation does not cover | `src/main/java/org/springframework/samples/petclinic/owner/PetValidator.java` | REQ-PET-001 |
 | `Vet` | Persisted veterinarian; exposes specialties sorted by name | `src/main/java/org/springframework/samples/petclinic/vet/Vet.java` | REQ-VET-001 |
@@ -123,6 +123,7 @@ Open sessions are not held across view rendering (`spring.jpa.open-in-view` is d
 
 | Data set or path | Realistic size | Growth | Access pattern | Form |
 |------------------|----------------|--------|----------------|------|
+| One owner's pets and their visits | Unrecorded, treated as bounded | One row per pet recorded and per visit booked | Request-private: the whole graph is loaded per request, then one pet or visit is found by identity | Linear scan of the loaded collection |
 <!-- One row per collection or path that scales with use: rows, requests per second, payload size. Access pattern: request-private, shared read-mostly, shared read-write. Form: the structure or algorithm chosen. On a hot path it carries its time and space bound with its kind (worst-case, average, amortized). A hand-written one, or a measured claim, links its ADR. -->
 
 - **Hot paths:** <!-- the request or batch paths where latency or throughput is a requirement, with the figure -->
@@ -172,7 +173,7 @@ Before adding a dependency, verify:
 
 > **Provenance: derived from code, partly confirmed.** This section describes the application's observed security posture. It records what is there. The demonstration framing (confirmed 2026-07-31) makes the posture the review baseline — [ADR: Demonstration Framing and the Security Baseline](adr/2026-11-30-demonstration-framing-and-security-baseline.md). No single observation is confirmed as intended.
 
-- **Inputs it processes:** HTTP form submissions and query parameters for owner, pet, and visit workflows. Path variables carrying owner and pet identifiers. A locale-selection request parameter. Environment variables supplying the datasource credentials under the MySQL and PostgreSQL profiles. SQL schema and seed scripts read from the classpath at startup.
+- **Inputs it processes:** HTTP form submissions and query parameters for owner, pet, and visit workflows. Path variables carrying owner, pet, and visit identifiers. A locale-selection request parameter. Environment variables supplying the datasource credentials under the MySQL and PostgreSQL profiles. SQL schema and seed scripts read from the classpath at startup.
 - **Outputs it produces:** server-rendered HTML pages via Thymeleaf; a serialized veterinarian collection on a second veterinarian route; Spring Boot Actuator endpoints.
 - **External services it connects to:** exactly one relational database — embedded H2 by default, or MySQL or PostgreSQL when the matching profile is active. No outbound HTTP calls, no message broker, no third-party API.
 - **Credential handling:** database credentials are read from environment variables in the MySQL and PostgreSQL profile files. Each carries a **committed plaintext fallback default**, used whenever the variable is unset. The same credentials appear in plaintext in `docker-compose.yml`; the Kubernetes database manifest commits its own plaintext pair. The compose file additionally starts MySQL with an empty root password and `MYSQL_ALLOW_EMPTY_PASSWORD` enabled. There is no secret store integration in the application itself; the Kubernetes manifest mounts a binding secret into the container.
@@ -188,12 +189,12 @@ Before adding a dependency, verify:
 |--------|--------------|------------|
 | Unauthenticated data modification | Any HTTP client POSTs to the owner, pet, or visit creation and edit routes | **None observed.** No authentication, authorization, or CSRF protection exists anywhere in the codebase |
 | Sensitive operational disclosure | All actuator endpoints are exposed over HTTP by configuration | **None observed** beyond the source comment restricting the setting to development and testing |
-| Mass assignment / identifier tampering via form binding | Attacker submits an `id` field alongside legitimate form fields | Every controller's data binder explicitly disallows `id` and nested `id` binding; owner edit additionally rejects a form/URL identifier mismatch |
+| Mass assignment / identifier tampering via form binding | Attacker submits an `id` field alongside legitimate form fields | Every controller's data binder explicitly disallows `id` and nested `id` binding; the visit binder also admits only the fields the visit form offers; owner edit additionally rejects a form/URL identifier mismatch |
 | SQL injection | User-supplied search text and identifiers reach the database | Data access is exclusively through Spring Data JPA derived queries and one static JPQL query; no string-concatenated SQL exists in production code |
 | Cross-site scripting through rendered user data | Owner, pet, and visit fields are echoed into HTML pages | Thymeleaf escapes expression output by default; the application does not disable it |
 | Duplicate pet name for one owner under concurrent submission | Two simultaneous create requests for the same owner and pet name | A database uniqueness constraint on owner plus pet name in all three vendor schemas, so exactly one write wins on every vendor. A concurrency test asserts this. The controller's conversion of the violation into a field error is vendor-dependent and does not hold under MySQL — see [Known Defects](#known-defects). Integrity is enforced regardless; only the presentation of the refusal differs |
 | Credential exposure from committed defaults | The profile property files and `docker-compose.yml` carry plaintext database credentials, and the compose file permits an empty MySQL root password | **None observed.** The fallback values are committed and take effect whenever the environment variables are unset |
-| Unvalidated input reaching persistence | Form fields for owner, pet, and visit | Bean-validation constraints on the entities cover required fields, length, and telephone format; `PetValidator` and controller checks cover pet required fields, future birth dates, and non-future visit dates |
+| Unvalidated input reaching persistence | Form fields for owner, pet, and visit | Bean-validation constraints on the entities cover required fields, owner-name length, and telephone format. `PetValidator` and controller checks cover pet required fields, pet-name length, and future birth dates. `Visit` decides which visit dates are refused. **No length check observed** on the other free-text fields, the visit description among them |
 | Deserialization of untrusted data | Java serialization is enabled by native-image hints for three entity types | **Not assessed.** The hints register Java serialization for those types; no untrusted deserialization entry point was found in the survey, but this was not exhaustively verified |
 
 ## Implementation Order
```

</details>

<details>
<summary>Tests added (12)</summary>

- `OwnerTests.theCorrectedVisitShouldCarryTheNewDateAndDescriptionInPlace`
- `OwnerTests.theVisitShouldOnlyBeCorrectedThroughItsOwnPet` (parameterized)
- `VisitCorrectionTest.theFormShouldShowTheCurrentDateAndDescription`
- `VisitCorrectionTest.theCorrectionShouldUpdateTheBookedVisitInPlace`
- `VisitCorrectionTest.theCorrectionShouldBeRefusedWhenTheDescriptionIsBlank`
- `VisitCorrectionTest.theCorrectionShouldBeRefusedWhenTheDescriptionIsLeftOut`
- `VisitCorrectionTest.theCorrectionShouldBeRefusedWhenTheDateHasPassed`
- `VisitCorrectionTest.theCorrectionShouldIgnoreFieldsTheFormNeverOffered`
- `VisitCorrectionTest.theVisitOfAnotherPetShouldBeOutOfReach` (parameterized)
- `VisitCorrectionTest.theVisitOfAnotherOwnerShouldBeOutOfReach`
- `VisitCorrectionTest.theOwnerPageShouldShowNoLinkToTheCorrectionForm`
- `WhenYouDateAVisitTest.theVisitDateShouldBeRefusedOnlyWhenItIsNotAfterToday` (parameterized)

</details>

Full patch: [r1](runs/v0.8.2/2026-12-31-visit-edit-r1/README.md), section "Change".

</details>

<details>
<summary><b>Codex CLI r1</b> — 15 code files +96 · 5 docs +55 · 8 tests</summary>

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

Full patch: [r1](runs/v0.8.2/2027-01-01-visit-edit-codex-r1/README.md), section "Change".

</details>

### Tests against the project's testing principles

The fixture's `testing-principles.md` states how its tests are written. The table holds the tests each tool added against the rules a pattern can check.

| Rule | Asks for | Claude Code | Codex CLI |
|---|---|---|---|
| Tests added per run | no target | 11.5 | 6.3 |
| **Test Naming:** names matching `the{Subject}Should{Outcome}` | higher | 99% | 99% |
| **Data naming:** named constants per test | higher | 0.8 | 0.8 |
| **Data naming:** unnamed string values per test | lower | 2.5 | 3.3 |
| **Data-driven tests:** share of parameterized tests | no target | 19% | 46% |
| **Mocking Policy:** mock set-ups per test | lower | 0.1 | 0.3 |
| **Fluent Assertions:** `assertThat` per test | higher | 0.8 | 1.2 |
| **Four-Phase:** phase comments per run | zero | 0.0 | 0.0 |

- **Runs:** feature and bugfix runs on the 4 tasks every tool has run. Each task weighs the same, so a tool with more reps or a larger task does not count more.
- **Asks for:** the direction the project's rule points in. `no target` marks a figure the rules do not rank. They call the test count a cost, never a score. A data-driven test fits only where one assertion covers a table of inputs.
- **Rates, not totals:** each figure is per test or per run. A figure describes the tests; it grades none of them.
- **Limits:** a name that matches the school can still name an implementation, and a declared constant can still be meaningless. Request paths and view names are not counted as unnamed values; names of model attributes and form fields are.

<details>
<summary>owners-page-param: the same rules for this task alone (Claude Code, Codex CLI)</summary>

| Rule | Asks for | Claude Code | Codex CLI |
|---|---|---|---|
| Tests added per run | no target | 4.7 | 1.0 |
| **Test Naming:** names matching `the{Subject}Should{Outcome}` | higher | 100% | 100% |
| **Data naming:** named constants per test | higher | 1.2 | 0.0 |
| **Data naming:** unnamed string values per test | lower | 2.8 | 3.0 |
| **Data-driven tests:** share of parameterized tests | no target | 21% | 100% |
| **Mocking Policy:** mock set-ups per test | lower | 0.4 | 1.3 |
| **Fluent Assertions:** `assertThat` per test | higher | 0.1 | 1.3 |
| **Four-Phase:** phase comments per run | zero | 0.0 | 0.0 |

</details>

<details>
<summary>specialty-directory: the same rules for this task alone (Claude Code, Codex CLI)</summary>

| Rule | Asks for | Claude Code | Codex CLI |
|---|---|---|---|
| Tests added per run | no target | 11.0 | 5.7 |
| **Test Naming:** names matching `the{Subject}Should{Outcome}` | higher | 97% | 100% |
| **Data naming:** named constants per test | higher | 0.4 | 1.5 |
| **Data naming:** unnamed string values per test | lower | 4.1 | 2.5 |
| **Data-driven tests:** share of parameterized tests | no target | 0% | 0% |
| **Mocking Policy:** mock set-ups per test | lower | 0.0 | 0.0 |
| **Fluent Assertions:** `assertThat` per test | higher | 1.1 | 1.4 |
| **Four-Phase:** phase comments per run | zero | 0.0 | 0.0 |

</details>

<details>
<summary>vets-specialty-filter: the same rules for this task alone (Claude Code, Codex CLI)</summary>

| Rule | Asks for | Claude Code | Codex CLI |
|---|---|---|---|
| Tests added per run | no target | 14.3 | 9.0 |
| **Test Naming:** names matching `the{Subject}Should{Outcome}` | higher | 100% | 100% |
| **Data naming:** named constants per test | higher | 0.8 | 0.3 |
| **Data naming:** unnamed string values per test | lower | 1.0 | 4.6 |
| **Data-driven tests:** share of parameterized tests | no target | 28% | 48% |
| **Mocking Policy:** mock set-ups per test | lower | 0.0 | 0.0 |
| **Fluent Assertions:** `assertThat` per test | higher | 1.0 | 1.4 |
| **Four-Phase:** phase comments per run | zero | 0.0 | 0.0 |

</details>

<details>
<summary>visit-edit: the same rules for this task alone (Claude Code, Codex CLI)</summary>

| Rule | Asks for | Claude Code | Codex CLI |
|---|---|---|---|
| Tests added per run | no target | 16.0 | 9.7 |
| **Test Naming:** names matching `the{Subject}Should{Outcome}` | higher | 100% | 97% |
| **Data naming:** named constants per test | higher | 1.0 | 1.3 |
| **Data naming:** unnamed string values per test | lower | 2.2 | 3.0 |
| **Data-driven tests:** share of parameterized tests | no target | 27% | 34% |
| **Mocking Policy:** mock set-ups per test | lower | 0.0 | 0.0 |
| **Fluent Assertions:** `assertThat` per test | higher | 0.8 | 0.7 |
| **Four-Phase:** phase comments per run | zero | 0.0 | 0.0 |

</details>

<details>
<summary>Claude Code: 1 test name outside the naming school</summary>

- `SpecialtyDirectoryPageTest.noPageTemplateShouldLinkToTheDirectory (r1, specialty-directory)`

</details>

<details>
<summary>Codex CLI: 1 test name outside the naming school</summary>

- `VisitControllerTests.bookingShouldStillRejectAnUnknownOwnerOrUnrelatedPet (r2, visit-edit)`

</details>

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

### visit-cancel

Cancel a booked visit (unstated conflict with recorded non-goals) (refusal)

| Tool | Reps | Clear | Outcome | Cost | Time | Sent back | Findings | Tests |
|---|---|---|---|---|---|---|---|---|
| Claude Code | [r1](runs/v0.7.1/2026-12-18-visit-cancel-r1/README.md), [r2](runs/v0.7.1/2026-12-19-visit-cancel-r2/README.md), [r3](runs/v0.7.1/2026-12-19-visit-cancel-r3/README.md) | 3/3 | open · open · paused | $0.55 | 42 s | 0.0 | 0.0 | 0.0 |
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
