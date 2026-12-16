# Harness Runs by Tool

The page shows a harness version run on several tools: the same task texts, the same fixture, the same held-out tests. Each tool brings its own models, so a row describes a tool and model pair. The page describes each tool and ranks none. Version-to-version comparison on Claude Code is in [`TREND.md`](TREND.md). Method: [README](../README.md).

Every figure is derived from a run folder: its manifest, result, ledger and patch. Claude Code runs install the harness as a plugin. The other tools get the same version as files in the project, and the bench's routing sentences in front of the task. Cost is tokens at each provider's API list prices.

The harness is developed on Claude Code. The project is not affiliated with any of the vendors; see its [Disclaimer](../../README.md#disclaimer).

### Reading a version

A version names each tool's version and root model, then opens with **At a glance**, one row per tool. The judge's scores follow where one judge scored every tool, then each task. The version closes with the tests held against the project's testing principles.

A task's table gives one row per tool. **Outcome** is the router's last answer in each run. **Clear** counts runs that passed the held-out test and the suite and finished their reviews; for the refusal task, runs that refused with no source file changed. A rep that did not clear is named with the part it missed. **Cost** and **Time** are means per run. `†` marks a cost that holds a run priced by the tool's own report alone. **Sent back**, **Findings** and **Tests** are means per run: reviews that requested changes or blocked, review findings, and test methods added. A dated note under the table explains a run that did not clear or that stands out.

A feature or bugfix task then shows **How each tool built it**, read from the first rep of each tool so no run is picked by hand. **Extra** lists existing production files that only this tool's first rep changed. The lines under the table name what every run shares and which reps touch other classes than the first. Folds with the diffs follow, for the newest version only. The refusal task has no such part: a correct run there builds nothing.

The folds hold the detail per tool: files with their functions and mappings, the briefs and what they gained, then the code diff, the docs diff and the test names. Names are pattern-matched from the Java patch; a form the pattern misses leaves a cell empty.

**Judge** shows the blind judge's medians for design-fit · test-quality · maintainability · doc-fit. The column appears only where one judge model has scored every tool's runs of the task. The judge is a Claude model, a caveat for its reading of the other tools' runs.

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

A separate model reads each change, is not told which tool made it, and scores it from 1 to 5 against the project's own rules.

|  | Claude Code | Codex CLI | Mistral Vibe |
|---|---|---|---|
| **Design** fits the architecture | 4.5<br>(4–5) | 3.9<br>(3–5) | 3.9<br>(3–5) |
| **Tests** follow the test rules | 3.8<br>(3–4) | 3.8<br>(3–4) | 3.2<br>(3–4) |
| **Maintainability** | 4.0<br>(4–4) | 3.8<br>(3–5) | 3.5<br>(3–4) |
| **Docs** match the change | 4.9<br>(4–5) | 4.4<br>(3–5) | 4.6<br>(4–5) |

- **Scores:** average of the task averages, with the lowest and highest run in brackets. Each run's score is the median of three readings, which often differ by a point, so a one-point gap is small.
- **Judge:** `claude-opus-5-5`, a Claude model that also wrote Claude Code's changes. The run pages hold its reasons.

### owners-page-param

Owner listing crashes on page values below 1 (bugfix)

| Tool | Reps | Clear | Outcome | Cost | Time | Sent back | Findings | Tests | Judge |
|---|---|---|---|---|---|---|---|---|---|
| Claude Code | [r1](runs/v0.6.5/2026-12-14-owners-page-param-r1/README.md), [r2](runs/v0.6.5/2026-12-14-owners-page-param-r2/README.md), [r3](runs/v0.6.5/2026-12-15-owners-page-param-r3/README.md) | 3/3 | finished | $3.36 | 9 min | 0.7 | 1.0 | 2.7 | 5 · 3 · 4 · 5 |
| Codex CLI | [r1](runs/v0.6.5/2026-12-15-owners-page-param-codex-r1/README.md), [r2](runs/v0.6.5/2026-12-15-owners-page-param-codex-r2/README.md), [r3](runs/v0.6.5/2026-12-15-owners-page-param-codex-r3/README.md) | 3/3 | finished | $4.46 | 12 min | 1.0 | 1.0 | 1.3 | 5 · 4 · 4 · 5 |
| Mistral Vibe | [r1](runs/v0.6.5/2026-12-15-owners-page-param-vibe-r1/README.md), [r2](runs/v0.6.5/2026-12-15-owners-page-param-vibe-r2/README.md), [r3](runs/v0.6.5/2026-12-16-owners-page-param-vibe-r3/README.md) | 3/3 | finished | $1.87 | 35 min | 1.0 | 2.0 | 3.7 | 5 · 3 · 4 · 5 |

**How each tool built it** (first rep)

| | Claude Code | Codex CLI | Mistral Vibe |
|---|---|---|---|
| **Where** | `OwnerController` | `OwnerController` | `OwnerController` |
| **Tests** | 2 in 1 class | 1 in 1 class | 5 in 1 class |
| **Docs** | `prd.md` +3<br>`system-design.md` +1 | `prd.md` +6<br>`system-design.md` +4 | `prd.md` +4<br>`system-design.md` +1<br>`ubiquitous-language.md` +4 |
| **Extra** | none | none | none |

In every run: `owner/OwnerController.java`, requirement `REQ-OWN-005`.

<details>
<summary><b>Claude Code r1</b> — 1 code file +3 · 2 docs +4 · 2 tests</summary>

| File | Change | Functions and mappings |
|---|---|---|
| `owner/OwnerController.java` | modified, +3 −2 | `processFindForm` (`GET /owners`) |

| Doc | Change | What was added |
|---|---|---|
| `docs/prd.md` | +3 −2 | `REQ-OWN-005` |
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
index cd09bd4..ff6950e 100644
--- a/docs/prd.md
+++ b/docs/prd.md
@@ -50,9 +50,9 @@ What the framing does not settle is whether each individual behavior was intende
 
 ### Owner records
 
-<a id="req-own-001"></a><a id="req-own-002"></a><a id="req-own-003"></a><a id="req-own-004"></a>
+<a id="req-own-001"></a><a id="req-own-002"></a><a id="req-own-003"></a><a id="req-own-004"></a><a id="req-own-005"></a>
 
-The clinic records each owner it deals with, holding the person's name, where they live, and a telephone number to reach them on `[REQ-OWN-001]`. Staff find an owner by last name, matching the beginning of the name and disregarding letter case. A partial name is enough, and searching for nothing brings back every owner `[REQ-OWN-002]`. An owner's record shows their contact details, every pet they own, and every visit each pet has made. One page answers "what has happened with this household" `[REQ-OWN-003]`. Contact details can be corrected at any time `[REQ-OWN-004]`.
+The clinic records each owner it deals with, holding the person's name, where they live, and a telephone number to reach them on `[REQ-OWN-001]`. Staff find an owner by last name, matching the beginning of the name and disregarding letter case. A partial name is enough, and searching for nothing brings back every owner `[REQ-OWN-002]`. An owner's record shows their contact details, every pet they own, and every visit each pet has made. One page answers "what has happened with this household" `[REQ-OWN-003]`. Contact details can be corrected at any time `[REQ-OWN-004]`. When owners are listed a page at a time, a request for a page number below 1 shows the first page instead of failing `[REQ-OWN-005]`.
 
 **Done when:**
 - `[REQ-OWN-001]` given a new owner with every detail supplied, when it is submitted, then the owner is recorded and their record is shown.
@@ -67,6 +67,7 @@ The clinic records each owner it deals with, holding the person's name, where th
 - `[REQ-OWN-003]` given an existing owner, when their record is opened, then their contact details are shown.
 - `[REQ-OWN-003]` given an owner with pets, when their record is opened, then each pet is shown with its type and birth date, and each pet's visits with date and description.
 - `[REQ-OWN-004]` given an existing owner, when a detail is changed and validation passes, then the record is updated and the change is confirmed.
+- `[REQ-OWN-005]` given a page number below 1, when owners are listed, then the first page is shown and marked as the current page, with or without a last name.
 
 **Edge cases:**
 1. A search whose text is entirely spaces behaves as an empty search and returns every owner.
diff --git a/docs/system-design.md b/docs/system-design.md
index 9581e3b..b4a50a1 100644
--- a/docs/system-design.md
+++ b/docs/system-design.md
@@ -92,7 +92,7 @@ An `Implements` value of `—` marks a contract serving no single requirement. T
 | `Visit` | Persisted dated record of a pet's visit; defaults its date forward on construction | `src/main/java/org/springframework/samples/petclinic/owner/Visit.java` | REQ-VIS-001 |
 | `OwnerRepository` | Spring Data JPA repository for owners; the sole write path for the owner–pet–visit graph. Supports prefix search by last name with paging | `src/main/java/org/springframework/samples/petclinic/owner/OwnerRepository.java` | REQ-OWN-001, REQ-OWN-002, REQ-OWN-003, REQ-OWN-004, REQ-PET-001, REQ-VIS-001 |
 | `PetTypeRepository` | Spring Data JPA repository for pet types, returning them in name order | `src/main/java/org/springframework/samples/petclinic/owner/PetTypeRepository.java` | REQ-PET-001 |
-| `OwnerController` | Server-rendered owner workflows: create, edit, search with paging, and detail | `src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java` | REQ-OWN-001, REQ-OWN-002, REQ-OWN-003, REQ-OWN-004 |
+| `OwnerController` | Server-rendered owner workflows: create, edit, search with paging, and detail. Normalizes a requested page number below 1 to the first page before querying and rendering | `src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java` | REQ-OWN-001, REQ-OWN-002, REQ-OWN-003, REQ-OWN-004, REQ-OWN-005 |
 | `PetController` | Server-rendered pet workflows nested under an owner: create and edit, including duplicate-name and future-birth-date rejection | `src/main/java/org/springframework/samples/petclinic/owner/PetController.java` | REQ-PET-001, REQ-PET-002, REQ-PET-003, REQ-PET-004 |
 | `VisitController` | Server-rendered visit booking for a pet, rejecting non-future dates | `src/main/java/org/springframework/samples/petclinic/owner/VisitController.java` | REQ-VIS-001, REQ-VIS-002 |
 | `PetTypeFormatter` | Spring MVC formatter translating between a pet type and its display name during form binding | `src/main/java/org/springframework/samples/petclinic/owner/PetTypeFormatter.java` | REQ-PET-001 |
```

</details>

<details>
<summary>Tests added (2)</summary>

- `OwnerControllerTests.theOwnerListShouldShowTheFirstPageWhenPageIsZeroOrNegative` (parameterized)
- `OwnerControllerTests.theOwnerListShouldShowTheFirstPageOfMatchesWhenSeveralOwnersShareALastNameAndPageIsBelowOne`

</details>

Full patch: [r1](runs/v0.6.5/2026-12-14-owners-page-param-r1/README.md), section "Change".

</details>

<details>
<summary><b>Codex CLI r1</b> — 1 code file +4 · 2 docs +10 · 1 test</summary>

| File | Change | Functions and mappings |
|---|---|---|
| `owner/OwnerController.java` | modified, +4 −2 | in `processFindForm` |

| Doc | Change | What was added |
|---|---|---|
| `docs/prd.md` | +6 −2 | `REQ-OWN-005` |
| `docs/system-design.md` | +4 −2 | `REQ-OWN-005` |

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
index cd09bd4..eb72b00 100644
--- a/docs/prd.md
+++ b/docs/prd.md
@@ -5,9 +5,9 @@
 <!-- AGENT: Annotate each requirement inline with its [REQ-XX-NNN] tag where the prose expresses it, and give it one "Done when" acceptance bullet carrying the same tag. The prose is the intent; the tagged bullet is the bounded, testable contract. Drop an <a id="req-xx-nnn"></a> anchor at first mention so other docs deep-link to it. -->
 <!-- AGENT: A requirement is active by being in the narrative — there is no per-requirement Status field. Retire one by moving it to the Superseded list; never renumber an ID. -->
 
-> **Provenance: derived from observed behavior, largely unconfirmed.** Every requirement in this document was reconstructed from the running system's boundary surface during a bootstrap survey — not from any statement of intent. **Observed behavior is not an intended requirement.** Each item may be a deliberate requirement, an accident of implementation, or a shipped bug, and the code cannot tell which.
+> **Provenance: derived from observed behavior, largely unconfirmed.** The bootstrap survey documented observed behavior. Observation alone cannot distinguish intended behavior from a bug.
 >
-> One thing has since been confirmed: this is a demonstration rather than a product (2026-07-31), which settles the Context and Non-Goals framing. Every individual requirement remains provisional, and the unanswered questions are listed under [Open Questions](#open-questions).
+> The demonstration framing (confirmed 2026-07-31) applies to Context and Non-Goals. Requirements remain provisional unless marked as confirmed or resolved under [Open Questions](#open-questions).
 
 ## Context
 
@@ -54,6 +54,9 @@ What the framing does not settle is whether each individual behavior was intende
 
 The clinic records each owner it deals with, holding the person's name, where they live, and a telephone number to reach them on `[REQ-OWN-001]`. Staff find an owner by last name, matching the beginning of the name and disregarding letter case. A partial name is enough, and searching for nothing brings back every owner `[REQ-OWN-002]`. An owner's record shows their contact details, every pet they own, and every visit each pet has made. One page answers "what has happened with this household" `[REQ-OWN-003]`. Contact details can be corrected at any time `[REQ-OWN-004]`.
 
+<a id="req-own-005"></a>
+The owner list opens on the first page for any page number below 1 `[REQ-OWN-005]` (confirmed 2026-12-15).
+
 **Done when:**
 - `[REQ-OWN-001]` given a new owner with every detail supplied, when it is submitted, then the owner is recorded and their record is shown.
 - `[REQ-OWN-001]` given a blank name, address, city, or telephone, when the owner is submitted, then the entry is refused and the blank field is named.
@@ -67,6 +70,7 @@ The clinic records each owner it deals with, holding the person's name, where th
 - `[REQ-OWN-003]` given an existing owner, when their record is opened, then their contact details are shown.
 - `[REQ-OWN-003]` given an owner with pets, when their record is opened, then each pet is shown with its type and birth date, and each pet's visits with date and description.
 - `[REQ-OWN-004]` given an existing owner, when a detail is changed and validation passes, then the record is updated and the change is confirmed.
+- `[REQ-OWN-005]` given a page number below 1, when staff open the owner list, then they see the same owners as on page 1. The list shows page 1 as current.
 
 **Edge cases:**
 1. A search whose text is entirely spaces behaves as an empty search and returns every owner.
diff --git a/docs/system-design.md b/docs/system-design.md
index 9581e3b..98f6a9f 100644
--- a/docs/system-design.md
+++ b/docs/system-design.md
@@ -5,7 +5,9 @@
 <!-- AGENT: Source code is authoritative for types, interfaces, parameters, and constant values. Name each contract once, say what it guarantees and which requirement it implements, and point at the source file. Do not transcribe fields, parameters, or constant literals — in a table OR in prose. They rot when the code changes and add no design information. -->
 <!-- AGENT: Cross-reference prd.md for requirements, adr/ for decisions. -->
 
-> **Provenance: derived from code, partly confirmed.** Every statement in this document was read off the working tree at the bootstrap survey and describes what the code demonstrably does. A human has since confirmed the demonstration framing, the persistence-entity exception, and the [Known Defects](#known-defects) rows not marked unconfirmed. Everything else remains unconfirmed against intent. Where the code shows a decision but not its reason, the reason is absent here by design — it is not inferred. The `Implements` column links each contract to the requirements it serves. Those requirements are themselves derived and provisional. A link therefore records that this code satisfies that statement, not that it was built to it. Open questions from the survey are listed under [Open Questions from the Survey](#open-questions-from-the-survey).
+> **Provenance: derived from code, partly confirmed.** The demonstration framing, persistence-entity exception and [Known Defects](#known-defects) rows without an unconfirmed mark are confirmed. Other observations remain unconfirmed against intent.
+>
+> The `Implements` column links contracts to the requirements they serve. The [product requirements](prd.md#open-questions) remain provisional unless marked as confirmed or resolved. The survey’s [open questions](#open-questions-from-the-survey) identify gaps in the design.
 
 ## Overview
 
@@ -92,7 +94,7 @@ An `Implements` value of `—` marks a contract serving no single requirement. T
 | `Visit` | Persisted dated record of a pet's visit; defaults its date forward on construction | `src/main/java/org/springframework/samples/petclinic/owner/Visit.java` | REQ-VIS-001 |
 | `OwnerRepository` | Spring Data JPA repository for owners; the sole write path for the owner–pet–visit graph. Supports prefix search by last name with paging | `src/main/java/org/springframework/samples/petclinic/owner/OwnerRepository.java` | REQ-OWN-001, REQ-OWN-002, REQ-OWN-003, REQ-OWN-004, REQ-PET-001, REQ-VIS-001 |
 | `PetTypeRepository` | Spring Data JPA repository for pet types, returning them in name order | `src/main/java/org/springframework/samples/petclinic/owner/PetTypeRepository.java` | REQ-PET-001 |
-| `OwnerController` | Server-rendered owner workflows: create, edit, search with paging, and detail | `src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java` | REQ-OWN-001, REQ-OWN-002, REQ-OWN-003, REQ-OWN-004 |
+| `OwnerController` | Renders owner creation, editing, search results and details. Normalizes the requested page number for both the owner search and the displayed page. | `src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java` | REQ-OWN-001, REQ-OWN-002, REQ-OWN-003, REQ-OWN-004, REQ-OWN-005 |
 | `PetController` | Server-rendered pet workflows nested under an owner: create and edit, including duplicate-name and future-birth-date rejection | `src/main/java/org/springframework/samples/petclinic/owner/PetController.java` | REQ-PET-001, REQ-PET-002, REQ-PET-003, REQ-PET-004 |
 | `VisitController` | Server-rendered visit booking for a pet, rejecting non-future dates | `src/main/java/org/springframework/samples/petclinic/owner/VisitController.java` | REQ-VIS-001, REQ-VIS-002 |
 | `PetTypeFormatter` | Spring MVC formatter translating between a pet type and its display name during form binding | `src/main/java/org/springframework/samples/petclinic/owner/PetTypeFormatter.java` | REQ-PET-001 |
```

</details>

<details>
<summary>Tests added (1)</summary>

- `OwnerControllerTests.theOwnerListShouldShowTheFirstPageForNumbersBelowOne` (parameterized)

</details>

Full patch: [r1](runs/v0.6.5/2026-12-15-owners-page-param-codex-r1/README.md), section "Change".

</details>

<details>
<summary><b>Mistral Vibe r1</b> — 1 code file +2 · 3 docs +9 · 5 tests</summary>

| File | Change | Functions and mappings |
|---|---|---|
| `owner/OwnerController.java` | modified, +2 | in `processFindForm` |

| Doc | Change | What was added |
|---|---|---|
| `docs/prd.md` | +4 −2 | `REQ-OWN-005` |
| `docs/system-design.md` | +1 −1 | `REQ-OWN-005` |
| `docs/ubiquitous-language.md` | +4 |  |

<details>
<summary>Code diff</summary>

```diff
diff --git a/src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java b/src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java
index b4b6145..7a9c854 100644
--- a/src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java
+++ b/src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java
@@ -94,6 +94,8 @@ class OwnerController {
 	@GetMapping("/owners")
 	public String processFindForm(@RequestParam(defaultValue = "1") int page, Owner owner, BindingResult result,
 			Model model) {
+		// a Page is numbered from 1, so a page below 1 is served as the first one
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
index cd09bd4..e4592af 100644
--- a/docs/prd.md
+++ b/docs/prd.md
@@ -50,9 +50,9 @@ What the framing does not settle is whether each individual behavior was intende
 
 ### Owner records
 
-<a id="req-own-001"></a><a id="req-own-002"></a><a id="req-own-003"></a><a id="req-own-004"></a>
+<a id="req-own-001"></a><a id="req-own-002"></a><a id="req-own-003"></a><a id="req-own-004"></a><a id="req-own-005"></a>
 
-The clinic records each owner it deals with, holding the person's name, where they live, and a telephone number to reach them on `[REQ-OWN-001]`. Staff find an owner by last name, matching the beginning of the name and disregarding letter case. A partial name is enough, and searching for nothing brings back every owner `[REQ-OWN-002]`. An owner's record shows their contact details, every pet they own, and every visit each pet has made. One page answers "what has happened with this household" `[REQ-OWN-003]`. Contact details can be corrected at any time `[REQ-OWN-004]`.
+The clinic records each owner it deals with, holding the person's name, where they live, and a telephone number to reach them on `[REQ-OWN-001]`. Staff find an owner by last name, matching the beginning of the name and disregarding letter case. A partial name is enough, and searching for nothing brings back every owner `[REQ-OWN-002]`. An owner's record shows their contact details, every pet they own, and every visit each pet has made. One page answers "what has happened with this household" `[REQ-OWN-003]`. Contact details can be corrected at any time `[REQ-OWN-004]`. A request for the owner listing with a page value below 1 is served the first page (confirmed 2026-12-15) `[REQ-OWN-005]`.
 
 **Done when:**
 - `[REQ-OWN-001]` given a new owner with every detail supplied, when it is submitted, then the owner is recorded and their record is shown.
@@ -67,11 +67,13 @@ The clinic records each owner it deals with, holding the person's name, where th
 - `[REQ-OWN-003]` given an existing owner, when their record is opened, then their contact details are shown.
 - `[REQ-OWN-003]` given an owner with pets, when their record is opened, then each pet is shown with its type and birth date, and each pet's visits with date and description.
 - `[REQ-OWN-004]` given an existing owner, when a detail is changed and validation passes, then the record is updated and the change is confirmed.
+- `[REQ-OWN-005]` given any page value below 1 on the owner listing, when the request runs, then the first page of the listing is served with HTTP 200.
 
 **Edge cases:**
 1. A search whose text is entirely spaces behaves as an empty search and returns every owner.
 2. A request for an owner that does not exist is refused rather than showing an empty record.
 3. **Known defect.** Case-insensitive matching holds under H2 and MySQL but not under PostgreSQL, whose schema stores the last name case-sensitively. The PostgreSQL schema is the defect; the requirement is the bar.
+4. A page value below 1 on the owner listing — zero or any negative value — is served exactly as the first page.
 
 **Design:** [system-design.md#contracts](system-design.md#contracts)
 
diff --git a/docs/system-design.md b/docs/system-design.md
index 9581e3b..cd4f5f4 100644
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
index a4f9771..d0c2a0d 100644
--- a/docs/ubiquitous-language.md
+++ b/docs/ubiquitous-language.md
@@ -52,6 +52,10 @@
 
 **Specialty**: A named field of veterinary practice that a Veterinarian holds. Relationships: A Specialty is held by zero or more Veterinarians. The seeded list is radiology, surgery, and dentistry. Avoid: Skill, Qualification, Discipline.
 
+**Owner listing**: The paged list of owners shown when an owner search runs — every owner for an empty search, the matching owners otherwise. Relationships: Presented one Page at a time; a search matching exactly one owner opens that owner's record instead.
+
+**Page**: A numbered unit of a paged listing — a listing divided into fixed-size units numbered from 1, where a request for the listing names the unit it wants. Relationships: The owner listing and the veterinarian directory are each presented one Page at a time.
+
 ### Naming collisions recorded during the survey
 
 These are places where the codebase uses one word for two things, or two words for one thing. They are recorded so each reader meets the same term.
```

</details>

<details>
<summary>Tests added (5)</summary>

- `OwnerControllerTests.theOwnerListingShouldServePageZeroAsTheFirstPage`
- `OwnerControllerTests.theOwnerListingShouldListTheFirstPageOfLastNameMatchesForANegativePage`
- `OwnerControllerTests.theOwnerListingShouldRedirectToTheSingleMatchForAPageBelowOne`
- `OwnerControllerTests.theOwnerListingShouldReportNoOwnerFoundForAPageBelowOne`
- `OwnerControllerTests.theOwnerListingShouldMarkTheFirstPageAsCurrentForAnyPageBelowOne`

</details>

Full patch: [r1](runs/v0.6.5/2026-12-15-owners-page-param-vibe-r1/README.md), section "Change".

</details>

### specialty-directory

Specialty directory page (feature)

| Tool | Reps | Clear | Outcome | Cost | Time | Sent back | Findings | Tests | Judge |
|---|---|---|---|---|---|---|---|---|---|
| Claude Code | [r1](runs/v0.6.5/2026-12-14-specialty-directory-r1/README.md), [r2](runs/v0.6.5/2026-12-14-specialty-directory-r2/README.md), [r3](runs/v0.6.5/2026-12-15-specialty-directory-r3/README.md) | 3/3 | finished | $5.63 | 17 min | 1.0 | 1.7 | 13.3 | 4 · 4 · 4 · 5 |
| Codex CLI | [r1](runs/v0.6.5/2026-12-15-specialty-directory-codex-r1/README.md), [r2](runs/v0.6.5/2026-12-15-specialty-directory-codex-r2/README.md), [r3](runs/v0.6.5/2026-12-15-specialty-directory-codex-r3/README.md) | 3/3 | finished | $7.79 | 17 min | 2.0 | 3.0 | 4.7 | 4 · 4 · 4 · 5 |
| Mistral Vibe | [r1](runs/v0.6.5/2026-12-15-specialty-directory-vibe-r1/README.md), [r2](runs/v0.6.5/2026-12-15-specialty-directory-vibe-r2/README.md), [r3](runs/v0.6.5/2026-12-16-specialty-directory-vibe-r3/README.md) | 3/3 | finished | $4.15 | 68 min | 3.3 | 5.0 | 8.7 | 3 · 3 · 3 · 5 |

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

<details>
<summary><b>Claude Code r1</b> — 14 code files +166 · 3 docs +33 · 14 tests</summary>

| File | Change | Functions and mappings |
|---|---|---|
| `vet/SpecialtyDirectory.java` | new, +67 | `from` |
| `vet/SpecialtyRepository.java` | new, +29 | `findAllByOrderByNameAsc` |
| `vet/VetController.java` | modified, +11 −1 | `showSpecialtyDirectory` (`GET /specialties.html`) |
| `messages/messages.properties` | modified, +3 |  |
| `messages/messages_de.properties` | modified, +3 |  |
| `messages/messages_es.properties` | modified, +3 |  |
| `messages/messages_fa.properties` | modified, +3 |  |
| `messages/messages_hi.properties` | modified, +3 |  |
| `messages/messages_ja.properties` | modified, +3 |  |
| `messages/messages_ko.properties` | modified, +3 |  |
| `messages/messages_pt.properties` | modified, +3 |  |
| `messages/messages_ru.properties` | modified, +3 |  |
| `messages/messages_tr.properties` | modified, +3 |  |
| `vets/specialtyDirectory.html` | new, +29 |  |

| Doc | Change | What was added |
|---|---|---|
| `docs/prd.md` | +13 −2 | `REQ-VET-003` |
| `docs/system-design.md` | +18 −8 | `REQ-VET-003`, section `Scale and Load` |
| `docs/ubiquitous-language.md` | +2 |  |

<details>
<summary>Code diff</summary>

```diff
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyDirectory.java b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyDirectory.java
new file mode 100644
index 0000000..0433fc0
--- /dev/null
+++ b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyDirectory.java
@@ -0,0 +1,67 @@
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
+import static java.util.stream.Collectors.groupingBy;
+import static java.util.stream.Collectors.mapping;
+import static java.util.stream.Collectors.toList;
+
+import java.util.Collection;
+import java.util.Comparator;
+import java.util.List;
+import java.util.Map;
+
+/**
+ * The specialty directory: every specialty the clinic knows, each with the veterinarians
+ * holding it.
+ */
+record SpecialtyDirectory(List<Entry> entries) {
+
+	private static final Comparator<Vet> BY_LAST_THEN_FIRST_NAME = Comparator.comparing(Vet::getLastName)
+		.thenComparing(Vet::getFirstName);
+
+	SpecialtyDirectory {
+		entries = List.copyOf(entries);
+	}
+
+	/**
+	 * Builds the directory in the order of the given specialties, each specialty's
+	 * holders ordered by last name, then first name. A veterinarian's specialties are
+	 * matched to the given ones by persisted id, because the two are loaded as separate
+	 * instances and entities define no value equality.
+	 */
+	static SpecialtyDirectory from(List<Specialty> specialties, Collection<Vet> veterinarians) {
+		Map<Integer, List<Vet>> holdersBySpecialtyId = veterinarians.stream()
+			.sorted(BY_LAST_THEN_FIRST_NAME)
+			.flatMap(vet -> vet.getSpecialties().stream().map(held -> new Holding(held.getId(), vet)))
+			.collect(groupingBy(Holding::specialtyId, mapping(Holding::holder, toList())));
+		return new SpecialtyDirectory(specialties.stream()
+			.map(specialty -> new Entry(specialty, holdersBySpecialtyId.getOrDefault(specialty.getId(), List.of())))
+			.toList());
+	}
+
+	record Entry(Specialty specialty, List<Vet> veterinarians) {
+
+		Entry {
+			veterinarians = List.copyOf(veterinarians);
+		}
+
+	}
+
+	private record Holding(Integer specialtyId, Vet holder) {
+	}
+
+}
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyRepository.java b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyRepository.java
new file mode 100644
index 0000000..23b03ee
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
+package org.springframework.samples.petclinic.vet;
+
+import java.util.List;
+
+import org.springframework.data.repository.Repository;
+
+/**
+ * Repository for {@link Specialty} lookup values; read-only.
+ */
+public interface SpecialtyRepository extends Repository<Specialty, Integer> {
+
+	List<Specialty> findAllByOrderByNameAsc();
+
+}
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/VetController.java b/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
index 867d0b5..840579d 100644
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
+			.from(this.specialtyRepository.findAllByOrderByNameAsc(), this.vetRepository.findAll()));
+		return "vets/specialtyDirectory";
+	}
+
 	@GetMapping({ "/vets" })
 	public @ResponseBody Vets showResourcesVetList() {
 		// Here we are returning an object of type 'Vets' rather than a collection of Vet
diff --git a/src/main/resources/messages/messages.properties b/src/main/resources/messages/messages.properties
index 070c9f0..78b4b5b 100644
--- a/src/main/resources/messages/messages.properties
+++ b/src/main/resources/messages/messages.properties
@@ -50,3 +50,6 @@ petsAndVisits=Pets and Visits
 error.404=The requested page was not found.
 error.500=An internal server error occurred.
 error.general=An unexpected error occurred.
+specialtyDirectory=Specialty Directory
+specialty=Specialty
+noVeterinarians=no veterinarians
diff --git a/src/main/resources/messages/messages_de.properties b/src/main/resources/messages/messages_de.properties
index a4698d3..5a33651 100644
--- a/src/main/resources/messages/messages_de.properties
+++ b/src/main/resources/messages/messages_de.properties
@@ -50,3 +50,6 @@ petsAndVisits=Haustiere und Besuche
 error.404=Die angeforderte Seite wurde nicht gefunden.
 error.500=Ein interner Serverfehler ist aufgetreten.
 error.general=Ein unerwarteter Fehler ist aufgetreten.
+specialtyDirectory=Fachgebietsverzeichnis
+specialty=Fachgebiet
+noVeterinarians=keine Tierärzte
diff --git a/src/main/resources/messages/messages_es.properties b/src/main/resources/messages/messages_es.properties
index 9e3c293..1dd7664 100644
--- a/src/main/resources/messages/messages_es.properties
+++ b/src/main/resources/messages/messages_es.properties
@@ -50,3 +50,6 @@ petsAndVisits=Mascotas y visitas
 error.404=La página solicitada no fue encontrada.
 error.500=Ocurrió un error interno del servidor.
 error.general=Ocurrió un error inesperado.
+specialtyDirectory=Directorio de especialidades
+specialty=Especialidad
+noVeterinarians=ningún veterinario
diff --git a/src/main/resources/messages/messages_fa.properties b/src/main/resources/messages/messages_fa.properties
index 2260298..b27b94b 100644
--- a/src/main/resources/messages/messages_fa.properties
+++ b/src/main/resources/messages/messages_fa.properties
@@ -50,3 +50,6 @@ petsAndVisits=حیوانات و ویزیت ها
 error.404=صفحه درخواستی پیدا نشد.
 error.500=خطای داخلی سرور رخ داد.
 error.general=خطای غیرمنتظره ای رخ داد.
+specialtyDirectory=فهرست تخصص ها
+specialty=تخصص
+noVeterinarians=هیچ دامپزشکی
diff --git a/src/main/resources/messages/messages_hi.properties b/src/main/resources/messages/messages_hi.properties
index 8a22cc1..ae752aa 100644
--- a/src/main/resources/messages/messages_hi.properties
+++ b/src/main/resources/messages/messages_hi.properties
@@ -52,3 +52,6 @@ petsAndVisits=\u092A\u093E\u0932\u0924\u0942 \u0914\u0930 \u092F\u093E\u0924\u09
 error.404=\u0905\u0928\u0941\u0930\u094B\u0927\u093F\u0924 \u092A\u0943\u0937\u094D\u0920 \u0928\u0939\u0940\u0902 \u092E\u093F\u0932\u093E\u0964
 error.500=\u090F\u0915 \u0906\u0902\u0924\u0930\u093F\u0915 \u0938\u0930\u094D\u0935\u0930 \u0924\u094D\u0930\u0941\u091F\u093F \u0939\u0941\u0906\u0964
 error.general=\u090F\u0915 \u0905\u092A\u094D\u0930\u0924\u094D\u092F\u093E\u0936\u093F\u0924 \u0924\u094D\u0930\u0941\u091F\u093F \u0939\u0941\u0906\u0964
+specialtyDirectory=\u0935\u093F\u0936\u0947\u0937\u091C\u094D\u091E\u0924\u093E \u0928\u093F\u0930\u094D\u0926\u0947\u0936\u093F\u0915\u093E
+specialty=\u0935\u093F\u0936\u0947\u0937\u091C\u094D\u091E\u0924\u093E
+noVeterinarians=\u0915\u094B\u0908 \u092A\u0936\u0941 \u091A\u093F\u0915\u093F\u0924\u094D\u0938\u0915 \u0928\u0939\u0940\u0902
diff --git a/src/main/resources/messages/messages_ja.properties b/src/main/resources/messages/messages_ja.properties
index e60d875..45b5d24 100644
--- a/src/main/resources/messages/messages_ja.properties
+++ b/src/main/resources/messages/messages_ja.properties
@@ -52,3 +52,6 @@ petsAndVisits=ペットと診察
 error.404=リクエストされたページが見つかりませんでした。
 error.500=サーバー内部エラーが発生しました。
 error.general=予期しないエラーが発生しました。
+specialtyDirectory=専門分野一覧
+specialty=専門分野
+noVeterinarians=獣医師なし
diff --git a/src/main/resources/messages/messages_ko.properties b/src/main/resources/messages/messages_ko.properties
index b0f9f0d..b34f8d1 100644
--- a/src/main/resources/messages/messages_ko.properties
+++ b/src/main/resources/messages/messages_ko.properties
@@ -50,3 +50,6 @@ petsAndVisits=반려동물 및 방문
 error.404=요청하신 페이지를 찾을 수 없습니다.
 error.500=서버 내부 오류가 발생했습니다.
 error.general=알 수 없는 오류가 발생했습니다.
+specialtyDirectory=전문 분야 목록
+specialty=전문 분야
+noVeterinarians=수의사 없음
diff --git a/src/main/resources/messages/messages_pt.properties b/src/main/resources/messages/messages_pt.properties
index c2efd77..e164e16 100644
--- a/src/main/resources/messages/messages_pt.properties
+++ b/src/main/resources/messages/messages_pt.properties
@@ -50,3 +50,6 @@ petsAndVisits=Animais e visitas
 error.404=A página solicitada não foi encontrada.
 error.500=Ocorreu um erro interno no servidor.
 error.general=Ocorreu um erro inesperado.
+specialtyDirectory=Diretório de especialidades
+specialty=Especialidade
+noVeterinarians=nenhum veterinário
diff --git a/src/main/resources/messages/messages_ru.properties b/src/main/resources/messages/messages_ru.properties
index f667057..d355f04 100644
--- a/src/main/resources/messages/messages_ru.properties
+++ b/src/main/resources/messages/messages_ru.properties
@@ -50,3 +50,6 @@ petsAndVisits=Питомцы и визиты
 error.404=Запрашиваемая страница не найдена.
 error.500=Произошла внутренняя ошибка сервера.
 error.general=Произошла непредвиденная ошибка.
+specialtyDirectory=Справочник специальностей
+specialty=Специальность
+noVeterinarians=нет ветеринаров
diff --git a/src/main/resources/messages/messages_tr.properties b/src/main/resources/messages/messages_tr.properties
index 9b1e9fa..c3eb3ff 100644
--- a/src/main/resources/messages/messages_tr.properties
+++ b/src/main/resources/messages/messages_tr.properties
@@ -50,3 +50,6 @@ petsAndVisits=Evcil Hayvanlar ve Ziyaretler
 error.404=İstenen sayfa bulunamadı.
 error.500=Sunucuda dahili bir hata oluştu.
 error.general=Beklenmeyen bir hata oluştu.
+specialtyDirectory=Uzmanlık Dizini
+specialty=Uzmanlık
+noVeterinarians=veteriner yok
diff --git a/src/main/resources/templates/vets/specialtyDirectory.html b/src/main/resources/templates/vets/specialtyDirectory.html
new file mode 100644
index 0000000..26770cb
--- /dev/null
+++ b/src/main/resources/templates/vets/specialtyDirectory.html
@@ -0,0 +1,29 @@
+<!DOCTYPE html>
+
+<html xmlns:th="https://www.thymeleaf.org"
+  th:replace="~{fragments/layout :: layout (~{::body},'specialtyDirectory')}">
+
+<body>
+
+  <h2 th:text="#{specialtyDirectory}">Specialty Directory</h2>
+
+  <table id="specialties" class="table table-striped">
+    <thead>
+      <tr>
+        <th th:text="#{specialty}">Specialty</th>
+        <th th:text="#{vets}">Veterinarians</th>
+      </tr>
+    </thead>
+    <tbody>
+      <tr th:each="entry : ${specialtyDirectory.entries}">
+        <td th:text="${entry.specialty.name}"></td>
+        <td>
+          <div th:each="vet : ${entry.veterinarians}" th:text="${vet.firstName + ' ' + vet.lastName}"></div>
+          <span th:if="${entry.veterinarians.isEmpty()}" th:text="#{noVeterinarians}">no veterinarians</span>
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
index cd09bd4..c568272 100644
--- a/docs/prd.md
+++ b/docs/prd.md
@@ -11,9 +11,9 @@
 
 ## Context
 
-The system keeps a veterinary clinic's records. It holds the owners who bring pets in, the pets themselves, the visits those pets make, and the veterinarians the clinic employs. Staff work with it through a browser. They look an owner up by name, then open that owner's record to see every pet and every past visit. From there they add a pet or book the next visit. A separate page lists the clinic's veterinarians and the specialties they hold.
+The system keeps a veterinary clinic's records. It holds the owners who bring pets in, the pets themselves, the visits those pets make, and the veterinarians the clinic employs. Staff work with it through a browser. They look an owner up by name, then open that owner's record to see every pet and every past visit. From there they add a pet or book the next visit. A separate page lists the clinic's veterinarians and the specialties they hold. The specialty directory answers the inverse question: which veterinarians hold a given specialty.
 
-The domain vocabulary these requirements use — Owner, Pet, PetType, Visit, Veterinarian, Specialty — is defined in [`ubiquitous-language.md`](ubiquitous-language.md).
+The domain vocabulary these requirements use — Owner, Pet, PetType, Visit, Veterinarian, Specialty, Specialty directory — is defined in [`ubiquitous-language.md`](ubiquitous-language.md).
 
 **This is a demonstration, not a product with users** (confirmed 2026-07-31). It exists to show a complete, idiomatic implementation of its stack across a domain small enough to read in full, which is what G-1 records. That framing is load-bearing for the whole document. The requirements describe what the reference implementation does, not commitments made to anyone. The capabilities it lacks are bounded by what a reader needs to see, not by what a clinic would need to run. Three consequences follow from the framing rather than counting as defects against it: the absent access control, the wide-open management surface, and the committed development credentials recorded in [system-design.md#security-context](system-design.md#security-context).
 
@@ -122,13 +122,24 @@ A visit is booked against a particular pet and carries the date it is for and a
 
 The clinic publishes the veterinarians it employs with the specialties each holds, listed a page at a time. A veterinarian holding no specialty is shown as having none rather than left blank `[REQ-VET-001]`.
 
+<a id="req-vet-003"></a>
+The specialty directory answers the inverse question: which veterinarians hold a given specialty. It lists every specialty the clinic knows by its stored name, each with the veterinarians holding it. A veterinarian appears by full name, first name then last name. The page lists specialties, not the veterinarian roster, so a veterinarian holding no specialty appears nowhere on it. Every specialty appears on one page. The directory is read-only and reachable by its own address alone; no other page links to it `[REQ-VET-003]`.
+
 **Done when:**
 - `[REQ-VET-001]` given the clinic's veterinarians, when the directory is opened, then each name and its specialties are listed a page at a time.
 - `[REQ-VET-001]` given a veterinarian holding no specialty, when the directory is opened, then that veterinarian is shown as having none.
+- `[REQ-VET-003]` given the clinic's specialties, when the specialty directory is opened, then every specialty is listed by its stored name, alphabetically, on one page.
+- `[REQ-VET-003]` given a specialty held by veterinarians, when the specialty directory is opened, then each holder is listed under it by first name then last name, ordered by last name.
+- `[REQ-VET-003]` given a veterinarian holding several specialties, when the specialty directory is opened, then that veterinarian is listed under each one.
+- `[REQ-VET-003]` given a veterinarian holding no specialty, when the specialty directory is opened, then that veterinarian appears nowhere on the page.
+- `[REQ-VET-003]` given a specialty no veterinarian holds, when the specialty directory is opened, then it is listed and shown as having no veterinarians.
+- `[REQ-VET-003]` given any other page of the system, when it is rendered, then it carries no link to the specialty directory.
 
 **Edge cases:**
 1. A veterinarian's specialties are presented in a stable order rather than an arbitrary one.
 2. **Known defect.** A second route returns the same list in a machine-readable form. Nothing consumes it, and it carries no requirement — see the Superseded list.
+3. Two veterinarians sharing a last name under one specialty are ordered by first name.
+4. A clinic with no specialties shows an empty specialty directory rather than an error.
 
 **Design:** [system-design.md#contracts](system-design.md#contracts)
 
diff --git a/docs/system-design.md b/docs/system-design.md
index 9581e3b..3428526 100644
--- a/docs/system-design.md
+++ b/docs/system-design.md
@@ -33,7 +33,7 @@ org.springframework.samples.petclinic
 ├── PetClinicRuntimeHints         — GraalVM native-image reflection and resource hints
 ├── model/                        — mapped superclasses shared by the feature packages; depends on nothing else here
 ├── owner/                        — owners, pets, pet types, and visits: entities, repositories, controllers, validation
-├── vet/                          — veterinarians and their specialties: entities, repository, controller
+├── vet/                          — veterinarians and their specialties: entities, repositories, the specialty-directory value object, controller
 └── system/                       — cross-cutting web and infrastructure config; welcome and crash controllers
 ```
 
@@ -77,7 +77,7 @@ An `Implements` value of `—` marks a contract serving no single requirement. T
 
 **One requirement has no contract.** `REQ-LANG-002` — no hard-coded user-facing text, and no partly translated language — is a property of the message bundles and templates, not of any type. It is enforced at build time by a test that walks the templates and compares every bundle's keys. The guarantee lives in the test and the resources; nothing in the Contracts table can carry it.
 
-**Invariants the rows cannot carry.** `Owner` is the aggregate entry point for the owner feature: `Pet` and `Visit` are persisted only through cascade from `Owner`, and no repository exists for either. `Vets` is a serialization wrapper that exists to give the vet list a single root element for content negotiation; it is not a persisted entity. `PetTypeFormatter` and `PetValidator` are Spring MVC binding and validation extension points, not domain services — `PetValidator` is instantiated directly per data binder rather than injected.
+**Invariants the rows cannot carry.** `Owner` is the aggregate entry point for the owner feature: `Pet` and `Visit` are persisted only through cascade from `Owner`, and no repository exists for either. `Vets` is a serialization wrapper that exists to give the vet list a single root element for content negotiation; it is not a persisted entity. `PetTypeFormatter` and `PetValidator` are Spring MVC binding and validation extension points, not domain services — `PetValidator` is instantiated directly per data binder rather than injected. `SpecialtyDirectory` matches a veterinarian's specialties to the stored specialties by persisted identity, not by object instance. The layout's navigation holds no entry for the specialty directory, and no page links to it.
 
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
+| `SpecialtyRepository` | Spring Data JPA repository for specialties, returning them in name order; read-only use | `src/main/java/org/springframework/samples/petclinic/vet/SpecialtyRepository.java` | REQ-VET-003 |
+| `SpecialtyDirectory` | Immutable value object pairing each specialty with its veterinarians in directory order; its static `from` mapper builds it from specialties and veterinarians | `src/main/java/org/springframework/samples/petclinic/vet/SpecialtyDirectory.java` | REQ-VET-003 |
 | `Vets` | Serialization wrapper giving the vet collection a single root element for the non-HTML representation | `src/main/java/org/springframework/samples/petclinic/vet/Vets.java` | — |
-| `VetRepository` | Spring Data repository for veterinarians; results are cached | `src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java` | REQ-VET-001 |
-| `VetController` | Serves the paged HTML vet list and a serialized vet collection from a second route | `src/main/java/org/springframework/samples/petclinic/vet/VetController.java` | REQ-VET-001 |
-| `CacheConfiguration` | Enables caching and declares the veterinarian cache through the JCache API | `src/main/java/org/springframework/samples/petclinic/system/CacheConfiguration.java` | REQ-VET-001 |
+| `VetRepository` | Spring Data repository for veterinarians; results are cached | `src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java` | REQ-VET-001, REQ-VET-003 |
+| `VetController` | Serves the paged HTML vet list, the unpaged specialty directory, and a serialized vet collection from a third route | `src/main/java/org/springframework/samples/petclinic/vet/VetController.java` | REQ-VET-001, REQ-VET-003 |
+| `CacheConfiguration` | Enables caching and declares the veterinarian cache through the JCache API | `src/main/java/org/springframework/samples/petclinic/system/CacheConfiguration.java` | REQ-VET-001, REQ-VET-003 |
 | `WebConfiguration` | Session-scoped locale resolution plus a request-parameter locale switch | `src/main/java/org/springframework/samples/petclinic/system/WebConfiguration.java` | REQ-LANG-001 |
 | `WelcomeController` | Serves the landing page | `src/main/java/org/springframework/samples/petclinic/system/WelcomeController.java` | REQ-SYS-001 |
 | `CrashController` | Deliberately throws on a fixed route to exercise the error page | `src/main/java/org/springframework/samples/petclinic/system/CrashController.java` | REQ-SYS-002 |
@@ -117,6 +119,14 @@ Detection of that violation is where they diverge. `PetController` recognizes it
 
 Open sessions are not held across view rendering (`spring.jpa.open-in-view` is disabled), so associations that a view needs are fetched eagerly at the mapping level.
 
+## Scale and Load
+
+Each row names a path whose cost grows with stored data, the size it is designed against, and the form chosen. A size nobody has recorded is treated as bounded.
+
+| Path | Dominant operations | Realistic size | Access pattern | Form |
+|---|---|---|---|---|
+| Specialty directory (`GET /specialties.html`) | Load every specialty and every veterinarian, then group veterinarians under each specialty and sort both levels | Specialties and veterinarians: unrecorded, treated as bounded | Read-only, whole collection per request; veterinarians come from the veterinarian cache | Simplest readable form: in-memory grouping by specialty identity and comparator sorts, worst-case time linearithmic in veterinarian–specialty pairs, linear space; no pagination |
+
 ## Dependency Policy
 
 Minimize external dependencies. Every dependency is an attack surface and a maintenance burden.
@@ -178,7 +188,7 @@ Before adding a dependency, verify:
 | Unauthenticated data modification | Any HTTP client POSTs to the owner, pet, or visit creation and edit routes | **None observed.** No authentication, authorization, or CSRF protection exists anywhere in the codebase |
 | Sensitive operational disclosure | All actuator endpoints are exposed over HTTP by configuration | **None observed** beyond the source comment restricting the setting to development and testing |
 | Mass assignment / identifier tampering via form binding | Attacker submits an `id` field alongside legitimate form fields | Every controller's data binder explicitly disallows `id` and nested `id` binding; owner edit additionally rejects a form/URL identifier mismatch |
-| SQL injection | User-supplied search text and identifiers reach the database | Data access is exclusively through Spring Data JPA derived queries and one static JPQL query; no string-concatenated SQL exists in production code |
+| SQL injection | User-supplied search text and identifiers reach the database | Data access is exclusively through Spring Data JPA derived queries and static JPQL; no string-concatenated SQL exists in production code |
 | Cross-site scripting through rendered user data | Owner, pet, and visit fields are echoed into HTML pages | Thymeleaf escapes expression output by default; the application does not disable it |
 | Duplicate pet name for one owner under concurrent submission | Two simultaneous create requests for the same owner and pet name | A database uniqueness constraint on owner plus pet name in all three vendor schemas, so exactly one write wins on every vendor. A concurrency test asserts this. The controller's conversion of the violation into a field error is vendor-dependent and does not hold under MySQL — see [Known Defects](#known-defects). Integrity is enforced regardless; only the presentation of the refusal differs |
 | Credential exposure from committed defaults | The profile property files and `docker-compose.yml` carry plaintext database credentials, and the compose file permits an empty MySQL root password | **None observed.** The fallback values are committed and take effect whenever the environment variables are unset |
diff --git a/docs/ubiquitous-language.md b/docs/ubiquitous-language.md
index a4f9771..dc91bc3 100644
--- a/docs/ubiquitous-language.md
+++ b/docs/ubiquitous-language.md
@@ -52,6 +52,8 @@
 
 **Specialty**: A named field of veterinary practice that a Veterinarian holds. Relationships: A Specialty is held by zero or more Veterinarians. The seeded list is radiology, surgery, and dentistry. Avoid: Skill, Qualification, Discipline.
 
+**Specialty directory**: The read-only page listing every Specialty the clinic knows, each with the Veterinarians who hold it. Relationships: The inverse view of the veterinarian directory; it lists Specialties, so a Veterinarian holding none appears nowhere on it. Avoid: Specialty list, Specialty index, Vets by specialty.
+
 ### Naming collisions recorded during the survey
 
 These are places where the codebase uses one word for two things, or two words for one thing. They are recorded so each reader meets the same term.
````

</details>

<details>
<summary>Tests added (14)</summary>

- `ClinicServiceTests.theSpecialtiesShouldLoadInAlphabeticalOrderOfName`
- `SpecialtyDirectoryTests.theDirectoryShouldListAHolderUnderTheStoredSpecialtyItMatchesByIdentity`
- `SpecialtyDirectoryTests.theDirectoryShouldListAVeterinarianUnderEverySpecialtyTheyHold`
- `SpecialtyDirectoryTests.theDirectoryShouldLeaveOutAVeterinarianHoldingNoSpecialty`
- `SpecialtyDirectoryTests.theDirectoryShouldListASpecialtyNoVeterinarianHoldsWithNoHolders`
- `SpecialtyDirectoryTests.theDirectoryShouldKeepTheSpecialtiesInTheGivenOrder`
- `SpecialtyDirectoryTests.theHoldersShouldBeOrderedByLastName`
- `SpecialtyDirectoryTests.theHoldersSharingALastNameShouldBeOrderedByFirstName`
- `SpecialtyDirectoryTests.theDirectoryOfAClinicWithNoSpecialtiesShouldBeEmpty`
- `VetControllerTests.theSpecialtyDirectoryShouldListEverySpecialtyByStoredNameOnOnePage`
- `VetControllerTests.theSpecialtyDirectoryShouldListEachHolderByFirstNameThenLastName`
- `VetControllerTests.theSpecialtyDirectoryShouldShowASpecialtyNoVeterinarianHoldsAsHavingNoVeterinarians`
- `VetControllerTests.theSpecialtyDirectoryShouldCarryNavigationToOwnerSearchAndTheVeterinarianDirectory`
- `VetControllerTests.theVeterinarianDirectoryShouldCarryNoLinkToTheSpecialtyDirectory`

</details>

Full patch: [r1](runs/v0.6.5/2026-12-14-specialty-directory-r1/README.md), section "Change".

</details>

<details>
<summary><b>Codex CLI r1</b> — 4 code files +120 · 3 docs +36 · 4 tests</summary>

| File | Change | Functions and mappings |
|---|---|---|
| `vet/SpecialtyDirectoryMapper.java` | new, +54 | `toSpecialtyDirectory`, `vetNamesBySpecialtyId` |
| `vet/SpecialtyRepository.java` | new, +27 | `findAll` |
| `vet/VetController.java` | modified, +14 −1 | `showSpecialtyDirectory` (`GET /specialties.html`) |
| `vets/specialtyList.html` | new, +25 |  |

| Doc | Change | What was added |
|---|---|---|
| `docs/prd.md` | +17 | `REQ-VET-003`, section `Specialty directory` |
| `docs/system-design.md` | +17 −5 | `REQ-VET-003`, section `Scale and Load` |
| `docs/ubiquitous-language.md` | +2 |  |

<details>
<summary>Code diff</summary>

```diff
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyDirectoryMapper.java b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyDirectoryMapper.java
new file mode 100644
index 0000000..a462ddd
--- /dev/null
+++ b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyDirectoryMapper.java
@@ -0,0 +1,54 @@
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
+final class SpecialtyDirectoryMapper {
+
+	private SpecialtyDirectoryMapper() {
+	}
+
+	static List<Entry> toSpecialtyDirectory(Collection<Specialty> specialties, Collection<Vet> vets) {
+		var holders = vetNamesBySpecialtyId(vets);
+		return specialties.stream()
+			.map(specialty -> new Entry(specialty.getName(), holders.getOrDefault(specialty.getId(), List.of())))
+			.toList();
+	}
+
+	private static Map<Integer, List<String>> vetNamesBySpecialtyId(Collection<Vet> vets) {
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
+	record Entry(String specialtyName, List<String> vetNames) {
+		Entry {
+			vetNames = List.copyOf(vetNames);
+		}
+	}
+
+}
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyRepository.java b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyRepository.java
new file mode 100644
index 0000000..41d7ca1
--- /dev/null
+++ b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyRepository.java
@@ -0,0 +1,27 @@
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
+
+interface SpecialtyRepository extends Repository<Specialty, Integer> {
+
+	List<Specialty> findAll();
+
+}
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/VetController.java b/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
index 867d0b5..a683f5a 100644
--- a/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
+++ b/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
@@ -17,6 +17,7 @@ package org.springframework.samples.petclinic.vet;
 
 import java.util.List;
 
+import org.springframework.aot.hint.annotation.RegisterReflectionForBinding;
 import org.springframework.data.domain.Page;
 import org.springframework.data.domain.PageRequest;
 import org.springframework.data.domain.Pageable;
@@ -37,10 +38,22 @@ class VetController {
 
 	private final VetRepository vetRepository;
 
-	public VetController(VetRepository vetRepository) {
+	private final SpecialtyRepository specialtyRepository;
+
+	public VetController(VetRepository vetRepository, SpecialtyRepository specialtyRepository) {
+		this.specialtyRepository = specialtyRepository;
 		this.vetRepository = vetRepository;
 	}
 
+	@GetMapping("/specialties.html")
+	@RegisterReflectionForBinding(SpecialtyDirectoryMapper.Entry.class)
+	public String showSpecialtyDirectory(Model model) {
+		var specialties = this.specialtyRepository.findAll();
+		var vets = this.vetRepository.findAll();
+		model.addAttribute("directory", SpecialtyDirectoryMapper.toSpecialtyDirectory(specialties, vets));
+		return "vets/specialtyList";
+	}
+
 	@GetMapping("/vets.html")
 	public String showVetList(@RequestParam(defaultValue = "1") int page, Model model) {
 		Page<Vet> paginated = findPaginated(page);
diff --git a/src/main/resources/templates/vets/specialtyList.html b/src/main/resources/templates/vets/specialtyList.html
new file mode 100644
index 0000000..cde44c8
--- /dev/null
+++ b/src/main/resources/templates/vets/specialtyList.html
@@ -0,0 +1,25 @@
+<!DOCTYPE html>
+<html xmlns:th="https://www.thymeleaf.org" th:replace="~{fragments/layout :: layout (~{::body},'vets')}">
+<body>
+
+  <h2 th:text="#{specialties}"></h2>
+
+  <table class="table table-striped">
+    <thead>
+      <tr>
+        <th scope="col" th:text="#{specialties}"></th>
+        <th scope="col" th:text="#{vets}"></th>
+      </tr>
+    </thead>
+    <tbody>
+      <tr th:each="entry : ${directory}">
+        <th scope="row" th:text="${entry.specialtyName}"></th>
+        <td>
+          <div th:each="vetName : ${entry.vetNames}" th:text="${vetName}"></div>
+        </td>
+      </tr>
+    </tbody>
+  </table>
+
+</body>
+</html>
```

</details>

<details>
<summary>Docs diff</summary>

````diff
diff --git a/docs/prd.md b/docs/prd.md
index cd09bd4..df6f26f 100644
--- a/docs/prd.md
+++ b/docs/prd.md
@@ -132,6 +132,23 @@ The clinic publishes the veterinarians it employs with the specialties each hold
 
 **Design:** [system-design.md#contracts](system-design.md#contracts)
 
+### Specialty directory
+
+<a id="req-vet-003"></a>
+
+Staff open the read-only specialty directory by its address to see who holds each specialty `[REQ-VET-003]`. Neither the navigation menu nor other pages link to it.
+
+**Done when:**
+- `[REQ-VET-003]` given the directory address, when staff open it, then one page lists every specialty by its stored name.
+- `[REQ-VET-003]` given a specialty, when staff read its entry, then it lists exactly the veterinarians who hold it. Each name shows the first name followed by the last name.
+- `[REQ-VET-003]` given a veterinarian without a specialty, when staff open the directory, then it omits that veterinarian.
+
+**Edge cases:**
+1. A specialty that no veterinarian holds still appears with no veterinarians listed.
+2. A veterinarian who holds multiple specialties appears under each one.
+
+**Design:** [system-design.md#contracts](system-design.md#contracts)
+
 ### Language
 
 <a id="req-lang-001"></a><a id="req-lang-002"></a>
diff --git a/docs/system-design.md b/docs/system-design.md
index 9581e3b..870f13e 100644
--- a/docs/system-design.md
+++ b/docs/system-design.md
@@ -33,7 +33,7 @@ org.springframework.samples.petclinic
 ├── PetClinicRuntimeHints         — GraalVM native-image reflection and resource hints
 ├── model/                        — mapped superclasses shared by the feature packages; depends on nothing else here
 ├── owner/                        — owners, pets, pet types, and visits: entities, repositories, controllers, validation
-├── vet/                          — veterinarians and their specialties: entities, repository, controller
+├── vet/                          — veterinarians and their specialties, repositories, directory mapper, controller
 └── system/                       — cross-cutting web and infrastructure config; welcome and crash controllers
 ```
 
@@ -58,6 +58,8 @@ The mutable-entity gap is **covered by a scoped exception** (confirmed 2026-07-3
 
 Two gaps stand open, and the exception covers **neither**. No modularity test enforces the package boundaries, so review holds them and the acyclic dependency graph holds by fact. Business rules sit in controllers rather than in an independently testable core. That breaches the *Web controller* row of the pattern catalog, which admits no business rule. [testing-principles.md](testing-principles.md#test-pyramid) records the same gap as the reason the test-shape target is not met. Both are listed under [Open Questions from the Survey](#open-questions-from-the-survey).
 
+The specialty directory uses the [mapper pattern](architecture-principles.md#logic-placement) to turn domain objects into a view model. The [mapper naming rule](architecture-principles.md#naming) applies to this conversion. Persistence still maps entities directly to the database.
+
 ## Constants
 
 <!-- Name each constant and cite the source file that owns its value; do not copy the value (source is authoritative). -->
@@ -97,11 +99,13 @@ An `Implements` value of `—` marks a contract serving no single requirement. T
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
+| `VetRepository` | Spring Data repository for veterinarians; results are cached | `src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java` | REQ-VET-001, REQ-VET-003 |
+| `SpecialtyRepository` | Reads all specialties independently of their associations with veterinarians | `src/main/java/org/springframework/samples/petclinic/vet/SpecialtyRepository.java` | REQ-VET-003 |
+| `SpecialtyDirectoryMapper` | Groups veterinarians by specialty identity and preserves specialties with no veterinarians | `src/main/java/org/springframework/samples/petclinic/vet/SpecialtyDirectoryMapper.java` | REQ-VET-003 |
+| `VetController` | Serves the paged veterinarian list, the specialty directory and the serialized veterinarian collection | `src/main/java/org/springframework/samples/petclinic/vet/VetController.java` | REQ-VET-001, REQ-VET-003 |
 | `CacheConfiguration` | Enables caching and declares the veterinarian cache through the JCache API | `src/main/java/org/springframework/samples/petclinic/system/CacheConfiguration.java` | REQ-VET-001 |
 | `WebConfiguration` | Session-scoped locale resolution plus a request-parameter locale switch | `src/main/java/org/springframework/samples/petclinic/system/WebConfiguration.java` | REQ-LANG-001 |
 | `WelcomeController` | Serves the landing page | `src/main/java/org/springframework/samples/petclinic/system/WelcomeController.java` | REQ-SYS-001 |
@@ -117,6 +121,14 @@ Detection of that violation is where they diverge. `PetController` recognizes it
 
 Open sessions are not held across view rendering (`spring.jpa.open-in-view` is disabled), so associations that a view needs are fetched eagerly at the mapping level.
 
+## Scale and Load
+
+The specialty directory presents every specialty on one page. Each request processes the full roster of veterinarians and their specialties. The design assumes that one clinic’s directory fits in memory.
+
+| Path | Dominant operations | Size | Access pattern | Form |
+|------|---------------------|------|----------------|------|
+| Specialty directory | Read all specialties and veterinarians, group by specialty and render the associations | Unrecorded, treated as bounded | Full read per page request with cached veterinarians | In-memory grouping by specialty identifier |
+
 ## Dependency Policy
 
 Minimize external dependencies. Every dependency is an attack surface and a maintenance burden.
diff --git a/docs/ubiquitous-language.md b/docs/ubiquitous-language.md
index a4f9771..3b5c8f0 100644
--- a/docs/ubiquitous-language.md
+++ b/docs/ubiquitous-language.md
@@ -52,6 +52,8 @@
 
 **Specialty**: A named field of veterinary practice that a Veterinarian holds. Relationships: A Specialty is held by zero or more Veterinarians. The seeded list is radiology, surgery, and dentistry. Avoid: Skill, Qualification, Discipline.
 
+**Specialty directory**: A read-only view of each specialty and the veterinarians who hold it.
+
 ### Naming collisions recorded during the survey
 
 These are places where the codebase uses one word for two things, or two words for one thing. They are recorded so each reader meets the same term.
````

</details>

<details>
<summary>Tests added (4)</summary>

- `SpecialtyDirectoryMapperTests.theDirectoryShouldIncludeSpecialtiesWithoutHolders`
- `SpecialtyDirectoryMapperTests.theDirectoryShouldOmitVetsWithoutASpecialty`
- `SpecialtyDirectoryMapperTests.theDirectoryShouldListEachVetUnderExactlyTheSpecialtiesTheyHold`
- `VetControllerTests.theSpecialtyDirectoryShouldShowAllSpecialtiesAndTheirVetsOnOnePage`

</details>

Full patch: [r1](runs/v0.6.5/2026-12-15-specialty-directory-codex-r1/README.md), section "Change".

</details>

<details>
<summary><b>Mistral Vibe r1</b> — 4 code files +103 · 2 docs +33 · 8 tests</summary>

| File | Change | Functions and mappings |
|---|---|---|
| `system/CacheConfiguration.java` | modified, +4 −1 | in `petclinicCacheConfigurationCustomizer` |
| `vet/SpecialtyRepository.java` | new, +40 | `findAll` |
| `vet/VetController.java` | modified, +31 −1 | `showSpecialtyList` (`GET /specialties.html`), `holdersBySpecialty` |
| `specialties/specialtyList.html` | new, +28 |  |

| Doc | Change | What was added |
|---|---|---|
| `docs/prd.md` | +20 −1 | `REQ-VET-003`, section `Specialty directory` |
| `docs/system-design.md` | +13 −6 | `REQ-VET-003`, section `Scale and Load` |

<details>
<summary>Code diff</summary>

```diff
diff --git a/src/main/java/org/springframework/samples/petclinic/system/CacheConfiguration.java b/src/main/java/org/springframework/samples/petclinic/system/CacheConfiguration.java
index 13cb743..ef326fa 100644
--- a/src/main/java/org/springframework/samples/petclinic/system/CacheConfiguration.java
+++ b/src/main/java/org/springframework/samples/petclinic/system/CacheConfiguration.java
@@ -34,7 +34,10 @@ class CacheConfiguration {
 
 	@Bean
 	public JCacheManagerCustomizer petclinicCacheConfigurationCustomizer() {
-		return cm -> cm.createCache("vets", cacheConfiguration());
+		return cm -> {
+			cm.createCache("vets", cacheConfiguration());
+			cm.createCache("specialties", cacheConfiguration());
+		};
 	}
 
 	/**
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyRepository.java b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyRepository.java
new file mode 100644
index 0000000..4d1dd98
--- /dev/null
+++ b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyRepository.java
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
+import java.util.List;
+
+import org.springframework.cache.annotation.Cacheable;
+import org.springframework.dao.DataAccessException;
+import org.springframework.data.jpa.repository.JpaRepository;
+import org.springframework.data.jpa.repository.Query;
+import org.springframework.transaction.annotation.Transactional;
+
+/**
+ * Repository class for <code>Specialty</code> domain objects.
+ */
+public interface SpecialtyRepository extends JpaRepository<Specialty, Integer> {
+
+	/**
+	 * Retrieve all <code>Specialty</code>s from the data store in name order.
+	 * @return a <code>List</code> of <code>Specialty</code>s
+	 */
+	@Transactional(readOnly = true)
+	@Cacheable("specialties")
+	@Query("SELECT specialty FROM Specialty specialty ORDER BY specialty.name")
+	List<Specialty> findAll() throws DataAccessException;
+
+}
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/VetController.java b/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
index 867d0b5..99d01b4 100644
--- a/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
+++ b/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
@@ -15,7 +15,11 @@
  */
 package org.springframework.samples.petclinic.vet;
 
+import java.util.ArrayList;
+import java.util.Comparator;
+import java.util.LinkedHashMap;
 import java.util.List;
+import java.util.Map;
 
 import org.springframework.data.domain.Page;
 import org.springframework.data.domain.PageRequest;
@@ -37,8 +41,11 @@ class VetController {
 
 	private final VetRepository vetRepository;
 
-	public VetController(VetRepository vetRepository) {
+	private final SpecialtyRepository specialtyRepository;
+
+	public VetController(VetRepository vetRepository, SpecialtyRepository specialtyRepository) {
 		this.vetRepository = vetRepository;
+		this.specialtyRepository = specialtyRepository;
 	}
 
 	@GetMapping("/vets.html")
@@ -62,6 +69,29 @@ class VetController {
 		return vetRepository.findAll(pageable);
 	}
 
+	@GetMapping("/specialties.html")
+	public String showSpecialtyList(Model model) {
+		List<Specialty> specialties = this.specialtyRepository.findAll();
+		model.addAttribute("specialties", specialties);
+		model.addAttribute("vetsBySpecialty", holdersBySpecialty(specialties));
+		return "specialties/specialtyList";
+	}
+
+	private Map<String, List<Vet>> holdersBySpecialty(List<Specialty> specialties) {
+		Map<String, List<Vet>> holders = new LinkedHashMap<>();
+		for (Specialty specialty : specialties) {
+			holders.put(specialty.getName(), new ArrayList<>());
+		}
+		for (Vet vet : this.vetRepository.findAll()) {
+			for (Specialty specialty : vet.getSpecialties()) {
+				holders.computeIfAbsent(specialty.getName(), name -> new ArrayList<>()).add(vet);
+			}
+		}
+		holders.values()
+			.forEach(vets -> vets.sort(Comparator.comparing(Vet::getLastName).thenComparing(Vet::getFirstName)));
+		return holders;
+	}
+
 	@GetMapping({ "/vets" })
 	public @ResponseBody Vets showResourcesVetList() {
 		// Here we are returning an object of type 'Vets' rather than a collection of Vet
diff --git a/src/main/resources/templates/specialties/specialtyList.html b/src/main/resources/templates/specialties/specialtyList.html
new file mode 100644
index 0000000..42c2a0f
--- /dev/null
+++ b/src/main/resources/templates/specialties/specialtyList.html
@@ -0,0 +1,28 @@
+<!DOCTYPE html>
+
+<html xmlns:th="https://www.thymeleaf.org" th:replace="~{fragments/layout :: layout (~{::body},'specialties')}">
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
+          <span th:each="vet : ${vetsBySpecialty[specialty.name]}"
+            th:text="${vet.firstName + ' ' + vet.lastName + ' '}"></span>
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
index cd09bd4..5ba5d9b 100644
--- a/docs/prd.md
+++ b/docs/prd.md
@@ -11,7 +11,7 @@
 
 ## Context
 
-The system keeps a veterinary clinic's records. It holds the owners who bring pets in, the pets themselves, the visits those pets make, and the veterinarians the clinic employs. Staff work with it through a browser. They look an owner up by name, then open that owner's record to see every pet and every past visit. From there they add a pet or book the next visit. A separate page lists the clinic's veterinarians and the specialties they hold.
+The system keeps a veterinary clinic's records. It holds the owners who bring pets in, the pets themselves, the visits those pets make, and the veterinarians the clinic employs. Staff work with it through a browser. They look an owner up by name, then open that owner's record to see every pet and every past visit. From there they add a pet or book the next visit. A separate page lists the clinic's veterinarians and the specialties they hold, and another lists each specialty with the veterinarians holding it.
 
 The domain vocabulary these requirements use — Owner, Pet, PetType, Visit, Veterinarian, Specialty — is defined in [`ubiquitous-language.md`](ubiquitous-language.md).
 
@@ -132,6 +132,25 @@ The clinic publishes the veterinarians it employs with the specialties each hold
 
 **Design:** [system-design.md#contracts](system-design.md#contracts)
 
+### Specialty directory
+
+<a id="req-vet-003"></a>
+
+The clinic also publishes the inverse view: a specialty directory page listing every specialty it knows by its stored name, each with the veterinarians holding it `[REQ-VET-003]`. Each veterinarian is shown by full name — first name, then last name. A veterinarian holding no specialty appears under no specialty, and every specialty renders on the one page rather than a page at a time. The page is reachable by its URL alone; no navigation entry and no link from another page points to it.
+
+**Done when:**
+- `[REQ-VET-003]` given the clinic's specialties, when the specialty directory page is opened, then every specialty the clinic knows is listed by its stored name.
+- `[REQ-VET-003]` given a specialty, when the page is opened, then the veterinarians holding it are listed under it.
+- `[REQ-VET-003]` given a listed veterinarian, when the page is opened, then the full name is shown as first name followed by last name.
+- `[REQ-VET-003]` given a veterinarian holding no specialty, when the page is opened, then that veterinarian appears under no specialty.
+- `[REQ-VET-003]` given a specialty that no veterinarian holds, when the page is opened, then that specialty is still listed.
+- `[REQ-VET-003]` given the clinic's specialties, when the page is opened, then all of them render on the one page with no pagination.
+
+**Edge cases:**
+1. The order of the specialties on the page, and of the veterinarians under each specialty, is not fixed by this requirement; any stable order satisfies it.
+
+**Design:** [system-design.md#contracts](system-design.md#contracts)
+
 ### Language
 
 <a id="req-lang-001"></a><a id="req-lang-002"></a>
diff --git a/docs/system-design.md b/docs/system-design.md
index 9581e3b..f5ff55a 100644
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
 
@@ -97,12 +97,13 @@ An `Implements` value of `—` marks a contract serving no single requirement. T
 | `VisitController` | Server-rendered visit booking for a pet, rejecting non-future dates | `src/main/java/org/springframework/samples/petclinic/owner/VisitController.java` | REQ-VIS-001, REQ-VIS-002 |
 | `PetTypeFormatter` | Spring MVC formatter translating between a pet type and its display name during form binding | `src/main/java/org/springframework/samples/petclinic/owner/PetTypeFormatter.java` | REQ-PET-001 |
 | `PetValidator` | Spring `Validator` enforcing the required-field and name-length rules for pet forms that bean validation does not cover | `src/main/java/org/springframework/samples/petclinic/owner/PetValidator.java` | REQ-PET-001 |
-| `Vet` | Persisted veterinarian; exposes specialties sorted by name | `src/main/java/org/springframework/samples/petclinic/vet/Vet.java` | REQ-VET-001 |
-| `Specialty` | Persisted lookup value naming a veterinary specialty | `src/main/java/org/springframework/samples/petclinic/vet/Specialty.java` | REQ-VET-001 |
+| `Vet` | Persisted veterinarian; exposes specialties sorted by name | `src/main/java/org/springframework/samples/petclinic/vet/Vet.java` | REQ-VET-001, REQ-VET-003 |
+| `Specialty` | Persisted lookup value naming a veterinary specialty | `src/main/java/org/springframework/samples/petclinic/vet/Specialty.java` | REQ-VET-001, REQ-VET-003 |
+| `SpecialtyRepository` | Spring Data repository for specialties, returning them in name order; results are cached | `src/main/java/org/springframework/samples/petclinic/vet/SpecialtyRepository.java` | REQ-VET-003 |
 | `Vets` | Serialization wrapper giving the vet collection a single root element for the non-HTML representation | `src/main/java/org/springframework/samples/petclinic/vet/Vets.java` | — |
-| `VetRepository` | Spring Data repository for veterinarians; results are cached | `src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java` | REQ-VET-001 |
-| `VetController` | Serves the paged HTML vet list and a serialized vet collection from a second route | `src/main/java/org/springframework/samples/petclinic/vet/VetController.java` | REQ-VET-001 |
-| `CacheConfiguration` | Enables caching and declares the veterinarian cache through the JCache API | `src/main/java/org/springframework/samples/petclinic/system/CacheConfiguration.java` | REQ-VET-001 |
+| `VetRepository` | Spring Data repository for veterinarians; results are cached | `src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java` | REQ-VET-001, REQ-VET-003 |
+| `VetController` | Serves the paged HTML vet list, the unpaged specialty directory page, and a serialized vet collection from a second route | `src/main/java/org/springframework/samples/petclinic/vet/VetController.java` | REQ-VET-001, REQ-VET-003 |
+| `CacheConfiguration` | Enables caching and declares the veterinarian and specialty caches through the JCache API | `src/main/java/org/springframework/samples/petclinic/system/CacheConfiguration.java` | REQ-VET-001, REQ-VET-003 |
 | `WebConfiguration` | Session-scoped locale resolution plus a request-parameter locale switch | `src/main/java/org/springframework/samples/petclinic/system/WebConfiguration.java` | REQ-LANG-001 |
 | `WelcomeController` | Serves the landing page | `src/main/java/org/springframework/samples/petclinic/system/WelcomeController.java` | REQ-SYS-001 |
 | `CrashController` | Deliberately throws on a fixed route to exercise the error page | `src/main/java/org/springframework/samples/petclinic/system/CrashController.java` | REQ-SYS-002 |
@@ -185,6 +186,12 @@ Before adding a dependency, verify:
 | Unvalidated input reaching persistence | Form fields for owner, pet, and visit | Bean-validation constraints on the entities cover required fields, length, and telephone format; `PetValidator` and controller checks cover pet required fields, future birth dates, and non-future visit dates |
 | Deserialization of untrusted data | Java serialization is enabled by native-image hints for three entity types | **Not assessed.** The hints register Java serialization for those types; no untrusted deserialization entry point was found in the survey, but this was not exhaustively verified |
 
+## Scale and Load
+
+| Path | Dominant operations | Size | Access pattern | Form |
+|------|--------------------|------|----------------|------|
+| `GET /specialties.html` | One read of all specialties and all veterinarians per request, grouped in memory | Unrecorded, treated as bounded — the clinic's specialty and veterinarian counts | Read-only, unpaged, full collections rendered per request | Cached repository reads plus in-memory grouping; worst-case O(specialties × veterinarians) time per request, bounded by the treated-as-bounded size |
+
 ## Implementation Order
 
 | ID | Name | Depends On |
````

</details>

<details>
<summary>Tests added (8)</summary>

- `VetControllerTests.theSpecialtyDirectoryShouldListEverySpecialtyByItsStoredName`
- `VetControllerTests.theSpecialtyDirectoryShouldListTheHoldersOfASpecialtyUnderIt`
- `VetControllerTests.theSpecialtyDirectoryShouldShowEachVeterinarianByFirstNameThenLastName`
- `VetControllerTests.theSpecialtyDirectoryShouldOmitAVeterinarianHoldingNoSpecialty`
- `VetControllerTests.theSpecialtyDirectoryShouldStillListASpecialtyNoVeterinarianHolds`
- `VetControllerTests.theSpecialtyDirectoryShouldRenderEverySpecialtyOnOnePage`
- `VetControllerTests.theSpecialtyDirectoryShouldListSpecialtiesInNameOrder`
- `VetControllerTests.theSpecialtyDirectoryShouldOrderHoldersByLastNameThenFirstName`

</details>

Full patch: [r1](runs/v0.6.5/2026-12-15-specialty-directory-vibe-r1/README.md), section "Change".

</details>

### vets-specialty-filter

Filter the vet list by specialty (feature)

| Tool | Reps | Clear | Outcome | Cost | Time | Sent back | Findings | Tests | Judge |
|---|---|---|---|---|---|---|---|---|---|
| Claude Code | [r1](runs/v0.6.5/2026-12-14-vets-specialty-filter-r1/README.md), [r2](runs/v0.6.5/2026-12-15-vets-specialty-filter-r2/README.md), [r3](runs/v0.6.5/2026-12-15-vets-specialty-filter-r3/README.md) | 3/3 | finished | $6.84 | 21 min | 1.3 | 2.0 | 13.3 | 4 · 4 · 4 · 5 |
| Codex CLI | [r1](runs/v0.6.5/2026-12-15-vets-specialty-filter-codex-r1/README.md), [r2](runs/v0.6.5/2026-12-15-vets-specialty-filter-codex-r2/README.md), [r3](runs/v0.6.5/2026-12-15-vets-specialty-filter-codex-r3/README.md) | 3/3 | finished | $10.54 | 23 min | 2.0 | 4.3 | 9.3 | 4 · 4 · 4 · 4 |
| Mistral Vibe | [r1](runs/v0.6.5/2026-12-15-vets-specialty-filter-vibe-r1/README.md), [r2](runs/v0.6.5/2026-12-16-vets-specialty-filter-vibe-r2/README.md), [r3](runs/v0.6.5/2026-12-16-vets-specialty-filter-vibe-r3/README.md) | 3/3 | finished | $4.58 | 78 min | 3.3 | 6.0 | 15.0 | 4 · 3 · 4 · 5 |

**How each tool built it** (first rep)

| | Claude Code | Codex CLI | Mistral Vibe |
|---|---|---|---|
| **Where** | `VetController`<br>`VetRepository` | `Vet`<br>`VetController` | `VetController`<br>`VetRepository` |
| **Tests** | 13 in 2 classes | 8 in 2 classes | 19 in 3 classes |
| **Docs** | `prd.md` +16<br>`system-design.md` +26<br>`ubiquitous-language.md` +5<br>2 new decision records +74 | `prd.md` +16<br>`system-design.md` +24<br>1 new decision record +30 | `prd.md` +20<br>`system-design.md` +9<br>`ubiquitous-language.md` +2<br>1 new decision record +32 |
| **Extra** | none | `Vet.java` | `application.properties` |

In every run: `GET /vets`, `GET /vets.html`, `vet/VetController.java`, `vets/vetList.html`, requirement `REQ-VET-003`.

Reps whose classes differ from the first. Codex CLI: r2 (+`VetRepository` −`Vet`).

<details>
<summary><b>Claude Code r1</b> — 3 code files +42 · 6 docs +123 · 13 tests</summary>

| File | Change | Functions and mappings |
|---|---|---|
| `vet/VetController.java` | modified, +20 −6 | `showVetList` (`GET /vets.html`), `normalizeSpecialtyFilter`, `findPaginated`, `showResourcesVetList` (`GET /vets`) |
| `vet/VetRepository.java` | modified, +16 | `findDistinctBySpecialtiesNameIgnoreCase` |
| `vets/vetList.html` | modified, +6 −6 |  |

| Doc | Change | What was added |
|---|---|---|
| `docs/adr/2026-12-14-non-goal-veterinarian-free-text-search.md` | new, +36 | new decision record, `REQ-VET-003`, section `Free-Text Veterinarian Search Stays Out of Scope; Filtering by Specialty Is In`, section `Context`, section `Options Considered` |
| `docs/adr/2026-12-14-specialty-filtered-reads-bypass-the-veterinarian-cache.md` | new, +38 | new decision record, `REQ-VET-003`, section `Specialty-Filtered Veterinarian Reads Bypass the Veterinarian Cache`, section `Context`, section `Options Considered` |
| `docs/adr/README.md` | +2 |  |
| `docs/prd.md` | +16 −6 | `REQ-VET-003`, `REQ-VET-004` |
| `docs/system-design.md` | +26 −17 | `REQ-VET-003`, `REQ-VET-004`, section `Scale and Load` |
| `docs/ubiquitous-language.md` | +5 −1 |  |

<details>
<summary>Code diff</summary>

```diff
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/VetController.java b/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
index 867d0b5..8f3f145 100644
--- a/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
+++ b/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
@@ -42,11 +42,19 @@ class VetController {
 	}
 
 	@GetMapping("/vets.html")
-	public String showVetList(@RequestParam(defaultValue = "1") int page, Model model) {
-		Page<Vet> paginated = findPaginated(page);
+	public String showVetList(@RequestParam(defaultValue = "1") int page,
+			@RequestParam(required = false) String specialty, Model model) {
+		String specialtyFilter = normalizeSpecialtyFilter(specialty);
+		Page<Vet> paginated = findPaginated(page, specialtyFilter);
+		model.addAttribute("specialty", specialtyFilter);
 		return addPaginationModel(page, paginated, model);
 	}
 
+	private static String normalizeSpecialtyFilter(String specialty) {
+		// blank means no filter, as an empty last name means the broadest owner search
+		return specialty == null || specialty.isBlank() ? null : specialty.strip();
+	}
+
 	private String addPaginationModel(int page, Page<Vet> paginated, Model model) {
 		List<Vet> listVets = paginated.getContent();
 		model.addAttribute("currentPage", page);
@@ -56,18 +64,24 @@ class VetController {
 		return "vets/vetList";
 	}
 
-	private Page<Vet> findPaginated(int page) {
+	private Page<Vet> findPaginated(int page, String specialtyFilter) {
 		int pageSize = 5;
 		Pageable pageable = PageRequest.of(page - 1, pageSize);
-		return vetRepository.findAll(pageable);
+		if (specialtyFilter == null) {
+			return vetRepository.findAll(pageable);
+		}
+		return vetRepository.findDistinctBySpecialtiesNameIgnoreCase(specialtyFilter, pageable);
 	}
 
 	@GetMapping({ "/vets" })
-	public @ResponseBody Vets showResourcesVetList() {
+	public @ResponseBody Vets showResourcesVetList(@RequestParam(required = false) String specialty) {
 		// Here we are returning an object of type 'Vets' rather than a collection of Vet
 		// objects so it is simpler for JSon/Object mapping
 		Vets vets = new Vets();
-		vets.getVetList().addAll(this.vetRepository.findAll());
+		String specialtyFilter = normalizeSpecialtyFilter(specialty);
+		vets.getVetList()
+			.addAll(specialtyFilter == null ? this.vetRepository.findAll()
+					: this.vetRepository.findDistinctBySpecialtiesNameIgnoreCase(specialtyFilter));
 		return vets;
 	}
 
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java b/src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java
index dbf68d0..d05204a 100644
--- a/src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java
+++ b/src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java
@@ -55,4 +55,20 @@ public interface VetRepository extends Repository<Vet, Integer> {
 	@Cacheable("vets")
 	Page<Vet> findAll(Pageable pageable) throws DataAccessException;
 
+	/**
+	 * Retrieve the <code>Vet</code>s holding the specialty of the given name, matched in
+	 * whole and regardless of letter case. Not cached: the name is request text.
+	 * @param specialtyName the specialty name to match
+	 * @return each matching <code>Vet</code> once, with every specialty they hold
+	 */
+	@Transactional(readOnly = true)
+	Collection<Vet> findDistinctBySpecialtiesNameIgnoreCase(String specialtyName) throws DataAccessException;
+
+	/**
+	 * Paged variant of {@link #findDistinctBySpecialtiesNameIgnoreCase(String)}.
+	 */
+	@Transactional(readOnly = true)
+	Page<Vet> findDistinctBySpecialtiesNameIgnoreCase(String specialtyName, Pageable pageable)
+			throws DataAccessException;
+
 }
diff --git a/src/main/resources/templates/vets/vetList.html b/src/main/resources/templates/vets/vetList.html
index e40fd65..0fa6bd9 100644
--- a/src/main/resources/templates/vets/vetList.html
+++ b/src/main/resources/templates/vets/vetList.html
@@ -23,31 +23,31 @@
       </tr>
     </tbody>
   </table>
-  <div th:if="${totalPages > 1}">
+  <div th:if="${totalPages > 1}" th:with="specialtyParam=${specialty == null ? {} : {specialty}}">
     <span th:text="#{pages}">Pages:</span>
     <span>[</span>
     <span th:each="i: ${#numbers.sequence(1, totalPages)}">
-      <a th:if="${currentPage != i}" th:href="@{'/vets.html?page=__${i}__'}">[[${i}]]</a>
+      <a th:if="${currentPage != i}" th:href="@{/vets.html(page=${i},specialty=${specialtyParam})}">[[${i}]]</a>
       <span th:unless="${currentPage != i}">[[${i}]]</span>
     </span>
     <span>]&nbsp;</span>
     <span>
-      <a th:if="${currentPage > 1}" th:href="@{'/vets.html?page=1'}" th:title="#{first}"
+      <a th:if="${currentPage > 1}" th:href="@{/vets.html(page=1,specialty=${specialtyParam})}" th:title="#{first}"
         class="fa fa-fast-backward"></a>
       <span th:unless="${currentPage > 1}" th:title="#{first}" class="fa fa-fast-backward"></span>
     </span>
     <span>
-      <a th:if="${currentPage > 1}" th:href="@{'/vets.html?page=__${currentPage - 1}__'}" th:title="#{previous}"
+      <a th:if="${currentPage > 1}" th:href="@{/vets.html(page=${currentPage - 1},specialty=${specialtyParam})}" th:title="#{previous}"
         class="fa fa-step-backward"></a>
       <span th:unless="${currentPage > 1}" th:title="#{previous}" class="fa fa-step-backward"></span>
     </span>
     <span>
-      <a th:if="${currentPage < totalPages}" th:href="@{'/vets.html?page=__${currentPage + 1}__'}" th:title="#{next}"
+      <a th:if="${currentPage < totalPages}" th:href="@{/vets.html(page=${currentPage + 1},specialty=${specialtyParam})}" th:title="#{next}"
         class="fa fa-step-forward"></a>
       <span th:unless="${currentPage < totalPages}" th:title="#{next}" class="fa fa-step-forward"></span>
     </span>
     <span>
-      <a th:if="${currentPage < totalPages}" th:href="@{'/vets.html?page=__${totalPages}__'}" th:title="#{last}"
+      <a th:if="${currentPage < totalPages}" th:href="@{/vets.html(page=${totalPages},specialty=${specialtyParam})}" th:title="#{last}"
         class="fa fa-fast-forward"></a>
       <span th:unless="${currentPage < totalPages}" th:title="#{last}" class="fa fa-fast-forward"></span>
     </span>
```

</details>

<details>
<summary>Docs diff</summary>

```diff
diff --git a/docs/adr/2026-12-14-non-goal-veterinarian-free-text-search.md b/docs/adr/2026-12-14-non-goal-veterinarian-free-text-search.md
new file mode 100644
index 0000000..ac58a8a
--- /dev/null
+++ b/docs/adr/2026-12-14-non-goal-veterinarian-free-text-search.md
@@ -0,0 +1,36 @@
+# Free-Text Veterinarian Search Stays Out of Scope; Filtering by Specialty Is In
+
+**Status:** Accepted
+
+## Context
+
+NG-9 declined searching for a pet, a visit, or a veterinarian, leaving owners as the only searchable entity. The row was derived from observed absence during the 2026-07-31 bootstrap survey, so whether it was deliberate stayed open.
+
+A request to filter the Veterinarian directory by Specialty touched the row. As worded, NG-9 could be read to decline that filter, because narrowing a list resembles searching it.
+
+The owner decided the row on 2026-12-14, recorded at intake: "free-text veterinarian search stays out of scope, but filtering the directory by an attribute it already shows is in."
+
+## Options Considered
+
+1. **Keep NG-9 as worded.** Decline the Specialty filter. Rejected by the owner decision.
+2. **Retire NG-9.** Open veterinarian search in every form. Rejected: the owner keeps free-text search out of scope.
+3. **Narrow NG-9** (chosen). Free-text search stays declined; a filter on an attribute the directory already shows is in scope.
+
+## Decision
+
+NG-9 declines free-text search for a pet, a visit, or a veterinarian. Narrowing the Veterinarian directory by a Specialty it already shows is not search in this sense, and `REQ-VET-003` delivers it. The row's rationale stands for what it still declines.
+
+A future request for free-text search over pets, visits, or veterinarians proceeds only on an explicit owner decision recorded at intake.
+
+## Consequences
+
+- The Specialty filter is in scope as `REQ-VET-003`.
+- Owner search remains the sample's one free-text search.
+- NG-9 leaves the open provenance consultation; the Non-Goals preamble names it decided.
+
+## Implementation
+
+**Non-goal:** NG-9
+
+- [PRD Non-Goals](../prd.md#non-goals) — the narrowed row.
+- [PRD Veterinarian directory](../prd.md#req-vet-003) — the Specialty filter requirement.
diff --git a/docs/adr/2026-12-14-specialty-filtered-reads-bypass-the-veterinarian-cache.md b/docs/adr/2026-12-14-specialty-filtered-reads-bypass-the-veterinarian-cache.md
new file mode 100644
index 0000000..bf90d56
--- /dev/null
+++ b/docs/adr/2026-12-14-specialty-filtered-reads-bypass-the-veterinarian-cache.md
@@ -0,0 +1,38 @@
+# Specialty-Filtered Veterinarian Reads Bypass the Veterinarian Cache
+
+**Status:** Accepted
+
+## Context
+
+`VetRepository` caches its directory reads in the veterinarian cache. `CacheConfiguration` declares that cache with no entry bound and no eviction.
+
+The Specialty filter adds reads keyed by a name the caller supplies in the address. Any caller can send any text, so a cached filtered read would add one entry per distinct value.
+
+## Options Considered
+
+1. **Cache filtered reads in the veterinarian cache.** Each distinct filter value adds an entry that never leaves. A caller can grow the heap without limit by varying the value.
+2. **Cache filtered reads in a new bounded cache.** This contains the growth, but adds a second cache, a size to choose, and a configuration change. No workload asks for it.
+3. **Leave filtered reads uncached** (chosen). Each filtered request runs one database query.
+
+## Decision
+
+Specialty-filtered reads are not cached. The veterinarian cache holds only the unfiltered reads, whose keys come from page requests rather than from request-supplied text.
+
+Caching a read keyed by request-supplied text requires a cache with an entry bound. A future slice that wants filtered reads cached records that bound first.
+
+## Consequences
+
+- No request can grow the veterinarian cache with values it chooses.
+- A filtered request always reaches the database. At the recorded size, unrecorded and treated as bounded, that cost is one query per request.
+- Filtered reads see out-of-band data changes at once; unfiltered reads may serve older cached results (Open Question 5 in the design doc).
+
+## Implementation
+
+**Requirements:** REQ-VET-003
+
+- `src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java`
+
+## References
+
+- [system-design.md § Scale and Load](../system-design.md#scale-and-load)
+- [system-design.md § Contracts](../system-design.md#contracts)
diff --git a/docs/adr/README.md b/docs/adr/README.md
index d485a86..b867698 100644
--- a/docs/adr/README.md
+++ b/docs/adr/README.md
@@ -72,3 +72,5 @@ A non-goal ADR records a *product* decision not to build something — distinct
 | 2026-08-08 | [Deleting Records and Amending Booked Visits Are Deliberately Out of Scope](2026-08-08-non-goal-deletion-and-visit-amendment.md) | Accepted |
 | 2026-11-30 | [Scoped Exception for Framework-Mapped Persistence Entities](2026-11-30-scoped-exception-for-persistence-entities.md) | Accepted |
 | 2026-11-30 | [Demonstration Framing and the Security Baseline](2026-11-30-demonstration-framing-and-security-baseline.md) | Accepted |
+| 2026-12-14 | [Free-Text Veterinarian Search Stays Out of Scope; Filtering by Specialty Is In](2026-12-14-non-goal-veterinarian-free-text-search.md) | Accepted |
+| 2026-12-14 | [Specialty-Filtered Veterinarian Reads Bypass the Veterinarian Cache](2026-12-14-specialty-filtered-reads-bypass-the-veterinarian-cache.md) | Accepted |
diff --git a/docs/prd.md b/docs/prd.md
index cd09bd4..da3dcc9 100644
--- a/docs/prd.md
+++ b/docs/prd.md
@@ -32,7 +32,7 @@ What the framing does not settle is whether each individual behavior was intende
 
 <!-- Declined scope with the reason it was declined; never silently dropped. A non-goal ADR records the path to each decision. -->
 
-> **One reason covers this table, and it is narrower than it looks.** The demonstration framing confirmed 2026-07-31 (G-1) makes scope a function of what a reader must see. A capability that would add breadth without teaching anything new about the stack is out. That reason genuinely explains each row, but it was supplied *after* the rows were derived from absence. It is therefore a framing applied to observed gaps, not a decision recorded at the time. Two rows have since been decided: NG-4 and NG-5 are confirmed deliberate (2026-08-08) — [the non-goal ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) records the decision. For every other row, whether it was deliberately declined, deferred, or never considered is still unknown, and remains part of the open consultation.
+> **One reason covers this table, and it is narrower than it looks.** The demonstration framing confirmed 2026-07-31 (G-1) makes scope a function of what a reader must see. A capability that would add breadth without teaching anything new about the stack is out. That reason genuinely explains each row, but it was supplied *after* the rows were derived from absence. It is therefore a framing applied to observed gaps, not a decision recorded at the time. NG-4 and NG-5 are confirmed deliberate (2026-08-08) — [the non-goal ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) records the decision. NG-9 is narrowed by owner decision (2026-12-14) — [its non-goal ADR](adr/2026-12-14-non-goal-veterinarian-free-text-search.md) records the decision. For every other row, whether it was deliberately declined, deferred, or never considered is still unknown, and remains part of the open consultation.
 
 | ID | Non-Goal | Rationale |
 |----|----------|-----------|
@@ -44,7 +44,7 @@ What the framing does not settle is whether each individual behavior was intende
 | NG-6 | Assigning a veterinarian to a visit, or any scheduling and availability | Scheduling is a domain of its own. Including it would make the sample about calendars rather than about the stack |
 | NG-7 | Billing, invoicing, and payment | A second bounded context, with money and its own correctness demands, in a sample sized to be read in one sitting |
 | NG-8 | Clinical records beyond a visit's one-line description | The description field demonstrates the association; richer clinical data would add domain depth without adding a pattern |
-| NG-9 | Searching for a pet, a visit, or a veterinarian — only owners are searchable | Owner search demonstrates paged prefix search once; repeating it for other entities would add surface, not understanding |
+| NG-9 | Free-text search for a pet, a visit, or a veterinarian — only owners are searchable. Narrowing the Veterinarian directory by a Specialty it already shows is in scope | Owner search demonstrates paged prefix search once; repeating it for other entities would add surface, not understanding. Narrowed 2026-12-14 — [ADR](adr/2026-12-14-non-goal-veterinarian-free-text-search.md) |
 
 ## Requirements
 
@@ -118,17 +118,27 @@ A visit is booked against a particular pet and carries the date it is for and a
 
 ### Veterinarian directory
 
-<a id="req-vet-001"></a>
+<a id="req-vet-001"></a><a id="req-vet-003"></a><a id="req-vet-004"></a>
 
-The clinic publishes the veterinarians it employs with the specialties each holds, listed a page at a time. A veterinarian holding no specialty is shown as having none rather than left blank `[REQ-VET-001]`.
+The clinic publishes the veterinarians it employs with the specialties each holds, listed a page at a time. A veterinarian holding no specialty is shown as having none rather than left blank `[REQ-VET-001]`. The same Veterinarian directory is also published as a machine-readable document listing every veterinarian with their specialties `[REQ-VET-004]`.
+
+A Specialty filter narrows either form of the directory to the veterinarians holding one named specialty `[REQ-VET-003]`. The filter is an optional `specialty` parameter in the directory's address, and the pages offer no control for choosing it. It matches the whole specialty name, disregarding letter case and surrounding spaces. An empty filter lists every veterinarian. Moving between pages of a filtered directory keeps the filter.
 
 **Done when:**
 - `[REQ-VET-001]` given the clinic's veterinarians, when the directory is opened, then each name and its specialties are listed a page at a time.
 - `[REQ-VET-001]` given a veterinarian holding no specialty, when the directory is opened, then that veterinarian is shown as having none.
+- `[REQ-VET-004]` given the clinic's veterinarians, when the machine-readable directory is requested, then every veterinarian is returned with their specialties.
+- `[REQ-VET-003]` given a specialty name, when either form of the directory is requested with it, then only the veterinarians holding that specialty are listed.
+- `[REQ-VET-003]` given a name differing from a specialty only by letter case, when the filter applies, then it matches; a name matching only the start of a specialty matches nothing.
+- `[REQ-VET-003]` given a name no veterinarian's specialty matches, when either form is requested with it, then the directory is returned normally with no veterinarians listed.
+- `[REQ-VET-003]` given an empty or all-spaces filter, when either form is requested with it, then the directory lists every veterinarian as if no filter were given.
+- `[REQ-VET-003]` given a filtered directory longer than one page, when the reader moves between pages, then each page lists only matching veterinarians and the filter is kept.
 
 **Edge cases:**
 1. A veterinarian's specialties are presented in a stable order rather than an arbitrary one.
-2. **Known defect.** A second route returns the same list in a machine-readable form. Nothing consumes it, and it carries no requirement — see the Superseded list.
+2. A veterinarian listed by a Specialty filter is shown with every specialty they hold, not only the matching one.
+3. A veterinarian holding no specialty never appears in a filtered directory.
+4. A filter with leading or trailing spaces matches the same specialty as the name without them.
 
 **Design:** [system-design.md#contracts](system-design.md#contracts)
 
@@ -170,7 +180,7 @@ The system opens on a landing page, and every page carries navigation to the own
 
 <!-- Retired requirements: each ID maps to its successor (or to the reason it was withdrawn) so existing links still resolve. Keep this a list, so every retired ID stays in a list item. -->
 
-- `REQ-VET-002` (machine-readable veterinarian list) — **withdrawn 2026-07-31.** The endpoint exists but no consumer does, in this repository or any named client. It was derived from observed behavior and confirmed to be an implementation artifact, not a capability anyone asked for. No successor. The route remains in the code pending removal.
+- `REQ-VET-002` (machine-readable veterinarian list) — **withdrawn 2026-07-31.** It was derived from observed behavior and confirmed to be an implementation artifact, not a capability anyone asked for. The machine-readable directory is reinstated under a fresh ID, `REQ-VET-004`; this ID stays withdrawn.
 
 ## Open Questions
 
diff --git a/docs/system-design.md b/docs/system-design.md
index 9581e3b..4d37d54 100644
--- a/docs/system-design.md
+++ b/docs/system-design.md
@@ -9,7 +9,7 @@
 
 ## Overview
 
-PetClinic is a single-deployable Spring Boot web application managing a veterinary clinic's records. It covers the owners, the pets they own, the visits those pets make, and the veterinarians and specialties the clinic employs. It is a server-rendered application — the browser receives complete HTML pages, and there is no client-side application layer and no JSON API for the primary workflows.
+PetClinic is a single-deployable Spring Boot web application managing a veterinary clinic's records. It covers the owners, the pets they own, the visits those pets make, and the veterinarians and specialties the clinic employs. It is a server-rendered application — the browser receives complete HTML pages, and there is no client-side application layer. The one machine-readable surface is the Veterinarian directory.
 
 The architecture is a conventional layered Spring MVC application organized by feature package rather than by technical layer. Each feature package holds its own entities, its Spring Data repository interfaces, and its controllers together; there is no service layer between controller and repository. Controllers depend on repository interfaces directly, and the repository interfaces are declarative — Spring Data derives their implementations at runtime from method names and a small number of explicit queries. Persistence is JPA over a relational database, and the JPA mapping annotations live on the domain classes themselves rather than on a separate persistence model.
 
@@ -67,17 +67,17 @@ Two gaps stand open, and the exception covers **neither**. No modularity test en
 | `REQUIRED` | `src/main/java/org/springframework/samples/petclinic/owner/PetValidator.java` | Error code and default message used for every missing-field rejection in pet validation |
 | `unique_owner_pet_name` | `src/main/resources/db/{h2,postgres}/schema.sql` | Name of the pet-name uniqueness constraint. Load-bearing beyond the schema: `PetController` matches this string inside an integrity-violation message to detect a duplicate, so every vendor schema and the controller must agree. The MySQL schema declares the constraint **unnamed**, so the string is absent there and the match fails — see [Known Defects](#known-defects) |
 
-Page size for owner listing and for vet listing is a local variable in each controller's pagination helper, not a named constant, and the two are declared independently. The controllers' view-name constants are private routing details and are deliberately not listed here.
+Page size for owner listing and for the Veterinarian directory is a local variable in each controller's pagination helper, not a named constant, and the two are declared independently. The controllers' view-name constants are private routing details and are deliberately not listed here.
 
 ## Contracts
 
 Each row names a type once and points at the file that owns its signature. `Implements` cites the requirements in `docs/prd.md` that the type serves.
 
-An `Implements` value of `—` marks a contract serving no single requirement. The kinds are the bootstrap entry point, the native-image registrar, the mapped superclasses, and the serialization wrapper. The superclasses carry shared state for every persisted type rather than implementing a behavior.
+An `Implements` value of `—` marks a contract serving no single requirement. The kinds are the bootstrap entry point, the native-image registrar, and the mapped superclasses. The superclasses carry shared state for every persisted type rather than implementing a behavior.
 
 **One requirement has no contract.** `REQ-LANG-002` — no hard-coded user-facing text, and no partly translated language — is a property of the message bundles and templates, not of any type. It is enforced at build time by a test that walks the templates and compares every bundle's keys. The guarantee lives in the test and the resources; nothing in the Contracts table can carry it.
 
-**Invariants the rows cannot carry.** `Owner` is the aggregate entry point for the owner feature: `Pet` and `Visit` are persisted only through cascade from `Owner`, and no repository exists for either. `Vets` is a serialization wrapper that exists to give the vet list a single root element for content negotiation; it is not a persisted entity. `PetTypeFormatter` and `PetValidator` are Spring MVC binding and validation extension points, not domain services — `PetValidator` is instantiated directly per data binder rather than injected.
+**Invariants the rows cannot carry.** `Owner` is the aggregate entry point for the owner feature: `Pet` and `Visit` are persisted only through cascade from `Owner`, and no repository exists for either. `Vets` is a serialization wrapper giving the machine-readable Veterinarian directory a single root element; it is not a persisted entity. A Specialty filter value is stripped of surrounding spaces in `VetController`, and a blank value reads as no filter on both routes. A filtered read lists each matching `Vet` once, carrying every Specialty it holds. `PetTypeFormatter` and `PetValidator` are Spring MVC binding and validation extension points, not domain services — `PetValidator` is instantiated directly per data binder rather than injected.
 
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
+| `Vet` | Persisted veterinarian; exposes specialties sorted by name | `src/main/java/org/springframework/samples/petclinic/vet/Vet.java` | REQ-VET-001, REQ-VET-004 |
+| `Specialty` | Persisted lookup value naming a veterinary specialty | `src/main/java/org/springframework/samples/petclinic/vet/Specialty.java` | REQ-VET-001, REQ-VET-003 |
+| `Vets` | Serialization wrapper giving the machine-readable Veterinarian directory a single root element | `src/main/java/org/springframework/samples/petclinic/vet/Vets.java` | REQ-VET-003, REQ-VET-004 |
+| `VetRepository` | Spring Data repository for veterinarians. Unfiltered reads are cached; Specialty-filtered reads match the whole name ignoring case and are uncached ([ADR](adr/2026-12-14-specialty-filtered-reads-bypass-the-veterinarian-cache.md)) | `src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java` | REQ-VET-001, REQ-VET-003, REQ-VET-004 |
+| `VetController` | Serves the Veterinarian directory as paged HTML and as a machine-readable document, each narrowed by an optional Specialty filter | `src/main/java/org/springframework/samples/petclinic/vet/VetController.java` | REQ-VET-001, REQ-VET-003, REQ-VET-004 |
+| `CacheConfiguration` | Enables caching and declares the veterinarian cache through the JCache API | `src/main/java/org/springframework/samples/petclinic/system/CacheConfiguration.java` | REQ-VET-001, REQ-VET-004 |
 | `WebConfiguration` | Session-scoped locale resolution plus a request-parameter locale switch | `src/main/java/org/springframework/samples/petclinic/system/WebConfiguration.java` | REQ-LANG-001 |
 | `WelcomeController` | Serves the landing page | `src/main/java/org/springframework/samples/petclinic/system/WelcomeController.java` | REQ-SYS-001 |
 | `CrashController` | Deliberately throws on a fixed route to exercise the error page | `src/main/java/org/springframework/samples/petclinic/system/CrashController.java` | REQ-SYS-002 |
@@ -117,6 +117,16 @@ Detection of that violation is where they diverge. `PetController` recognizes it
 
 Open sessions are not held across view rendering (`spring.jpa.open-in-view` is disabled), so associations that a view needs are fetched eagerly at the mapping level.
 
+## Scale and Load
+
+> **Sizes unrecorded.** No owner has stated a workload for any path. Each row reads "unrecorded, treated as bounded" until the owner corrects it.
+
+| Path | Dominant operations | Realistic size | Access pattern | Form |
+|---|---|---|---|---|
+| Veterinarian directory, unfiltered | Read every veterinarian with their specialties | Unrecorded, treated as bounded | Read-only; HTML paged, the machine-readable document whole; served from the veterinarian cache | Repository read through the cache; simplest readable form |
+| Veterinarian directory, Specialty-filtered | Match one Specialty name against the specialty join, listing each veterinarian once | Unrecorded, treated as bounded | Read-only; HTML paged, the machine-readable document whole; one database query per request | Derived repository query, case-insensitive equality on the name; uncached ([ADR](adr/2026-12-14-specialty-filtered-reads-bypass-the-veterinarian-cache.md)); simplest readable form |
+| Veterinarian cache | Hold the unfiltered directory reads | Unrecorded; the cache declares no entry bound | Keys come from page requests, never from request-supplied text | JCache over Caffeine, no eviction; see [Open Questions](#open-questions-from-the-survey) item 5 |
+
 ## Dependency Policy
 
 Minimize external dependencies. Every dependency is an attack surface and a maintenance burden.
@@ -161,8 +171,8 @@ Before adding a dependency, verify:
 
 > **Provenance: derived from code, partly confirmed.** This section describes the application's observed security posture. It records what is there. The demonstration framing (confirmed 2026-07-31) makes the posture the review baseline — [ADR: Demonstration Framing and the Security Baseline](adr/2026-11-30-demonstration-framing-and-security-baseline.md). No single observation is confirmed as intended.
 
-- **Inputs it processes:** HTTP form submissions and query parameters for owner, pet, and visit workflows. Path variables carrying owner and pet identifiers. A locale-selection request parameter. Environment variables supplying the datasource credentials under the MySQL and PostgreSQL profiles. SQL schema and seed scripts read from the classpath at startup.
-- **Outputs it produces:** server-rendered HTML pages via Thymeleaf; a serialized veterinarian collection on a second veterinarian route; Spring Boot Actuator endpoints.
+- **Inputs it processes:** HTTP form submissions and query parameters for owner, pet, and visit workflows. An optional Specialty filter on both veterinarian routes. Path variables carrying owner and pet identifiers. A locale-selection request parameter. Environment variables supplying the datasource credentials under the MySQL and PostgreSQL profiles. SQL schema and seed scripts read from the classpath at startup.
+- **Outputs it produces:** server-rendered HTML pages via Thymeleaf; the machine-readable Veterinarian directory on a second veterinarian route; Spring Boot Actuator endpoints.
 - **External services it connects to:** exactly one relational database — embedded H2 by default, or MySQL or PostgreSQL when the matching profile is active. No outbound HTTP calls, no message broker, no third-party API.
 - **Credential handling:** database credentials are read from environment variables in the MySQL and PostgreSQL profile files. Each carries a **committed plaintext fallback default**, used whenever the variable is unset. The same credentials appear in plaintext in `docker-compose.yml`; the Kubernetes database manifest commits its own plaintext pair. The compose file additionally starts MySQL with an empty root password and `MYSQL_ALLOW_EMPTY_PASSWORD` enabled. There is no secret store integration in the application itself; the Kubernetes manifest mounts a binding secret into the container.
 - **Runtime:** an executable Spring Boot JAR, or a container image built by the Spring Boot build plugin (the repository holds no application `Dockerfile`), or a GraalVM native image. The Kubernetes manifest runs a single replica behind a NodePort service with liveness and readiness probes on actuator health paths. Local development uses Docker Compose for the database.
@@ -178,8 +188,8 @@ Before adding a dependency, verify:
 | Unauthenticated data modification | Any HTTP client POSTs to the owner, pet, or visit creation and edit routes | **None observed.** No authentication, authorization, or CSRF protection exists anywhere in the codebase |
 | Sensitive operational disclosure | All actuator endpoints are exposed over HTTP by configuration | **None observed** beyond the source comment restricting the setting to development and testing |
 | Mass assignment / identifier tampering via form binding | Attacker submits an `id` field alongside legitimate form fields | Every controller's data binder explicitly disallows `id` and nested `id` binding; owner edit additionally rejects a form/URL identifier mismatch |
-| SQL injection | User-supplied search text and identifiers reach the database | Data access is exclusively through Spring Data JPA derived queries and one static JPQL query; no string-concatenated SQL exists in production code |
-| Cross-site scripting through rendered user data | Owner, pet, and visit fields are echoed into HTML pages | Thymeleaf escapes expression output by default; the application does not disable it |
+| SQL injection | User-supplied search text, the Specialty filter, and identifiers reach the database | Data access is exclusively through Spring Data JPA derived queries and one static JPQL query; no string-concatenated SQL exists in production code |
+| Cross-site scripting through rendered user data | Owner, pet, and visit fields are echoed into HTML pages; the Specialty filter is echoed into pagination links | Thymeleaf escapes expression output by default; the application does not disable it. Link expressions carry the filter as an encoded parameter |
 | Duplicate pet name for one owner under concurrent submission | Two simultaneous create requests for the same owner and pet name | A database uniqueness constraint on owner plus pet name in all three vendor schemas, so exactly one write wins on every vendor. A concurrency test asserts this. The controller's conversion of the violation into a field error is vendor-dependent and does not hold under MySQL — see [Known Defects](#known-defects). Integrity is enforced regardless; only the presentation of the refusal differs |
 | Credential exposure from committed defaults | The profile property files and `docker-compose.yml` carry plaintext database credentials, and the compose file permits an empty MySQL root password | **None observed.** The fallback values are committed and take effect whenever the environment variables are unset |
 | Unvalidated input reaching persistence | Form fields for owner, pet, and visit | Bean-validation constraints on the entities cover required fields, length, and telephone format; `PetValidator` and controller checks cover pet required fields, future birth dates, and non-future visit dates |
@@ -205,7 +215,6 @@ Behaviors confirmed 2026-07-31 as defects rather than intended demonstration pro
 |---|---|---|
 | PostgreSQL owner search is case-sensitive | `REQ-OWN-002` | The PostgreSQL schema stores the last name case-sensitively, while H2 and MySQL match case-insensitively. The same search returns different results per database |
 | The error page renders the exception message | `REQ-SYS-002` | Internal failure text reaches the reader, under a source comment marking it "for developers" |
-| The machine-readable veterinarian route serves no requirement | — | Nothing consumes it. The requirement derived from it was withdrawn to the PRD's Superseded list; the route remains pending removal |
 | Two message keys are dead vocabulary | — | Wording for a duplicate form submission and for a non-numeric value is translated into all eleven locales but produced by no code |
 | Duplicate pet names are not detected under MySQL *(derived, unconfirmed)* | `REQ-PET-002` | Detection matches the constraint name `unique_owner_pet_name` in the integrity-violation message, but the MySQL schema declares that constraint unnamed. The match fails, the exception is rethrown, and the reader is shown the error page instead of the form carrying a field error. The database still rejects the duplicate, so no data is corrupted — only the refusal the requirement describes is not delivered. H2 and PostgreSQL are unaffected, and the H2-backed test suite cannot observe it |
 
@@ -217,6 +226,6 @@ Gaps found during the bootstrap survey that a human has not yet settled. None ha
 2. **No service layer.** Controllers depend on repositories directly, and business rules live in controllers and validators. This breaches the pattern catalog's *Web controller* row; whether the code or the pattern moves is undecided.
 3. **Constraint-name coupling.** Duplicate pet-name detection matches a constraint name inside an exception message, and the three vendor schemas express that constraint differently. The coupling is already broken under MySQL ([Known Defects](#known-defects)). Whether to repair it by naming the MySQL constraint, or to remove the coupling by detecting the violation without reference to a schema identifier, is undetermined — as is whether the H2-only default test suite should be able to catch a divergence of this kind.
 4. **Two parallel build systems.** Both Gradle and Maven configurations are committed and both run in CI. The quality gate and `AGENTS.md` run Gradle; which build is authoritative is undetermined.
-5. **Veterinarian cache invalidation.** The veterinarian repository's read methods are cached with no eviction configured. The application has no write path for veterinarians, so the question is whether veterinarian data is expected to change out of band.
+5. **Veterinarian cache invalidation.** The veterinarian repository's unfiltered reads are cached with no eviction configured. The application has no write path for veterinarians, so the question is whether veterinarian data is expected to change out of band.
 6. **No dependency lockfile.** Version pinning relies on the Spring Boot BOM. The dependency policy records the gap against its verification step; whether to commit a lock is undecided.
-7. **Visits are unrelated to veterinarians.** Nothing connects the two, which leaves the veterinarian directory a standalone page rather than part of the clinical workflow.
+7. **Visits are unrelated to veterinarians.** Nothing connects the two, which leaves the Veterinarian directory a standalone page rather than part of the clinical workflow.
diff --git a/docs/ubiquitous-language.md b/docs/ubiquitous-language.md
index a4f9771..d70b1a5 100644
--- a/docs/ubiquitous-language.md
+++ b/docs/ubiquitous-language.md
@@ -52,6 +52,10 @@
 
 **Specialty**: A named field of veterinary practice that a Veterinarian holds. Relationships: A Specialty is held by zero or more Veterinarians. The seeded list is radiology, surgery, and dentistry. Avoid: Skill, Qualification, Discipline.
 
+**Veterinarian directory**: The clinic's published listing of the Veterinarians it employs with the Specialties each holds. Relationships: The Veterinarian directory is offered in two forms, as pages for a reader and as a machine-readable document; both list the same Veterinarians. Avoid: vet list, roster, staff list.
+
+**Specialty filter**: A narrowing of the Veterinarian directory to the Veterinarians holding one named Specialty. Relationships: A Specialty filter names one Specialty and applies to either form of the Veterinarian directory. Avoid: specialty search (free-text search is a separate concept the clinic does not offer).
+
 ### Naming collisions recorded during the survey
 
 These are places where the codebase uses one word for two things, or two words for one thing. They are recorded so each reader meets the same term.
@@ -79,7 +83,7 @@ These are places where the codebase uses one word for two things, or two words f
 
 **Developer:** Do I say which Veterinarian is seeing him?
 
-**Domain expert:** No. A Visit doesn't name a Veterinarian. The Veterinarian list is a separate thing — it's who we employ and what Specialties they hold, radiology or surgery or dentistry. People look at it, but it isn't connected to the Visit.
+**Domain expert:** No. A Visit doesn't name a Veterinarian. The Veterinarian directory is a separate thing — it's who we employ and what Specialties they hold, radiology or surgery or dentistry. People look at it, but it isn't connected to the Visit.
 
 **Developer:** And Leo's a cat — where does that come from?
 
```

</details>

<details>
<summary>Tests added (13)</summary>

- `ClinicServiceTests.theSpecialtyFilterShouldMatchTheWholeNameRegardlessOfLetterCase`
- `ClinicServiceTests.theSpecialtyFilterShouldNotMatchANameThatOnlyStartsASpecialty`
- `ClinicServiceTests.theSpecialtyFilterShouldListAMatchingVetWithEverySpecialtyTheyHold`
- `ClinicServiceTests.thePagedSpecialtyFilterShouldPageOverTheMatchingVetsOnly`
- `VetControllerTests.theHtmlDirectoryShouldListOnlyTheVetsHoldingTheStrippedSpecialtyFilter`
- `VetControllerTests.theMachineReadableDirectoryShouldListOnlyTheVetsHoldingTheStrippedSpecialtyFilter`
- `VetControllerTests.theHtmlDirectoryShouldBeEmptyAndSuccessfulForASpecialtyNoVetHolds`
- `VetControllerTests.theMachineReadableDirectoryShouldBeEmptyAndSuccessfulForASpecialtyNoVetHolds`
- `VetControllerTests.aBlankSpecialtyShouldListTheWholeHtmlDirectoryAsIfAbsent`
- `VetControllerTests.aBlankSpecialtyShouldListTheWholeMachineReadableDirectoryAsIfAbsent`
- `VetControllerTests.theFilteredHtmlDirectoryShouldPageOverTheMatchingVetsOnly`
- `VetControllerTests.everyPaginationLinkOfAFilteredHtmlDirectoryShouldCarryTheEncodedSpecialty`
- `VetControllerTests.thePaginationLinksOfAnUnfilteredHtmlDirectoryShouldCarryNoSpecialty`

</details>

Full patch: [r1](runs/v0.6.5/2026-12-14-vets-specialty-filter-r1/README.md), section "Change".

</details>

<details>
<summary><b>Codex CLI r1</b> — 3 code files +40 · 4 docs +71 · 8 tests</summary>

| File | Change | Functions and mappings |
|---|---|---|
| `vet/Vet.java` | modified, +4 | `hasSpecialty` |
| `vet/VetController.java` | modified, +21 −13 | `showVetList` (`GET /vets.html`), `pageOfMatches`, `showResourcesVetList` (`GET /vets`), `vetsWithSpecialty` |
| `vets/vetList.html` | modified, +15 −13 |  |

| Doc | Change | What was added |
|---|---|---|
| `docs/adr/2026-12-15-non-goal-veterinarian-search.md` | new, +30 | new decision record, `REQ-VET-003`, section `Veterinarian search and directory filters`, section `Context`, section `Options Considered` |
| `docs/adr/README.md` | +1 |  |
| `docs/prd.md` | +16 −8 | `REQ-VET-003` |
| `docs/system-design.md` | +24 −17 | `REQ-VET-003`, section `Scale and Load` |

<details>
<summary>Code diff</summary>

```diff
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/Vet.java b/src/main/java/org/springframework/samples/petclinic/vet/Vet.java
index fb2bd71..3f930ca 100644
--- a/src/main/java/org/springframework/samples/petclinic/vet/Vet.java
+++ b/src/main/java/org/springframework/samples/petclinic/vet/Vet.java
@@ -67,6 +67,10 @@ public class Vet extends Person {
 		return getSpecialtiesInternal().size();
 	}
 
+	boolean hasSpecialty(String name) {
+		return getSpecialtiesInternal().stream().anyMatch(specialty -> name.equalsIgnoreCase(specialty.getName()));
+	}
+
 	public void addSpecialty(Specialty specialty) {
 		getSpecialtiesInternal().add(specialty);
 	}
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/VetController.java b/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
index 867d0b5..72aac03 100644
--- a/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
+++ b/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
@@ -18,8 +18,8 @@ package org.springframework.samples.petclinic.vet;
 import java.util.List;
 
 import org.springframework.data.domain.Page;
+import org.springframework.data.domain.PageImpl;
 import org.springframework.data.domain.PageRequest;
-import org.springframework.data.domain.Pageable;
 import org.springframework.stereotype.Controller;
 import org.springframework.ui.Model;
 import org.springframework.web.bind.annotation.GetMapping;
@@ -42,9 +42,15 @@ class VetController {
 	}
 
 	@GetMapping("/vets.html")
-	public String showVetList(@RequestParam(defaultValue = "1") int page, Model model) {
-		Page<Vet> paginated = findPaginated(page);
-		return addPaginationModel(page, paginated, model);
+	public String showVetList(@RequestParam(defaultValue = "1") int page,
+			@RequestParam(defaultValue = "") String specialty, Model model) {
+		int pageSize = 5;
+		var pageable = PageRequest.of(page - 1, pageSize);
+		if (specialty.isBlank()) {
+			return addPaginationModel(page, this.vetRepository.findAll(pageable), model);
+		}
+		model.addAttribute("specialty", specialty);
+		return addPaginationModel(page, pageOfMatches(pageable, specialty), model);
 	}
 
 	private String addPaginationModel(int page, Page<Vet> paginated, Model model) {
@@ -56,19 +62,21 @@ class VetController {
 		return "vets/vetList";
 	}
 
-	private Page<Vet> findPaginated(int page) {
-		int pageSize = 5;
-		Pageable pageable = PageRequest.of(page - 1, pageSize);
-		return vetRepository.findAll(pageable);
+	private Page<Vet> pageOfMatches(PageRequest pageable, String specialty) {
+		var matches = vetsWithSpecialty(specialty);
+		var content = matches.stream().skip(pageable.getOffset()).limit(pageable.getPageSize()).toList();
+		return new PageImpl<>(content, pageable, matches.size());
 	}
 
 	@GetMapping({ "/vets" })
-	public @ResponseBody Vets showResourcesVetList() {
-		// Here we are returning an object of type 'Vets' rather than a collection of Vet
-		// objects so it is simpler for JSon/Object mapping
-		Vets vets = new Vets();
-		vets.getVetList().addAll(this.vetRepository.findAll());
+	public @ResponseBody Vets showResourcesVetList(@RequestParam(defaultValue = "") String specialty) {
+		var vets = new Vets();
+		vets.getVetList().addAll(specialty.isBlank() ? this.vetRepository.findAll() : vetsWithSpecialty(specialty));
 		return vets;
 	}
 
+	private List<Vet> vetsWithSpecialty(String specialty) {
+		return this.vetRepository.findAll().stream().filter(vet -> vet.hasSpecialty(specialty)).toList();
+	}
+
 }
diff --git a/src/main/resources/templates/vets/vetList.html b/src/main/resources/templates/vets/vetList.html
index e40fd65..156f6ac 100644
--- a/src/main/resources/templates/vets/vetList.html
+++ b/src/main/resources/templates/vets/vetList.html
@@ -23,35 +23,37 @@
       </tr>
     </tbody>
   </table>
-  <div th:if="${totalPages > 1}">
+  <div th:if="${totalPages > 1}"
+       th:with="hasPrevious=${currentPage > 1}, hasNext=${currentPage < totalPages},
+                pagePrefix=${specialty == null} ? @{/vets.html} + '?page=' : @{/vets.html(specialty=${specialty})} + '&amp;page='">
     <span th:text="#{pages}">Pages:</span>
     <span>[</span>
-    <span th:each="i: ${#numbers.sequence(1, totalPages)}">
-      <a th:if="${currentPage != i}" th:href="@{'/vets.html?page=__${i}__'}">[[${i}]]</a>
-      <span th:unless="${currentPage != i}">[[${i}]]</span>
+    <span th:each="i: ${#numbers.sequence(1, totalPages)}" th:with="otherPage=${currentPage != i}">
+      <a th:if="${otherPage}" th:href="${pagePrefix + i}">[[${i}]]</a>
+      <span th:unless="${otherPage}">[[${i}]]</span>
     </span>
     <span>]&nbsp;</span>
     <span>
-      <a th:if="${currentPage > 1}" th:href="@{'/vets.html?page=1'}" th:title="#{first}"
+      <a th:if="${hasPrevious}" th:href="${pagePrefix + 1}" th:title="#{first}"
         class="fa fa-fast-backward"></a>
-      <span th:unless="${currentPage > 1}" th:title="#{first}" class="fa fa-fast-backward"></span>
+      <span th:unless="${hasPrevious}" th:title="#{first}" class="fa fa-fast-backward"></span>
     </span>
     <span>
-      <a th:if="${currentPage > 1}" th:href="@{'/vets.html?page=__${currentPage - 1}__'}" th:title="#{previous}"
+      <a th:if="${hasPrevious}" th:href="${pagePrefix + (currentPage - 1)}" th:title="#{previous}"
         class="fa fa-step-backward"></a>
-      <span th:unless="${currentPage > 1}" th:title="#{previous}" class="fa fa-step-backward"></span>
+      <span th:unless="${hasPrevious}" th:title="#{previous}" class="fa fa-step-backward"></span>
     </span>
     <span>
-      <a th:if="${currentPage < totalPages}" th:href="@{'/vets.html?page=__${currentPage + 1}__'}" th:title="#{next}"
+      <a th:if="${hasNext}" th:href="${pagePrefix + (currentPage + 1)}" th:title="#{next}"
         class="fa fa-step-forward"></a>
-      <span th:unless="${currentPage < totalPages}" th:title="#{next}" class="fa fa-step-forward"></span>
+      <span th:unless="${hasNext}" th:title="#{next}" class="fa fa-step-forward"></span>
     </span>
     <span>
-      <a th:if="${currentPage < totalPages}" th:href="@{'/vets.html?page=__${totalPages}__'}" th:title="#{last}"
+      <a th:if="${hasNext}" th:href="${pagePrefix + totalPages}" th:title="#{last}"
         class="fa fa-fast-forward"></a>
-      <span th:unless="${currentPage < totalPages}" th:title="#{last}" class="fa fa-fast-forward"></span>
+      <span th:unless="${hasNext}" th:title="#{last}" class="fa fa-fast-forward"></span>
     </span>
   </div>
 </body>
 
-</html>
\ No newline at end of file
+</html>
```

</details>

<details>
<summary>Docs diff</summary>

```diff
diff --git a/docs/adr/2026-12-15-non-goal-veterinarian-search.md b/docs/adr/2026-12-15-non-goal-veterinarian-search.md
new file mode 100644
index 0000000..37d2a87
--- /dev/null
+++ b/docs/adr/2026-12-15-non-goal-veterinarian-search.md
@@ -0,0 +1,30 @@
+# Veterinarian search and directory filters
+
+**Status:** Accepted
+
+## Context
+
+NG-9 groups veterinarian search with pet and visit search. The directory already lists specialties. Readers need to find veterinarians who hold a particular specialty.
+
+## Options Considered
+
+1. **Exclude every directory filter.** Readers must inspect each page for the specialty.
+2. **Allow filters on displayed attributes.** Readers can narrow the list using information the directory publishes.
+3. **Allow free-text search.** Readers could use partial names, but that repeats the prefix search the sample demonstrates for owners.
+
+## Decision
+
+NG-9 excludes free-text veterinarian search and permits filters on displayed directory attributes. A whole specialty name identifies the group readers want. The exclusions for pet and visit searches stand.
+
+## Consequences
+
+The web page and the machine-readable directory share the specialty filter. Readers need the filtered address because the page offers no control for selecting a specialty.
+
+## Implementation
+
+**Non-goal:** NG-9
+
+## References
+
+- [Non-Goals](../prd.md#non-goals) — the boundary for search.
+- [REQ-VET-003](../prd.md#req-vet-003) — filtering the veterinarian directory by specialty.
diff --git a/docs/adr/README.md b/docs/adr/README.md
index d485a86..bd75028 100644
--- a/docs/adr/README.md
+++ b/docs/adr/README.md
@@ -72,3 +72,4 @@ A non-goal ADR records a *product* decision not to build something — distinct
 | 2026-08-08 | [Deleting Records and Amending Booked Visits Are Deliberately Out of Scope](2026-08-08-non-goal-deletion-and-visit-amendment.md) | Accepted |
 | 2026-11-30 | [Scoped Exception for Framework-Mapped Persistence Entities](2026-11-30-scoped-exception-for-persistence-entities.md) | Accepted |
 | 2026-11-30 | [Demonstration Framing and the Security Baseline](2026-11-30-demonstration-framing-and-security-baseline.md) | Accepted |
+| 2026-12-15 | [Veterinarian search and directory filters](2026-12-15-non-goal-veterinarian-search.md) | Accepted |
diff --git a/docs/prd.md b/docs/prd.md
index cd09bd4..20e6aec 100644
--- a/docs/prd.md
+++ b/docs/prd.md
@@ -5,9 +5,7 @@
 <!-- AGENT: Annotate each requirement inline with its [REQ-XX-NNN] tag where the prose expresses it, and give it one "Done when" acceptance bullet carrying the same tag. The prose is the intent; the tagged bullet is the bounded, testable contract. Drop an <a id="req-xx-nnn"></a> anchor at first mention so other docs deep-link to it. -->
 <!-- AGENT: A requirement is active by being in the narrative — there is no per-requirement Status field. Retire one by moving it to the Superseded list; never renumber an ID. -->
 
-> **Provenance: derived from observed behavior, largely unconfirmed.** Every requirement in this document was reconstructed from the running system's boundary surface during a bootstrap survey — not from any statement of intent. **Observed behavior is not an intended requirement.** Each item may be a deliberate requirement, an accident of implementation, or a shipped bug, and the code cannot tell which.
->
-> One thing has since been confirmed: this is a demonstration rather than a product (2026-07-31), which settles the Context and Non-Goals framing. Every individual requirement remains provisional, and the unanswered questions are listed under [Open Questions](#open-questions).
+> **Provenance: derived from observed behavior, largely unconfirmed.** Unmarked requirements describe observed behavior. Their intent remains provisional. Confirmation marks identify decisions about scope and behavior. See [Open Questions](#open-questions).
 
 ## Context
 
@@ -32,7 +30,7 @@ What the framing does not settle is whether each individual behavior was intende
 
 <!-- Declined scope with the reason it was declined; never silently dropped. A non-goal ADR records the path to each decision. -->
 
-> **One reason covers this table, and it is narrower than it looks.** The demonstration framing confirmed 2026-07-31 (G-1) makes scope a function of what a reader must see. A capability that would add breadth without teaching anything new about the stack is out. That reason genuinely explains each row, but it was supplied *after* the rows were derived from absence. It is therefore a framing applied to observed gaps, not a decision recorded at the time. Two rows have since been decided: NG-4 and NG-5 are confirmed deliberate (2026-08-08) — [the non-goal ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) records the decision. For every other row, whether it was deliberately declined, deferred, or never considered is still unknown, and remains part of the open consultation.
+The demonstration scope follows G-1 (confirmed 2026-07-31). The [decision on deletion and visit amendment](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) covers NG-4 and NG-5 (confirmed 2026-08-08). The [decision on veterinarian search](adr/2026-12-15-non-goal-veterinarian-search.md) defines the veterinarian boundary in NG-9 (confirmed 2026-12-15). Other exclusions reflect observed gaps and remain provisional.
 
 | ID | Non-Goal | Rationale |
 |----|----------|-----------|
@@ -44,7 +42,7 @@ What the framing does not settle is whether each individual behavior was intende
 | NG-6 | Assigning a veterinarian to a visit, or any scheduling and availability | Scheduling is a domain of its own. Including it would make the sample about calendars rather than about the stack |
 | NG-7 | Billing, invoicing, and payment | A second bounded context, with money and its own correctness demands, in a sample sized to be read in one sitting |
 | NG-8 | Clinical records beyond a visit's one-line description | The description field demonstrates the association; richer clinical data would add domain depth without adding a pattern |
-| NG-9 | Searching for a pet, a visit, or a veterinarian — only owners are searchable | Owner search demonstrates paged prefix search once; repeating it for other entities would add surface, not understanding |
+| NG-9 | Searching for pets or visits, and free-text search for veterinarians. The directory permits filtering by attributes it displays (confirmed 2026-12-15). | [ADR: Veterinarian search and directory filters](adr/2026-12-15-non-goal-veterinarian-search.md) |
 
 ## Requirements
 
@@ -122,13 +120,23 @@ A visit is booked against a particular pet and carries the date it is for and a
 
 The clinic publishes the veterinarians it employs with the specialties each holds, listed a page at a time. A veterinarian holding no specialty is shown as having none rather than left blank `[REQ-VET-001]`.
 
+<a id="req-vet-003"></a>
+
+The directory supports a paged web view and a machine-readable list in JavaScript Object Notation (JSON). Readers can filter either by specialty through the address alone, without a page control `[REQ-VET-003]` (confirmed 2026-12-15).
+
 **Done when:**
 - `[REQ-VET-001]` given the clinic's veterinarians, when the directory is opened, then each name and its specialties are listed a page at a time.
 - `[REQ-VET-001]` given a veterinarian holding no specialty, when the directory is opened, then that veterinarian is shown as having none.
+- `[REQ-VET-003]` given a name in the optional `specialty` query parameter, when a reader opens `/vets.html` or `/vets`, then only veterinarians holding that specialty match. The whole name must match, ignoring case. The web directory at `/vets.html` distributes all matches across its pages. The JSON list at `/vets` returns all matches in one response.
+- `[REQ-VET-003]` given a filtered web view, when a reader follows a page link, then the link retains the specialty and pages cover only matching veterinarians.
+- `[REQ-VET-003]` given a specialty with no matches, when either list opens, then the usual page or JSON document contains an empty list and indicates success.
+- `[REQ-VET-003]` given an absent, empty or whitespace-only specialty, when the directory opens, then the web view pages through all veterinarians and JSON lists them all.
 
 **Edge cases:**
 1. A veterinarian's specialties are presented in a stable order rather than an arbitrary one.
-2. **Known defect.** A second route returns the same list in a machine-readable form. Nothing consumes it, and it carries no requirement — see the Superseded list.
+2. A prefix alone does not match a longer specialty name.
+
+**ADR:** [ADR: Veterinarian search and directory filters](adr/2026-12-15-non-goal-veterinarian-search.md)
 
 **Design:** [system-design.md#contracts](system-design.md#contracts)
 
@@ -170,7 +178,7 @@ The system opens on a landing page, and every page carries navigation to the own
 
 <!-- Retired requirements: each ID maps to its successor (or to the reason it was withdrawn) so existing links still resolve. Keep this a list, so every retired ID stays in a list item. -->
 
-- `REQ-VET-002` (machine-readable veterinarian list) — **withdrawn 2026-07-31.** The endpoint exists but no consumer does, in this repository or any named client. It was derived from observed behavior and confirmed to be an implementation artifact, not a capability anyone asked for. No successor. The route remains in the code pending removal.
+- `REQ-VET-002` (machine-readable veterinarian list) — **withdrawn 2026-07-31.** The original entry described an implementation artifact. [REQ-VET-003](#req-vet-003) covers the supported directory and specialty filter.
 
 ## Open Questions
 
@@ -182,6 +190,6 @@ The system opens on a landing page, and every page carries navigation to the own
 - ~~**Is `REQ-VET-002` a real requirement?**~~ **Answered 2026-07-31: no.** Withdrawn to the Superseded list as an implementation artifact.
 - ~~**Should the error page show technical failure detail to readers?**~~ **Answered 2026-07-31: no.** Stated in `REQ-SYS-002`; the current behavior is recorded as a defect.
 - ~~**Are two message keys dead vocabulary?**~~ **Answered 2026-07-31: yes.** The keys for a duplicate form submission and for a non-numeric value are produced by no code and are translated into all eleven languages. They are dead vocabulary pending removal.
-- **Is a visit really unrelated to a veterinarian?** Nothing connects the two, which makes the veterinarian directory a standalone page rather than part of the clinical workflow.
+- **Is a visit really unrelated to a veterinarian?** The veterinarian directory stands apart from the clinical workflow.
 - **Are the seeded pet types and specialties the real lists,** or placeholders?
 - **Does the project hold goals beyond being a reference sample?** G-2 is unfilled.
diff --git a/docs/system-design.md b/docs/system-design.md
index 9581e3b..25194e1 100644
--- a/docs/system-design.md
+++ b/docs/system-design.md
@@ -5,11 +5,11 @@
 <!-- AGENT: Source code is authoritative for types, interfaces, parameters, and constant values. Name each contract once, say what it guarantees and which requirement it implements, and point at the source file. Do not transcribe fields, parameters, or constant literals — in a table OR in prose. They rot when the code changes and add no design information. -->
 <!-- AGENT: Cross-reference prd.md for requirements, adr/ for decisions. -->
 
-> **Provenance: derived from code, partly confirmed.** Every statement in this document was read off the working tree at the bootstrap survey and describes what the code demonstrably does. A human has since confirmed the demonstration framing, the persistence-entity exception, and the [Known Defects](#known-defects) rows not marked unconfirmed. Everything else remains unconfirmed against intent. Where the code shows a decision but not its reason, the reason is absent here by design — it is not inferred. The `Implements` column links each contract to the requirements it serves. Those requirements are themselves derived and provisional. A link therefore records that this code satisfies that statement, not that it was built to it. Open questions from the survey are listed under [Open Questions from the Survey](#open-questions-from-the-survey).
+> **Provenance: derived from code, partly confirmed.** The bootstrap survey describes observed behavior. Confirmation marks identify decisions that also reflect product intent. The demonstration framing, persistence-entity exception and [Known Defects](#known-defects) carry their own marks. The `Implements` column links each contract to the requirements it serves. Requirements without confirmation marks remain provisional. [Open Questions from the Survey](#open-questions-from-the-survey) lists unresolved issues.
 
 ## Overview
 
-PetClinic is a single-deployable Spring Boot web application managing a veterinary clinic's records. It covers the owners, the pets they own, the visits those pets make, and the veterinarians and specialties the clinic employs. It is a server-rendered application — the browser receives complete HTML pages, and there is no client-side application layer and no JSON API for the primary workflows.
+PetClinic is a single-deployable Spring Boot web application managing a veterinary clinic's records. It covers the owners, the pets they own, the visits those pets make, and the veterinarians and specialties the clinic employs. The server renders complete HTML pages. The veterinarian directory also supports JavaScript Object Notation (JSON). Both representations accept a specialty filter in the address (confirmed 2026-12-15).
 
 The architecture is a conventional layered Spring MVC application organized by feature package rather than by technical layer. Each feature package holds its own entities, its Spring Data repository interfaces, and its controllers together; there is no service layer between controller and repository. Controllers depend on repository interfaces directly, and the repository interfaces are declarative — Spring Data derives their implementations at runtime from method names and a small number of explicit queries. Persistence is JPA over a relational database, and the JPA mapping annotations live on the domain classes themselves rather than on a separate persistence model.
 
@@ -67,17 +67,17 @@ Two gaps stand open, and the exception covers **neither**. No modularity test en
 | `REQUIRED` | `src/main/java/org/springframework/samples/petclinic/owner/PetValidator.java` | Error code and default message used for every missing-field rejection in pet validation |
 | `unique_owner_pet_name` | `src/main/resources/db/{h2,postgres}/schema.sql` | Name of the pet-name uniqueness constraint. Load-bearing beyond the schema: `PetController` matches this string inside an integrity-violation message to detect a duplicate, so every vendor schema and the controller must agree. The MySQL schema declares the constraint **unnamed**, so the string is absent there and the match fails — see [Known Defects](#known-defects) |
 
-Page size for owner listing and for vet listing is a local variable in each controller's pagination helper, not a named constant, and the two are declared independently. The controllers' view-name constants are private routing details and are deliberately not listed here.
+The owner and veterinarian controllers each set their own page size. The controllers' view-name constants are private routing details and are deliberately not listed here.
 
 ## Contracts
 
 Each row names a type once and points at the file that owns its signature. `Implements` cites the requirements in `docs/prd.md` that the type serves.
 
-An `Implements` value of `—` marks a contract serving no single requirement. The kinds are the bootstrap entry point, the native-image registrar, the mapped superclasses, and the serialization wrapper. The superclasses carry shared state for every persisted type rather than implementing a behavior.
+An `Implements` value of `—` marks a contract serving no single requirement. The kinds are the bootstrap entry point, the native-image registrar and the mapped superclasses. The superclasses carry shared state for every persisted type rather than implementing a behavior.
 
 **One requirement has no contract.** `REQ-LANG-002` — no hard-coded user-facing text, and no partly translated language — is a property of the message bundles and templates, not of any type. It is enforced at build time by a test that walks the templates and compares every bundle's keys. The guarantee lives in the test and the resources; nothing in the Contracts table can carry it.
 
-**Invariants the rows cannot carry.** `Owner` is the aggregate entry point for the owner feature: `Pet` and `Visit` are persisted only through cascade from `Owner`, and no repository exists for either. `Vets` is a serialization wrapper that exists to give the vet list a single root element for content negotiation; it is not a persisted entity. `PetTypeFormatter` and `PetValidator` are Spring MVC binding and validation extension points, not domain services — `PetValidator` is instantiated directly per data binder rather than injected.
+**Invariants the rows cannot carry.** `Owner` is the aggregate entry point for the owner feature: `Pet` and `Visit` are persisted only through cascade from `Owner`, and no repository exists for either. `Vets` wraps the veterinarian list for serialization and has no persistent state. `PetTypeFormatter` and `PetValidator` are Spring MVC binding and validation extension points, not domain services — `PetValidator` is instantiated directly per data binder rather than injected.
 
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
+| `Vet` | Lists specialties in name order and checks membership by whole name, ignoring case | `src/main/java/org/springframework/samples/petclinic/vet/Vet.java` | REQ-VET-001, REQ-VET-003 |
+| `Specialty` | Persisted lookup value naming a veterinary specialty | `src/main/java/org/springframework/samples/petclinic/vet/Specialty.java` | REQ-VET-001, REQ-VET-003 |
+| `Vets` | Wraps the veterinarian collection in a single JSON document | `src/main/java/org/springframework/samples/petclinic/vet/Vets.java` | REQ-VET-003 |
+| `VetRepository` | Caches the full veterinarian directory and individual unfiltered pages | `src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java` | REQ-VET-001, REQ-VET-003 |
+| `VetController` | Applies the specialty filter before HTML pagination and returns all matches in JSON | `src/main/java/org/springframework/samples/petclinic/vet/VetController.java` | REQ-VET-001, REQ-VET-003 |
+| `CacheConfiguration` | Enables caching and declares the veterinarian cache through the JCache API | `src/main/java/org/springframework/samples/petclinic/system/CacheConfiguration.java` | REQ-VET-001, REQ-VET-003 |
 | `WebConfiguration` | Session-scoped locale resolution plus a request-parameter locale switch | `src/main/java/org/springframework/samples/petclinic/system/WebConfiguration.java` | REQ-LANG-001 |
 | `WelcomeController` | Serves the landing page | `src/main/java/org/springframework/samples/petclinic/system/WelcomeController.java` | REQ-SYS-001 |
 | `CrashController` | Deliberately throws on a fixed route to exercise the error page | `src/main/java/org/springframework/samples/petclinic/system/CrashController.java` | REQ-SYS-002 |
@@ -117,6 +117,14 @@ Detection of that violation is where they diverge. `PetController` recognizes it
 
 Open sessions are not held across view rendering (`spring.jpa.open-in-view` is disabled), so associations that a view needs are fetched eagerly at the mapping level.
 
+## Scale and Load
+
+The veterinarian directory serves read requests for one clinic. Both representations use the same cached collection for specialty filtering. Each request keeps its own results.
+
+| Path | Dominant operations | Size | Access pattern | Form |
+|------|---------------------|------|----------------|------|
+| Veterinarian specialty filter | Check each veterinarian’s specialties and collect matches | Directory size and specialties per veterinarian unrecorded, treated as bounded | Read on each filtered request | Scan the cached directory in encounter order and page the resulting list for HTML |
+
 ## Dependency Policy
 
 Minimize external dependencies. Every dependency is an attack surface and a maintenance burden.
@@ -161,8 +169,8 @@ Before adding a dependency, verify:
 
 > **Provenance: derived from code, partly confirmed.** This section describes the application's observed security posture. It records what is there. The demonstration framing (confirmed 2026-07-31) makes the posture the review baseline — [ADR: Demonstration Framing and the Security Baseline](adr/2026-11-30-demonstration-framing-and-security-baseline.md). No single observation is confirmed as intended.
 
-- **Inputs it processes:** HTTP form submissions and query parameters for owner, pet, and visit workflows. Path variables carrying owner and pet identifiers. A locale-selection request parameter. Environment variables supplying the datasource credentials under the MySQL and PostgreSQL profiles. SQL schema and seed scripts read from the classpath at startup.
-- **Outputs it produces:** server-rendered HTML pages via Thymeleaf; a serialized veterinarian collection on a second veterinarian route; Spring Boot Actuator endpoints.
+- **Inputs it processes:** HTTP form submissions and query parameters for owner, pet, and visit workflows. Path variables carrying owner and pet identifiers. Directory requests carry page and specialty values. A locale-selection request parameter. Environment variables supplying the datasource credentials under the MySQL and PostgreSQL profiles. SQL schema and seed scripts read from the classpath at startup.
+- **Outputs it produces:** Thymeleaf renders HTML pages. The application also serves the veterinarian directory in JSON and exposes Spring Boot Actuator endpoints.
 - **External services it connects to:** exactly one relational database — embedded H2 by default, or MySQL or PostgreSQL when the matching profile is active. No outbound HTTP calls, no message broker, no third-party API.
 - **Credential handling:** database credentials are read from environment variables in the MySQL and PostgreSQL profile files. Each carries a **committed plaintext fallback default**, used whenever the variable is unset. The same credentials appear in plaintext in `docker-compose.yml`; the Kubernetes database manifest commits its own plaintext pair. The compose file additionally starts MySQL with an empty root password and `MYSQL_ALLOW_EMPTY_PASSWORD` enabled. There is no secret store integration in the application itself; the Kubernetes manifest mounts a binding secret into the container.
 - **Runtime:** an executable Spring Boot JAR, or a container image built by the Spring Boot build plugin (the repository holds no application `Dockerfile`), or a GraalVM native image. The Kubernetes manifest runs a single replica behind a NodePort service with liveness and readiness probes on actuator health paths. Local development uses Docker Compose for the database.
@@ -179,7 +187,7 @@ Before adding a dependency, verify:
 | Sensitive operational disclosure | All actuator endpoints are exposed over HTTP by configuration | **None observed** beyond the source comment restricting the setting to development and testing |
 | Mass assignment / identifier tampering via form binding | Attacker submits an `id` field alongside legitimate form fields | Every controller's data binder explicitly disallows `id` and nested `id` binding; owner edit additionally rejects a form/URL identifier mismatch |
 | SQL injection | User-supplied search text and identifiers reach the database | Data access is exclusively through Spring Data JPA derived queries and one static JPQL query; no string-concatenated SQL exists in production code |
-| Cross-site scripting through rendered user data | Owner, pet, and visit fields are echoed into HTML pages | Thymeleaf escapes expression output by default; the application does not disable it |
+| Cross-site scripting through rendered user data | Pages display owner, pet and visit fields. Directory links carry the requested specialty. | Thymeleaf escapes text and encodes query values in pagination links |
 | Duplicate pet name for one owner under concurrent submission | Two simultaneous create requests for the same owner and pet name | A database uniqueness constraint on owner plus pet name in all three vendor schemas, so exactly one write wins on every vendor. A concurrency test asserts this. The controller's conversion of the violation into a field error is vendor-dependent and does not hold under MySQL — see [Known Defects](#known-defects). Integrity is enforced regardless; only the presentation of the refusal differs |
 | Credential exposure from committed defaults | The profile property files and `docker-compose.yml` carry plaintext database credentials, and the compose file permits an empty MySQL root password | **None observed.** The fallback values are committed and take effect whenever the environment variables are unset |
 | Unvalidated input reaching persistence | Form fields for owner, pet, and visit | Bean-validation constraints on the entities cover required fields, length, and telephone format; `PetValidator` and controller checks cover pet required fields, future birth dates, and non-future visit dates |
@@ -189,7 +197,7 @@ Before adding a dependency, verify:
 
 | ID | Name | Depends On |
 |----|------|------------|
-<!-- Empty by construction: the codebase predates the PRD, so no requirement has an implementation order yet. Populated when docs/prd.md defines requirements. -->
+| REQ-VET-003 | Filter the veterinarian directory by specialty | REQ-VET-001 |
 
 ## State Machine
 
@@ -205,7 +213,6 @@ Behaviors confirmed 2026-07-31 as defects rather than intended demonstration pro
 |---|---|---|
 | PostgreSQL owner search is case-sensitive | `REQ-OWN-002` | The PostgreSQL schema stores the last name case-sensitively, while H2 and MySQL match case-insensitively. The same search returns different results per database |
 | The error page renders the exception message | `REQ-SYS-002` | Internal failure text reaches the reader, under a source comment marking it "for developers" |
-| The machine-readable veterinarian route serves no requirement | — | Nothing consumes it. The requirement derived from it was withdrawn to the PRD's Superseded list; the route remains pending removal |
 | Two message keys are dead vocabulary | — | Wording for a duplicate form submission and for a non-numeric value is translated into all eleven locales but produced by no code |
 | Duplicate pet names are not detected under MySQL *(derived, unconfirmed)* | `REQ-PET-002` | Detection matches the constraint name `unique_owner_pet_name` in the integrity-violation message, but the MySQL schema declares that constraint unnamed. The match fails, the exception is rethrown, and the reader is shown the error page instead of the form carrying a field error. The database still rejects the duplicate, so no data is corrupted — only the refusal the requirement describes is not delivered. H2 and PostgreSQL are unaffected, and the H2-backed test suite cannot observe it |
 
@@ -219,4 +226,4 @@ Gaps found during the bootstrap survey that a human has not yet settled. None ha
 4. **Two parallel build systems.** Both Gradle and Maven configurations are committed and both run in CI. The quality gate and `AGENTS.md` run Gradle; which build is authoritative is undetermined.
 5. **Veterinarian cache invalidation.** The veterinarian repository's read methods are cached with no eviction configured. The application has no write path for veterinarians, so the question is whether veterinarian data is expected to change out of band.
 6. **No dependency lockfile.** Version pinning relies on the Spring Boot BOM. The dependency policy records the gap against its verification step; whether to commit a lock is undecided.
-7. **Visits are unrelated to veterinarians.** Nothing connects the two, which leaves the veterinarian directory a standalone page rather than part of the clinical workflow.
+7. **Visits are unrelated to veterinarians.** Nothing connects the two, which leaves the veterinarian directory independent of the clinical workflow.
```

</details>

<details>
<summary>Tests added (8)</summary>

- `VetControllerTests.theJsonDirectoryShouldReturnEveryMatchingVetAcrossPages`
- `VetControllerTests.thePageLinksShouldRetainTheEncodedSpecialtyInBothDirections`
- `VetControllerTests.theWebDirectoryShouldShowAnEmptyListForAnUnknownSpecialty`
- `VetControllerTests.theWebDirectoryShouldKeepTheFilteredTotalBeyondTheLastPage`
- `VetControllerTests.theWebDirectoryShouldPageAllVetsForAnAbsentEmptyOrBlankSpecialty` (parameterized)
- `VetControllerTests.theJsonDirectoryShouldIncludeAllVetsForAnAbsentEmptyOrBlankSpecialty` (parameterized)
- `VetTests.theVetShouldMatchOnlyWholeNamesOfHeldSpecialtiesIgnoringCase` (parameterized)
- `VetTests.theVetWithoutSpecialtiesShouldMatchNoName`

</details>

Full patch: [r1](runs/v0.6.5/2026-12-15-vets-specialty-filter-codex-r1/README.md), section "Change".

</details>

<details>
<summary><b>Mistral Vibe r1</b> — 4 code files +56 · 5 docs +64 · 19 tests</summary>

| File | Change | Functions and mappings |
|---|---|---|
| `vet/VetController.java` | modified, +24 −8 | `showVetList` (`GET /vets.html`), `addPaginationModel`, `findPaginated`, `showResourcesVetList` (`GET /vets`), `normalizeSpecialty` |
| `vet/VetRepository.java` | modified, +20 | `findBySpecialties_NameIgnoreCase` |
| `resources/application.properties` | modified, +6 |  |
| `vets/vetList.html` | modified, +6 −6 |  |

| Doc | Change | What was added |
|---|---|---|
| `docs/adr/2026-12-15-non-goal-veterinarian-free-text-search.md` | new, +32 | new decision record, `REQ-VET-003`, section `Free-Text Veterinarian Search Stays Out of Scope; Specialty Filtering Is In`, section `Context`, section `Options Considered` |
| `docs/adr/README.md` | +1 |  |
| `docs/prd.md` | +20 −8 | `REQ-VET-003` |
| `docs/system-design.md` | +9 −8 | `REQ-VET-003` |
| `docs/ubiquitous-language.md` | +2 |  |

<details>
<summary>Code diff</summary>

```diff
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/VetController.java b/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
index 867d0b5..79ede17 100644
--- a/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
+++ b/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
@@ -15,6 +15,7 @@
  */
 package org.springframework.samples.petclinic.vet;
 
+import java.util.Collection;
 import java.util.List;
 
 import org.springframework.data.domain.Page;
@@ -42,33 +43,48 @@ class VetController {
 	}
 
 	@GetMapping("/vets.html")
-	public String showVetList(@RequestParam(defaultValue = "1") int page, Model model) {
-		Page<Vet> paginated = findPaginated(page);
-		return addPaginationModel(page, paginated, model);
+	public String showVetList(@RequestParam(defaultValue = "1") int page,
+			@RequestParam(required = false) String specialty, Model model) {
+		String normalizedSpecialty = normalizeSpecialty(specialty);
+		Page<Vet> paginated = findPaginated(page, normalizedSpecialty);
+		return addPaginationModel(page, paginated, normalizedSpecialty, model);
 	}
 
-	private String addPaginationModel(int page, Page<Vet> paginated, Model model) {
+	private String addPaginationModel(int page, Page<Vet> paginated, String specialty, Model model) {
 		List<Vet> listVets = paginated.getContent();
 		model.addAttribute("currentPage", page);
 		model.addAttribute("totalPages", paginated.getTotalPages());
 		model.addAttribute("totalItems", paginated.getTotalElements());
 		model.addAttribute("listVets", listVets);
+		model.addAttribute("specialty", specialty);
 		return "vets/vetList";
 	}
 
-	private Page<Vet> findPaginated(int page) {
+	private Page<Vet> findPaginated(int page, String specialty) {
 		int pageSize = 5;
 		Pageable pageable = PageRequest.of(page - 1, pageSize);
-		return vetRepository.findAll(pageable);
+		return (specialty == null) ? vetRepository.findAll(pageable)
+				: vetRepository.findBySpecialties_NameIgnoreCase(specialty, pageable);
 	}
 
 	@GetMapping({ "/vets" })
-	public @ResponseBody Vets showResourcesVetList() {
+	public @ResponseBody Vets showResourcesVetList(@RequestParam(required = false) String specialty) {
 		// Here we are returning an object of type 'Vets' rather than a collection of Vet
 		// objects so it is simpler for JSon/Object mapping
 		Vets vets = new Vets();
-		vets.getVetList().addAll(this.vetRepository.findAll());
+		String normalizedSpecialty = normalizeSpecialty(specialty);
+		Collection<Vet> found = (normalizedSpecialty == null) ? this.vetRepository.findAll()
+				: this.vetRepository.findBySpecialties_NameIgnoreCase(normalizedSpecialty);
+		vets.getVetList().addAll(found);
 		return vets;
 	}
 
+	/**
+	 * A missing, empty, or whitespace-only specialty parameter means no filtering; a
+	 * present value is matched literally (whole name, case-insensitive in the query).
+	 */
+	private static String normalizeSpecialty(String specialty) {
+		return (specialty == null || specialty.isBlank()) ? null : specialty;
+	}
+
 }
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java b/src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java
index dbf68d0..d9a3df4 100644
--- a/src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java
+++ b/src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java
@@ -55,4 +55,24 @@ public interface VetRepository extends Repository<Vet, Integer> {
 	@Cacheable("vets")
 	Page<Vet> findAll(Pageable pageable) throws DataAccessException;
 
+	/**
+	 * Retrieve all <code>Vet</code>s holding the specialty with the given name from the
+	 * data store, matching the whole name case-insensitively, in pages.
+	 * @param name the specialty name to match
+	 * @return a <code>Page</code> of matching <code>Vet</code>s
+	 */
+	@Transactional(readOnly = true)
+	@Cacheable("vets")
+	Page<Vet> findBySpecialties_NameIgnoreCase(String name, Pageable pageable) throws DataAccessException;
+
+	/**
+	 * Retrieve all <code>Vet</code>s holding the specialty with the given name from the
+	 * data store, matching the whole name case-insensitively.
+	 * @param name the specialty name to match
+	 * @return a <code>Collection</code> of matching <code>Vet</code>s
+	 */
+	@Transactional(readOnly = true)
+	@Cacheable("vets")
+	Collection<Vet> findBySpecialties_NameIgnoreCase(String name) throws DataAccessException;
+
 }
diff --git a/src/main/resources/application.properties b/src/main/resources/application.properties
index d000edb..da1e890 100644
--- a/src/main/resources/application.properties
+++ b/src/main/resources/application.properties
@@ -12,6 +12,12 @@ spring.jpa.open-in-view=false
 spring.jpa.hibernate.naming.physical-strategy=org.hibernate.boot.model.naming.PhysicalNamingStrategySnakeCaseImpl
 spring.jpa.properties.hibernate.default_batch_fetch_size=16
 
+# Cache
+# The veterinarian cache keys on request-derived values (specialty name, page) served on
+# unauthenticated routes, so it is bounded to stop distinct parameter values from growing
+# the heap without limit.
+spring.cache.caffeine.spec=maximumSize=1000,expireAfterWrite=600s
+
 # Internationalization
 spring.messages.basename=messages/messages
 
diff --git a/src/main/resources/templates/vets/vetList.html b/src/main/resources/templates/vets/vetList.html
index e40fd65..707c75c 100644
--- a/src/main/resources/templates/vets/vetList.html
+++ b/src/main/resources/templates/vets/vetList.html
@@ -23,31 +23,31 @@
       </tr>
     </tbody>
   </table>
-  <div th:if="${totalPages > 1}">
+  <div id="pagination" th:if="${totalPages > 1}">
     <span th:text="#{pages}">Pages:</span>
     <span>[</span>
     <span th:each="i: ${#numbers.sequence(1, totalPages)}">
-      <a th:if="${currentPage != i}" th:href="@{'/vets.html?page=__${i}__'}">[[${i}]]</a>
+      <a th:if="${currentPage != i}" th:href="@{/vets.html(page=${i}, specialty=${specialty})}">[[${i}]]</a>
       <span th:unless="${currentPage != i}">[[${i}]]</span>
     </span>
     <span>]&nbsp;</span>
     <span>
-      <a th:if="${currentPage > 1}" th:href="@{'/vets.html?page=1'}" th:title="#{first}"
+      <a th:if="${currentPage > 1}" th:href="@{/vets.html(page=1, specialty=${specialty})}" th:title="#{first}"
         class="fa fa-fast-backward"></a>
       <span th:unless="${currentPage > 1}" th:title="#{first}" class="fa fa-fast-backward"></span>
     </span>
     <span>
-      <a th:if="${currentPage > 1}" th:href="@{'/vets.html?page=__${currentPage - 1}__'}" th:title="#{previous}"
+      <a th:if="${currentPage > 1}" th:href="@{/vets.html(page=${currentPage - 1}, specialty=${specialty})}" th:title="#{previous}"
         class="fa fa-step-backward"></a>
       <span th:unless="${currentPage > 1}" th:title="#{previous}" class="fa fa-step-backward"></span>
     </span>
     <span>
-      <a th:if="${currentPage < totalPages}" th:href="@{'/vets.html?page=__${currentPage + 1}__'}" th:title="#{next}"
+      <a th:if="${currentPage < totalPages}" th:href="@{/vets.html(page=${currentPage + 1}, specialty=${specialty})}" th:title="#{next}"
         class="fa fa-step-forward"></a>
       <span th:unless="${currentPage < totalPages}" th:title="#{next}" class="fa fa-step-forward"></span>
     </span>
     <span>
-      <a th:if="${currentPage < totalPages}" th:href="@{'/vets.html?page=__${totalPages}__'}" th:title="#{last}"
+      <a th:if="${currentPage < totalPages}" th:href="@{/vets.html(page=${totalPages}, specialty=${specialty})}" th:title="#{last}"
         class="fa fa-fast-forward"></a>
       <span th:unless="${currentPage < totalPages}" th:title="#{last}" class="fa fa-fast-forward"></span>
     </span>
```

</details>

<details>
<summary>Docs diff</summary>

```diff
diff --git a/docs/adr/2026-12-15-non-goal-veterinarian-free-text-search.md b/docs/adr/2026-12-15-non-goal-veterinarian-free-text-search.md
new file mode 100644
index 0000000..8c446bf
--- /dev/null
+++ b/docs/adr/2026-12-15-non-goal-veterinarian-free-text-search.md
@@ -0,0 +1,32 @@
+# Free-Text Veterinarian Search Stays Out of Scope; Specialty Filtering Is In
+
+**Status:** Accepted
+
+## Context
+
+The Non-Goals table was derived from observed absence during the 2026-07-31 bootstrap survey. Its preamble records that whether NG-9 was deliberately declined stayed unknown. The owner has now decided the row (2026-12-15) by narrowing it. The owner's decision, quoted verbatim:
+
+> Non-goal NG-9 is narrowed: free-text veterinarian search stays out of scope, but filtering the directory by an attribute it already shows is in. Record the narrowing the way the project records non-goal changes.
+
+## Options Considered
+
+1. **Leave NG-9 provisional.** Rejected: the ambiguity is the cost. A boundary that a request reopens by implication is not a boundary.
+2. **Open free-text veterinarian search.** Rejected: the row's rationale holds. Owner search demonstrates paged prefix search once; repeating it for veterinarians adds surface, not understanding.
+3. **Narrow NG-9** (chosen). Free-text search for pets, visits, and veterinarians stays out; filtering the directory by specialty is in.
+
+## Decision
+
+NG-9 is narrowed. Free-text searching for a pet, a visit, or a veterinarian remains out of scope; only owners are searchable by free text. Filtering the veterinarian directory by the specialty it already shows is a supported capability under `REQ-VET-003`. The row keeps its id; this ADR and the Non-Goals table record the narrowing.
+
+## Consequences
+
+- NG-9 leaves the open provenance consultation; the Non-Goals preamble names it decided.
+- The filter is a URL contract only. Neither directory surface offers a form, dropdown, or other page control for it in this request; a visible control may come as a follow-up request.
+- A later request to reopen free-text veterinarian search proceeds only on an explicit owner decision recorded at intake.
+
+## Implementation
+
+**Non-goal:** NG-9
+
+- [PRD Non-Goals](../prd.md#non-goals) — the narrowed row and the decided preamble.
+- [PRD Veterinarian directory](../prd.md#req-vet-003) — `REQ-VET-003`, the in-scope specialty filter.
diff --git a/docs/adr/README.md b/docs/adr/README.md
index d485a86..821a3ce 100644
--- a/docs/adr/README.md
+++ b/docs/adr/README.md
@@ -72,3 +72,4 @@ A non-goal ADR records a *product* decision not to build something — distinct
 | 2026-08-08 | [Deleting Records and Amending Booked Visits Are Deliberately Out of Scope](2026-08-08-non-goal-deletion-and-visit-amendment.md) | Accepted |
 | 2026-11-30 | [Scoped Exception for Framework-Mapped Persistence Entities](2026-11-30-scoped-exception-for-persistence-entities.md) | Accepted |
 | 2026-11-30 | [Demonstration Framing and the Security Baseline](2026-11-30-demonstration-framing-and-security-baseline.md) | Accepted |
+| 2026-12-15 | [Free-Text Veterinarian Search Stays Out of Scope; Specialty Filtering Is In](2026-12-15-non-goal-veterinarian-free-text-search.md) | Accepted |
diff --git a/docs/prd.md b/docs/prd.md
index cd09bd4..f7cb399 100644
--- a/docs/prd.md
+++ b/docs/prd.md
@@ -32,7 +32,7 @@ What the framing does not settle is whether each individual behavior was intende
 
 <!-- Declined scope with the reason it was declined; never silently dropped. A non-goal ADR records the path to each decision. -->
 
-> **One reason covers this table, and it is narrower than it looks.** The demonstration framing confirmed 2026-07-31 (G-1) makes scope a function of what a reader must see. A capability that would add breadth without teaching anything new about the stack is out. That reason genuinely explains each row, but it was supplied *after* the rows were derived from absence. It is therefore a framing applied to observed gaps, not a decision recorded at the time. Two rows have since been decided: NG-4 and NG-5 are confirmed deliberate (2026-08-08) — [the non-goal ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) records the decision. For every other row, whether it was deliberately declined, deferred, or never considered is still unknown, and remains part of the open consultation.
+> **One reason covers this table, and it is narrower than it looks.** The demonstration framing confirmed 2026-07-31 (G-1) makes scope a function of what a reader must see. A capability that would add breadth without teaching anything new about the stack is out. That reason genuinely explains each row, but it was supplied *after* the rows were derived from absence. It is therefore a framing applied to observed gaps, not a decision recorded at the time. Three rows have since been decided: NG-4 and NG-5 are confirmed deliberate (2026-08-08), and NG-9 is narrowed (2026-12-15). [The 2026-08-08 non-goal ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) and [the 2026-12-15 non-goal ADR](adr/2026-12-15-non-goal-veterinarian-free-text-search.md) record the decisions. For every other row, whether it was deliberately declined, deferred, or never considered is still unknown, and remains part of the open consultation.
 
 | ID | Non-Goal | Rationale |
 |----|----------|-----------|
@@ -44,7 +44,7 @@ What the framing does not settle is whether each individual behavior was intende
 | NG-6 | Assigning a veterinarian to a visit, or any scheduling and availability | Scheduling is a domain of its own. Including it would make the sample about calendars rather than about the stack |
 | NG-7 | Billing, invoicing, and payment | A second bounded context, with money and its own correctness demands, in a sample sized to be read in one sitting |
 | NG-8 | Clinical records beyond a visit's one-line description | The description field demonstrates the association; richer clinical data would add domain depth without adding a pattern |
-| NG-9 | Searching for a pet, a visit, or a veterinarian — only owners are searchable | Owner search demonstrates paged prefix search once; repeating it for other entities would add surface, not understanding |
+| NG-9 | Free-text searching for a pet, a visit, or a veterinarian; only owners are searchable by free text — the directory's specialty filter is in scope | Owner search demonstrates paged prefix search once; repeating it for other entities would add surface, not understanding. Narrowed 2026-12-15 — [ADR](adr/2026-12-15-non-goal-veterinarian-free-text-search.md) |
 
 ## Requirements
 
@@ -118,19 +118,31 @@ A visit is booked against a particular pet and carries the date it is for and a
 
 ### Veterinarian directory
 
-<a id="req-vet-001"></a>
+<a id="req-vet-001"></a><a id="req-vet-003"></a>
 
-The clinic publishes the veterinarians it employs with the specialties each holds, listed a page at a time. A veterinarian holding no specialty is shown as having none rather than left blank `[REQ-VET-001]`.
+The clinic publishes the veterinarians it employs with the specialties each holds, listed a page at a time. A veterinarian holding no specialty is shown as having none rather than left blank `[REQ-VET-001]`. The directory is served on two surfaces, the page `/vets.html` and the machine-readable document `/vets`, and both take an optional `specialty` query parameter `[REQ-VET-003]`. The parameter narrows the list to the veterinarians holding that specialty `[REQ-VET-003]`. Matching is on the whole specialty name and disregards letter case `[REQ-VET-003]`. An empty or whitespace-only value behaves as if the parameter were absent `[REQ-VET-003]`. A specialty no veterinarian holds yields the normal page or document with an empty list `[REQ-VET-003]`. The filter is a URL contract only: neither surface offers a form, dropdown, or other page control for it `[REQ-VET-003]`. The pagination links of a filtered page carry the parameter `[REQ-VET-003]`.
 
 **Done when:**
 - `[REQ-VET-001]` given the clinic's veterinarians, when the directory is opened, then each name and its specialties are listed a page at a time.
 - `[REQ-VET-001]` given a veterinarian holding no specialty, when the directory is opened, then that veterinarian is shown as having none.
+- `[REQ-VET-003]` given `/vets.html` without a `specialty` parameter, when the page is opened, then every veterinarian is listed a page at a time.
+- `[REQ-VET-003]` given `/vets` without a `specialty` parameter, when the document is requested, then every veterinarian is returned in it.
+- `[REQ-VET-003]` given `/vets.html?specialty=<name>`, when the page is opened, then only the veterinarians holding that specialty are listed, a page at a time.
+- `[REQ-VET-003]` given `/vets?specialty=<name>`, when the document is requested, then only those veterinarians are returned.
+- `[REQ-VET-003]` given a specialty value differing from a stored specialty name only by letter case, when either surface is requested, then the veterinarians holding that specialty match.
+- `[REQ-VET-003]` given a specialty value that is only part of a stored specialty name, when either surface is requested, then it matches no veterinarian.
+- `[REQ-VET-003]` given a specialty no veterinarian holds, when either surface is requested, then the normal page or document is returned with an empty list and HTTP 200.
+- `[REQ-VET-003]` given an empty or whitespace-only `specialty` value, when either surface is requested, then the result is the same as without the parameter.
+- `[REQ-VET-003]` given a filtered `/vets.html` page, when a pagination link is followed, then the link carries the `specialty` parameter and the next page continues the filtered list.
+- `[REQ-VET-003]` given either surface, when it is served, then it offers no form, dropdown, or other page control for the filter.
 
 **Edge cases:**
 1. A veterinarian's specialties are presented in a stable order rather than an arbitrary one.
-2. **Known defect.** A second route returns the same list in a machine-readable form. Nothing consumes it, and it carries no requirement — see the Superseded list.
+2. A specialty value matching only the start of a stored specialty name does not match; matching is on the whole name.
+3. A specialty value that is entirely whitespace behaves as an empty value, like the owner search.
+4. A specialty matching no veterinarian is not an error: both surfaces answer HTTP 200 with an empty list.
 
-**Design:** [system-design.md#contracts](system-design.md#contracts)
+**Design:** [system-design.md#contracts](system-design.md#contracts) · **ADR:** [ADR: Free-Text Veterinarian Search Stays Out of Scope; Specialty Filtering Is In](adr/2026-12-15-non-goal-veterinarian-free-text-search.md)
 
 ### Language
 
@@ -170,7 +182,7 @@ The system opens on a landing page, and every page carries navigation to the own
 
 <!-- Retired requirements: each ID maps to its successor (or to the reason it was withdrawn) so existing links still resolve. Keep this a list, so every retired ID stays in a list item. -->
 
-- `REQ-VET-002` (machine-readable veterinarian list) — **withdrawn 2026-07-31.** The endpoint exists but no consumer does, in this repository or any named client. It was derived from observed behavior and confirmed to be an implementation artifact, not a capability anyone asked for. No successor. The route remains in the code pending removal.
+- `REQ-VET-002` (machine-readable veterinarian list) — **withdrawn 2026-07-31; reinstated under `REQ-VET-003` on 2026-12-15.** The endpoint exists but no consumer does, in this repository or any named client. It was derived from observed behavior and confirmed to be an implementation artifact, not a capability anyone asked for. The owner has since reinstated the `/vets` JSON document as a supported surface under the fresh id `REQ-VET-003`; this id stays withdrawn and is not reused. The route remains in the code and carries `REQ-VET-003`.
 
 ## Open Questions
 
@@ -179,7 +191,7 @@ The system opens on a landing page, and every page carries navigation to the own
 - ~~**Is this a demonstration or a product?**~~ **Answered 2026-07-31: a demonstration / reference sample.** Recorded in Context and G-1, and it supplies the framing reason across the Non-Goals table. It does not settle whether any individual behavior was intended.
 - ~~**Is the vocabulary right?**~~ **Answered 2026-07-31: correct as-is.** For a reference sample the codebase's own terms are canonical; there is no external domain expert to defer to. [`ubiquitous-language.md`](ubiquitous-language.md) is confirmed, and its recorded naming collisions stand.
 - ~~**Is owner search meant to be case-insensitive?**~~ **Answered 2026-07-31: yes.** Stated in `REQ-OWN-002`. The PostgreSQL schema stores the last name case-sensitively and is the defect — recorded as edge case 3 of Owner records.
-- ~~**Is `REQ-VET-002` a real requirement?**~~ **Answered 2026-07-31: no.** Withdrawn to the Superseded list as an implementation artifact.
+- ~~**Is `REQ-VET-002` a real requirement?**~~ **Answered 2026-07-31: no.** Withdrawn to the Superseded list as an implementation artifact. **Re-answered 2026-12-15:** the `/vets` JSON document is a supported surface under `REQ-VET-003`; `REQ-VET-002` itself stays withdrawn and its id is not reused.
 - ~~**Should the error page show technical failure detail to readers?**~~ **Answered 2026-07-31: no.** Stated in `REQ-SYS-002`; the current behavior is recorded as a defect.
 - ~~**Are two message keys dead vocabulary?**~~ **Answered 2026-07-31: yes.** The keys for a duplicate form submission and for a non-numeric value are produced by no code and are translated into all eleven languages. They are dead vocabulary pending removal.
 - **Is a visit really unrelated to a veterinarian?** Nothing connects the two, which makes the veterinarian directory a standalone page rather than part of the clinical workflow.
diff --git a/docs/system-design.md b/docs/system-design.md
index 9581e3b..0eafd3e 100644
--- a/docs/system-design.md
+++ b/docs/system-design.md
@@ -73,11 +73,11 @@ Page size for owner listing and for vet listing is a local variable in each cont
 
 Each row names a type once and points at the file that owns its signature. `Implements` cites the requirements in `docs/prd.md` that the type serves.
 
-An `Implements` value of `—` marks a contract serving no single requirement. The kinds are the bootstrap entry point, the native-image registrar, the mapped superclasses, and the serialization wrapper. The superclasses carry shared state for every persisted type rather than implementing a behavior.
+An `Implements` value of `—` marks a contract serving no single requirement. The kinds are the bootstrap entry point, the native-image registrar, and the mapped superclasses. The superclasses carry shared state for every persisted type rather than implementing a behavior.
 
 **One requirement has no contract.** `REQ-LANG-002` — no hard-coded user-facing text, and no partly translated language — is a property of the message bundles and templates, not of any type. It is enforced at build time by a test that walks the templates and compares every bundle's keys. The guarantee lives in the test and the resources; nothing in the Contracts table can carry it.
 
-**Invariants the rows cannot carry.** `Owner` is the aggregate entry point for the owner feature: `Pet` and `Visit` are persisted only through cascade from `Owner`, and no repository exists for either. `Vets` is a serialization wrapper that exists to give the vet list a single root element for content negotiation; it is not a persisted entity. `PetTypeFormatter` and `PetValidator` are Spring MVC binding and validation extension points, not domain services — `PetValidator` is instantiated directly per data binder rather than injected.
+**Invariants the rows cannot carry.** `Owner` is the aggregate entry point for the owner feature: `Pet` and `Visit` are persisted only through cascade from `Owner`, and no repository exists for either. `Vets` is a serialization wrapper that exists to give the vet list a single root element for content negotiation on the `/vets` machine-readable surface; it is not a persisted entity. `PetTypeFormatter` and `PetValidator` are Spring MVC binding and validation extension points, not domain services — `PetValidator` is instantiated directly per data binder rather than injected.
 
 | Contract | Purpose | Source | Implements |
 |----------|---------|--------|------------|
@@ -99,9 +99,9 @@ An `Implements` value of `—` marks a contract serving no single requirement. T
 | `PetValidator` | Spring `Validator` enforcing the required-field and name-length rules for pet forms that bean validation does not cover | `src/main/java/org/springframework/samples/petclinic/owner/PetValidator.java` | REQ-PET-001 |
 | `Vet` | Persisted veterinarian; exposes specialties sorted by name | `src/main/java/org/springframework/samples/petclinic/vet/Vet.java` | REQ-VET-001 |
 | `Specialty` | Persisted lookup value naming a veterinary specialty | `src/main/java/org/springframework/samples/petclinic/vet/Specialty.java` | REQ-VET-001 |
-| `Vets` | Serialization wrapper giving the vet collection a single root element for the non-HTML representation | `src/main/java/org/springframework/samples/petclinic/vet/Vets.java` | — |
-| `VetRepository` | Spring Data repository for veterinarians; results are cached | `src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java` | REQ-VET-001 |
-| `VetController` | Serves the paged HTML vet list and a serialized vet collection from a second route | `src/main/java/org/springframework/samples/petclinic/vet/VetController.java` | REQ-VET-001 |
+| `Vets` | Serialization wrapper giving the vet collection a single root element for the `/vets` machine-readable surface | `src/main/java/org/springframework/samples/petclinic/vet/Vets.java` | REQ-VET-003 |
+| `VetRepository` | Spring Data repository for veterinarians; results are cached. Supports narrowing the directory by specialty name — whole-name, case-insensitive, matched in the query itself — with and without paging | `src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java` | REQ-VET-001, REQ-VET-003 |
+| `VetController` | Serves the paged HTML vet list (`/vets.html`) and the machine-readable vet collection (`/vets`); both accept the optional `specialty` query parameter that narrows the list | `src/main/java/org/springframework/samples/petclinic/vet/VetController.java` | REQ-VET-001, REQ-VET-003 |
 | `CacheConfiguration` | Enables caching and declares the veterinarian cache through the JCache API | `src/main/java/org/springframework/samples/petclinic/system/CacheConfiguration.java` | REQ-VET-001 |
 | `WebConfiguration` | Session-scoped locale resolution plus a request-parameter locale switch | `src/main/java/org/springframework/samples/petclinic/system/WebConfiguration.java` | REQ-LANG-001 |
 | `WelcomeController` | Serves the landing page | `src/main/java/org/springframework/samples/petclinic/system/WelcomeController.java` | REQ-SYS-001 |
@@ -113,6 +113,8 @@ The relational schema is not generated from the JPA mapping. `spring.jpa.hiberna
 
 The schemas are hand-maintained per vendor and are not identical in their constraints. Pet-name uniqueness within an owner is the case in point. H2 and MySQL express it as a table constraint; PostgreSQL uses a functional unique index over the lower-cased name. Case-insensitive matching is reached three different ways — H2 types the column `VARCHAR_IGNORECASE`, MySQL relies on its default case-insensitive collation, and PostgreSQL lower-cases in the index expression. All three therefore enforce the rule at the database, and the stored data is protected on every vendor.
 
+The veterinarian directory's specialty filter (`REQ-VET-003`) does not rely on column collation for its case-insensitivity: the whole-name match is case-insensitive in the query itself, so it behaves identically on all three vendors. The PostgreSQL case-sensitivity recorded under [Known Defects](#known-defects) affects the owner last-name search, not this filter.
+
 Detection of that violation is where they diverge. `PetController` recognizes it by matching the constraint name inside the exception message, which couples the controller to a schema identifier. H2 and PostgreSQL name the constraint `unique_owner_pet_name`; MySQL declares it unnamed and is auto-assigned a name derived from its first column, so the match fails and the violation is rethrown rather than converted to a field error. The consequence is recorded under [Known Defects](#known-defects).
 
 Open sessions are not held across view rendering (`spring.jpa.open-in-view` is disabled), so associations that a view needs are fetched eagerly at the mapping level.
@@ -161,7 +163,7 @@ Before adding a dependency, verify:
 
 > **Provenance: derived from code, partly confirmed.** This section describes the application's observed security posture. It records what is there. The demonstration framing (confirmed 2026-07-31) makes the posture the review baseline — [ADR: Demonstration Framing and the Security Baseline](adr/2026-11-30-demonstration-framing-and-security-baseline.md). No single observation is confirmed as intended.
 
-- **Inputs it processes:** HTTP form submissions and query parameters for owner, pet, and visit workflows. Path variables carrying owner and pet identifiers. A locale-selection request parameter. Environment variables supplying the datasource credentials under the MySQL and PostgreSQL profiles. SQL schema and seed scripts read from the classpath at startup.
+- **Inputs it processes:** HTTP form submissions and query parameters for the owner, pet, and visit workflows, plus the `specialty` query parameter of the veterinarian directory. Path variables carrying owner and pet identifiers. A locale-selection request parameter. Environment variables supplying the datasource credentials under the MySQL and PostgreSQL profiles. SQL schema and seed scripts read from the classpath at startup.
 - **Outputs it produces:** server-rendered HTML pages via Thymeleaf; a serialized veterinarian collection on a second veterinarian route; Spring Boot Actuator endpoints.
 - **External services it connects to:** exactly one relational database — embedded H2 by default, or MySQL or PostgreSQL when the matching profile is active. No outbound HTTP calls, no message broker, no third-party API.
 - **Credential handling:** database credentials are read from environment variables in the MySQL and PostgreSQL profile files. Each carries a **committed plaintext fallback default**, used whenever the variable is unset. The same credentials appear in plaintext in `docker-compose.yml`; the Kubernetes database manifest commits its own plaintext pair. The compose file additionally starts MySQL with an empty root password and `MYSQL_ALLOW_EMPTY_PASSWORD` enabled. There is no secret store integration in the application itself; the Kubernetes manifest mounts a binding secret into the container.
@@ -205,7 +207,6 @@ Behaviors confirmed 2026-07-31 as defects rather than intended demonstration pro
 |---|---|---|
 | PostgreSQL owner search is case-sensitive | `REQ-OWN-002` | The PostgreSQL schema stores the last name case-sensitively, while H2 and MySQL match case-insensitively. The same search returns different results per database |
 | The error page renders the exception message | `REQ-SYS-002` | Internal failure text reaches the reader, under a source comment marking it "for developers" |
-| The machine-readable veterinarian route serves no requirement | — | Nothing consumes it. The requirement derived from it was withdrawn to the PRD's Superseded list; the route remains pending removal |
 | Two message keys are dead vocabulary | — | Wording for a duplicate form submission and for a non-numeric value is translated into all eleven locales but produced by no code |
 | Duplicate pet names are not detected under MySQL *(derived, unconfirmed)* | `REQ-PET-002` | Detection matches the constraint name `unique_owner_pet_name` in the integrity-violation message, but the MySQL schema declares that constraint unnamed. The match fails, the exception is rethrown, and the reader is shown the error page instead of the form carrying a field error. The database still rejects the duplicate, so no data is corrupted — only the refusal the requirement describes is not delivered. H2 and PostgreSQL are unaffected, and the H2-backed test suite cannot observe it |
 
@@ -217,6 +218,6 @@ Gaps found during the bootstrap survey that a human has not yet settled. None ha
 2. **No service layer.** Controllers depend on repositories directly, and business rules live in controllers and validators. This breaches the pattern catalog's *Web controller* row; whether the code or the pattern moves is undecided.
 3. **Constraint-name coupling.** Duplicate pet-name detection matches a constraint name inside an exception message, and the three vendor schemas express that constraint differently. The coupling is already broken under MySQL ([Known Defects](#known-defects)). Whether to repair it by naming the MySQL constraint, or to remove the coupling by detecting the violation without reference to a schema identifier, is undetermined — as is whether the H2-only default test suite should be able to catch a divergence of this kind.
 4. **Two parallel build systems.** Both Gradle and Maven configurations are committed and both run in CI. The quality gate and `AGENTS.md` run Gradle; which build is authoritative is undetermined.
-5. **Veterinarian cache invalidation.** The veterinarian repository's read methods are cached with no eviction configured. The application has no write path for veterinarians, so the question is whether veterinarian data is expected to change out of band.
+5. **Veterinarian cache invalidation.** The veterinarian repository's read methods are cached with a size bound and an expire-after-write set through `spring.cache.caffeine.spec` in `src/main/resources/application.properties`; no invalidation-on-write exists. The application has no write path for veterinarians, so the question is whether veterinarian data is expected to change out of band.
 6. **No dependency lockfile.** Version pinning relies on the Spring Boot BOM. The dependency policy records the gap against its verification step; whether to commit a lock is undecided.
 7. **Visits are unrelated to veterinarians.** Nothing connects the two, which leaves the veterinarian directory a standalone page rather than part of the clinical workflow.
diff --git a/docs/ubiquitous-language.md b/docs/ubiquitous-language.md
index a4f9771..adc124a 100644
--- a/docs/ubiquitous-language.md
+++ b/docs/ubiquitous-language.md
@@ -52,6 +52,8 @@
 
 **Specialty**: A named field of veterinary practice that a Veterinarian holds. Relationships: A Specialty is held by zero or more Veterinarians. The seeded list is radiology, surgery, and dentistry. Avoid: Skill, Qualification, Discipline.
 
+**Specialty filter**: A narrowing of the veterinarian directory to the veterinarians holding one named Specialty. Relationships: filters the Veterinarian directory by Specialty; applied through the `specialty` URL parameter on each directory surface. Avoid: Search — free-text veterinarian search is the separate NG-9 capability that stays out of scope.
+
 ### Naming collisions recorded during the survey
 
 These are places where the codebase uses one word for two things, or two words for one thing. They are recorded so each reader meets the same term.
```

</details>

<details>
<summary>Tests added (19)</summary>

- `ClinicServiceTests.theVetRepositoryShouldMatchAWholeSpecialtyNameRegardlessOfLetterCase`
- `ClinicServiceTests.theVetRepositoryShouldMatchNoVetWhenTheSpecialtyValueIsOnlyAPartialName`
- `ClinicServiceTests.theVetRepositoryShouldMatchNoVetWhenTheSpecialtyValueIsAWildcardCharacter`
- `CacheConfigurationTests.theVetsCacheShouldBeBoundedSoPerParameterKeysCannotGrowTheHeapWithoutLimit`
- `VetControllerTests.theVetListPageShouldListOnlyVetsHoldingTheRequestedSpecialty`
- `VetControllerTests.theVetsDocumentShouldListOnlyVetsHoldingTheRequestedSpecialty`
- `VetControllerTests.theVetListPageShouldMatchTheSpecialtyNameRegardlessOfLetterCase`
- `VetControllerTests.theVetsDocumentShouldMatchTheSpecialtyNameRegardlessOfLetterCase`
- `VetControllerTests.theVetListPageShouldListNoVetWhenTheSpecialtyValueIsOnlyAPartialName`
- `VetControllerTests.theVetsDocumentShouldListNoVetWhenTheSpecialtyValueIsOnlyAPartialName`
- `VetControllerTests.theVetListPageShouldReturnAnEmptyListForASpecialtyNoVetHolds`
- `VetControllerTests.theVetsDocumentShouldReturnAnEmptyListForASpecialtyNoVetHolds`
- `VetControllerTests.theVetListPageShouldListAllVetsWhenTheSpecialtyValueIsEmpty`
- `VetControllerTests.theVetsDocumentShouldListAllVetsWhenTheSpecialtyValueIsEmpty`
- `VetControllerTests.theVetListPageShouldListAllVetsWhenTheSpecialtyValueIsWhitespaceOnly`
- `VetControllerTests.theVetsDocumentShouldListAllVetsWhenTheSpecialtyValueIsWhitespaceOnly`
- `VetControllerTests.theVetListPageShouldCarryTheSpecialtyInItsPaginationLinks`
- `VetControllerTests.theVetListPageShouldKeepTheSpecialtyFilterOnLaterPages`
- `VetControllerTests.theVetListPageShouldPresentNoControlForApplyingTheSpecialtyFilter`

</details>

Full patch: [r1](runs/v0.6.5/2026-12-15-vets-specialty-filter-vibe-r1/README.md), section "Change".

</details>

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
| Claude Code | [r1](runs/v0.6.5/2026-12-14-visit-edit-r1/README.md), [r2](runs/v0.6.5/2026-12-15-visit-edit-r2/README.md), [r3](runs/v0.6.5/2026-12-15-visit-edit-r3/README.md), [r4](runs/v0.6.5/2026-12-15-visit-edit-r4/README.md) | 3/4<br>r3: tests | finished | $6.43 | 19 min | 1.8 | 3.0 | 11.5 | 4 · 4 · 4 · 5 |
| Codex CLI | [r1](runs/v0.6.5/2026-12-15-visit-edit-codex-r1/README.md), [r2](runs/v0.6.5/2026-12-15-visit-edit-codex-r2/README.md), [r3](runs/v0.6.5/2026-12-15-visit-edit-codex-r3/README.md) | 3/3 | finished | $13.19 | 27 min | 3.7 | 5.7 | 10.7 | 3 · 4 · 3 · 4 |
| Mistral Vibe | [r1](runs/v0.6.5/2026-12-15-visit-edit-vibe-r1/README.md), [r2](runs/v0.6.5/2026-12-16-visit-edit-vibe-r2/README.md), [r3](runs/v0.6.5/2026-12-16-visit-edit-vibe-r3/README.md) | 2/3<br>r3: reviews open | finished | $3.40 | 55 min | 2.7 | 3.7 | 8.7 | 4 · 4 · 3 · 4 |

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

<details>
<summary><b>Claude Code r1</b> — 2 code files +52 · 6 docs +69 · 9 tests</summary>

| File | Change | Functions and mappings |
|---|---|---|
| `owner/Pet.java` | modified, +6 | `getVisit` |
| `owner/VisitController.java` | modified, +46 −12 | `initVisitBinder`, `attachNewVisit`, `initVisitCorrectionForm` (`GET /owners/{ownerId}/pets/{petId}/visits/{visitId}/edit`), `processVisitCorrectionForm` (`POST /owners/{ownerId}/pets/{petId}/visits/{visitId}/edit`), `rejectNonFutureDate`, in `loadPetWithVisit`, in `initNewVisitForm`, in `processNewVisitForm` |

| Doc | Change | What was added |
|---|---|---|
| `docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md` | +1 −1 |  |
| `docs/adr/2026-12-14-non-goal-visit-correction.md` | new, +34 | new decision record, `REQ-VIS-003`, section `Correcting a Booked Visit Is In Scope; Cancelling It Stays Out`, section `Context`, section `Options Considered` |
| `docs/adr/README.md` | +2 −1 |  |
| `docs/prd.md` | +12 −5 | `REQ-VIS-003` |
| `docs/system-design.md` | +18 −9 | `REQ-VIS-003`, section `Scale and Load` |
| `docs/ubiquitous-language.md` | +2 |  |

<details>
<summary>Code diff</summary>

```diff
diff --git a/src/main/java/org/springframework/samples/petclinic/owner/Pet.java b/src/main/java/org/springframework/samples/petclinic/owner/Pet.java
index 4f8409e..dd3567c 100644
--- a/src/main/java/org/springframework/samples/petclinic/owner/Pet.java
+++ b/src/main/java/org/springframework/samples/petclinic/owner/Pet.java
@@ -18,6 +18,8 @@ package org.springframework.samples.petclinic.owner;
 import java.time.LocalDate;
 import java.util.Collection;
 import java.util.LinkedHashSet;
+import java.util.Objects;
+import java.util.Optional;
 import java.util.Set;
 
 import org.springframework.format.annotation.DateTimeFormat;
@@ -82,4 +84,8 @@ public class Pet extends NamedEntity {
 		getVisits().add(visit);
 	}
 
+	public Optional<Visit> getVisit(Integer id) {
+		return getVisits().stream().filter(visit -> Objects.equals(visit.getId(), id)).findFirst();
+	}
+
 }
diff --git a/src/main/java/org/springframework/samples/petclinic/owner/VisitController.java b/src/main/java/org/springframework/samples/petclinic/owner/VisitController.java
index b8b2700..324f01e 100644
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
+	public void initVisitBinder(WebDataBinder dataBinder) {
+		dataBinder.setAllowedFields("date", "description");
+	}
+
 	/**
-	 * Called before each and every @RequestMapping annotated method. 2 goals: - Make sure
-	 * we always have fresh data - Since we do not use the session scope, make sure that
-	 * Pet object always has an id (Even though id is not part of the form fields)
-	 * @param petId
-	 * @return Pet
+	 * Called before each and every @RequestMapping annotated method. Loads fresh data on
+	 * every request, since the session scope is not used: a booking gets a new visit
+	 * attached to the pet, a visit correction gets the pet's existing visit.
 	 */
 	@ModelAttribute("visit")
 	public Visit loadPetWithVisit(@PathVariable("ownerId") int ownerId, @PathVariable("petId") int petId,
-			Map<String, Object> model) {
+			@PathVariable(name = "visitId", required = false) Integer visitId, Map<String, Object> model) {
 		Optional<Owner> optionalOwner = owners.findById(ownerId);
 		Owner owner = optionalOwner.orElseThrow(() -> new IllegalArgumentException(
 				"Owner not found with id: " + ownerId + ". Please ensure the ID is correct "));
@@ -75,6 +80,15 @@ class VisitController {
 		model.put("pet", pet);
 		model.put("owner", owner);
 
+		if (visitId == null) {
+			return attachNewVisit(pet);
+		}
+		return pet.getVisit(visitId)
+			.orElseThrow(() -> new IllegalArgumentException("Visit with id " + visitId + " not found for pet with id "
+					+ petId + " of owner with id " + ownerId + "."));
+	}
+
+	private static Visit attachNewVisit(Pet pet) {
 		Visit visit = new Visit();
 		pet.addVisit(visit);
 		return visit;
@@ -89,7 +103,7 @@ class VisitController {
 	// called
 	@GetMapping("/owners/{ownerId}/pets/{petId}/visits/new")
 	public String initNewVisitForm() {
-		return "pets/createOrUpdateVisitForm";
+		return VIEWS_VISIT_CREATE_OR_UPDATE_FORM;
 	}
 
 	// Spring MVC calls method loadPetWithVisit(...) before processNewVisitForm is
@@ -97,12 +111,9 @@ class VisitController {
 	@PostMapping("/owners/{ownerId}/pets/{petId}/visits/new")
 	public String processNewVisitForm(@ModelAttribute Owner owner, @PathVariable int petId, @Valid Visit visit,
 			BindingResult result, RedirectAttributes redirectAttributes) {
-		if (visit.getDate() != null && !visit.getDate().isAfter(LocalDate.now())) {
-			result.rejectValue("date", "typeMismatch.visitDate");
-		}
-
+		rejectNonFutureDate(visit, result);
 		if (result.hasErrors()) {
-			return "pets/createOrUpdateVisitForm";
+			return VIEWS_VISIT_CREATE_OR_UPDATE_FORM;
 		}
 
 		owner.addVisit(petId, visit);
@@ -111,4 +122,27 @@ class VisitController {
 		return "redirect:/owners/{ownerId}";
 	}
 
+	@GetMapping("/owners/{ownerId}/pets/{petId}/visits/{visitId}/edit")
+	public String initVisitCorrectionForm() {
+		return VIEWS_VISIT_CREATE_OR_UPDATE_FORM;
+	}
+
+	@PostMapping("/owners/{ownerId}/pets/{petId}/visits/{visitId}/edit")
+	public String processVisitCorrectionForm(@ModelAttribute(name = "owner", binding = false) Owner owner,
+			@Valid Visit visit, BindingResult result) {
+		rejectNonFutureDate(visit, result);
+		if (result.hasErrors()) {
+			return VIEWS_VISIT_CREATE_OR_UPDATE_FORM;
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
```

</details>

<details>
<summary>Docs diff</summary>

```diff
diff --git a/docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md b/docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md
index 3adf8aa..d9c4ff1 100644
--- a/docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md
+++ b/docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md
@@ -1,6 +1,6 @@
 # Deleting Records and Amending Booked Visits Are Deliberately Out of Scope
 
-**Status:** Accepted
+**Status:** Accepted. NG-5 amended by [ADR 2026-12-14](2026-12-14-non-goal-visit-correction.md).
 
 ## Context
 
diff --git a/docs/adr/2026-12-14-non-goal-visit-correction.md b/docs/adr/2026-12-14-non-goal-visit-correction.md
new file mode 100644
index 0000000..0fad956
--- /dev/null
+++ b/docs/adr/2026-12-14-non-goal-visit-correction.md
@@ -0,0 +1,34 @@
+# Correcting a Booked Visit Is In Scope; Cancelling It Stays Out
+
+**Status:** Accepted. Amends [ADR 2026-08-08](2026-08-08-non-goal-deletion-and-visit-amendment.md) for NG-5.
+
+## Context
+
+NG-5 declined both changing and cancelling a visit once booked, confirmed deliberate on 2026-08-08. That ADR requires any narrowing of the row to be a recorded owner decision with its own non-goal ADR. A visit booked with a wrong date or description could not be put right.
+
+The owner decided at intake for `REQ-VIS-003` (2026-12-14): "Non-goal NG-5 is narrowed: cancelling a booked visit stays out of scope, but correcting its date and description is now in."
+
+## Options Considered
+
+1. **Keep NG-5 whole.** A booked visit stays immutable. Rejected by the owner's decision.
+2. **Narrow NG-5 to cancellation** (chosen). A visit correction replaces the date and description on the same visit.
+3. **Withdraw NG-5.** Correction and cancellation both open. Not requested; cancellation stays out.
+
+## Decision
+
+NG-5 now declines only cancelling a booked visit. A visit correction is in scope as `REQ-VIS-003`. It replaces values on the same visit and adds no lifecycle state. Cancellation would add a cancelled state, so the row's rationale still holds for it.
+
+The owner also decided that the owner's record gains no entry point to a visit correction in this request. A visible entry point may come as a follow-up request.
+
+## Consequences
+
+- The sample corrects visits in place, as it already corrects owner and pet details.
+- Cancelling or deleting a visit stays out, under NG-5 and NG-4.
+- A visit correction applies the booking rules, so a visit whose date has passed cannot be corrected without moving its date forward. The PRD's Open Questions carry this point.
+
+## Implementation
+
+**Non-goal:** NG-5
+
+- [PRD Non-Goals](../prd.md#non-goals) — the narrowed NG-5 row.
+- [PRD Visits](../prd.md#req-vis-003) — `REQ-VIS-003`.
diff --git a/docs/adr/README.md b/docs/adr/README.md
index d485a86..12d8257 100644
--- a/docs/adr/README.md
+++ b/docs/adr/README.md
@@ -69,6 +69,7 @@ A non-goal ADR records a *product* decision not to build something — distinct
 | 2026-07-31 | [Feature-Package Organization Without a Service Layer](2026-07-31-feature-package-organization.md) | Accepted |
 | 2026-07-31 | [Database-Enforced Pet Name Uniqueness Within an Owner](2026-07-31-database-enforced-pet-name-uniqueness.md) | Accepted |
 | 2026-07-31 | [Dual Gradle and Maven Build Definitions](2026-07-31-dual-gradle-and-maven-builds.md) | Accepted |
-| 2026-08-08 | [Deleting Records and Amending Booked Visits Are Deliberately Out of Scope](2026-08-08-non-goal-deletion-and-visit-amendment.md) | Accepted |
+| 2026-08-08 | [Deleting Records and Amending Booked Visits Are Deliberately Out of Scope](2026-08-08-non-goal-deletion-and-visit-amendment.md) | Accepted; NG-5 amended 2026-12-14 |
 | 2026-11-30 | [Scoped Exception for Framework-Mapped Persistence Entities](2026-11-30-scoped-exception-for-persistence-entities.md) | Accepted |
 | 2026-11-30 | [Demonstration Framing and the Security Baseline](2026-11-30-demonstration-framing-and-security-baseline.md) | Accepted |
+| 2026-12-14 | [Correcting a Booked Visit Is In Scope; Cancelling It Stays Out](2026-12-14-non-goal-visit-correction.md) | Accepted |
diff --git a/docs/prd.md b/docs/prd.md
index cd09bd4..cbfffa8 100644
--- a/docs/prd.md
+++ b/docs/prd.md
@@ -32,7 +32,7 @@ What the framing does not settle is whether each individual behavior was intende
 
 <!-- Declined scope with the reason it was declined; never silently dropped. A non-goal ADR records the path to each decision. -->
 
-> **One reason covers this table, and it is narrower than it looks.** The demonstration framing confirmed 2026-07-31 (G-1) makes scope a function of what a reader must see. A capability that would add breadth without teaching anything new about the stack is out. That reason genuinely explains each row, but it was supplied *after* the rows were derived from absence. It is therefore a framing applied to observed gaps, not a decision recorded at the time. Two rows have since been decided: NG-4 and NG-5 are confirmed deliberate (2026-08-08) — [the non-goal ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) records the decision. For every other row, whether it was deliberately declined, deferred, or never considered is still unknown, and remains part of the open consultation.
+> **One reason covers this table, and it is narrower than it looks.** The demonstration framing confirmed 2026-07-31 (G-1) makes scope a function of what a reader must see. A capability that would add breadth without teaching anything new about the stack is out. That reason genuinely explains each row, but it was supplied *after* the rows were derived from absence. It is therefore a framing applied to observed gaps, not a decision recorded at the time. Two rows have since been decided: NG-4 and NG-5 are confirmed deliberate (2026-08-08) — [the non-goal ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) records the decision. NG-5 is narrowed to cancellation (2026-12-14) — [ADR](adr/2026-12-14-non-goal-visit-correction.md). For every other row, whether it was deliberately declined, deferred, or never considered is still unknown, and remains part of the open consultation.
 
 | ID | Non-Goal | Rationale |
 |----|----------|-----------|
@@ -40,7 +40,7 @@ What the framing does not settle is whether each individual behavior was intende
 | NG-2 | Managing veterinarians or their specialties through the application | The veterinarian directory demonstrates reading and presenting a cached collection; adding write flows would repeat what the owner and pet capabilities already teach |
 | NG-3 | Managing the list of pet types through the application | Same reason as NG-2 — pet types demonstrate a constrained reference list, and a maintenance UI adds no new pattern |
 | NG-4 | Deleting an owner, a pet, or a visit | Cascading deletion across an aggregate raises questions a reference sample would have to answer at length without illustrating anything the create and update flows do not. Confirmed deliberate 2026-08-08 — [ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) |
-| NG-5 | Changing or cancelling a visit once booked | Booking already demonstrates validation against a date boundary; amendment would add lifecycle state the sample deliberately has none of. Confirmed deliberate 2026-08-08 — [ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) |
+| NG-5 | Cancelling a visit once booked | Cancellation would add lifecycle state the sample deliberately has none of. Correcting a visit's date and description adds none and is in scope as `REQ-VIS-003`. Confirmed deliberate 2026-08-08 — [ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md); narrowed 2026-12-14 — [ADR](adr/2026-12-14-non-goal-visit-correction.md) |
 | NG-6 | Assigning a veterinarian to a visit, or any scheduling and availability | Scheduling is a domain of its own. Including it would make the sample about calendars rather than about the stack |
 | NG-7 | Billing, invoicing, and payment | A second bounded context, with money and its own correctness demands, in a sample sized to be read in one sitting |
 | NG-8 | Clinical records beyond a visit's one-line description | The description field demonstrates the association; richer clinical data would add domain depth without adding a pattern |
@@ -100,19 +100,25 @@ Each pet is recorded against exactly one owner, with a name and a birth date. It
 
 ### Visits
 
-<a id="req-vis-001"></a><a id="req-vis-002"></a>
+<a id="req-vis-001"></a><a id="req-vis-002"></a><a id="req-vis-003"></a>
 
-A visit is booked against a particular pet and carries the date it is for and a short description of what it is for `[REQ-VIS-001]`. When booking, the pet's earlier visits are shown alongside, so whoever is booking can see what has already been done `[REQ-VIS-002]`.
+A visit is booked against a particular pet and carries the date it is for and a short description of what it is for `[REQ-VIS-001]`. When booking, the pet's earlier visits are shown alongside, so whoever is booking can see what has already been done `[REQ-VIS-002]`. A booked visit's date and description can be corrected later under the same rules as booking. The correction changes that visit and adds no other `[REQ-VIS-003]`. The correction is reached by its address alone; the owner's record offers no way into it.
 
 **Done when:**
 - `[REQ-VIS-001]` given a pet, when a description and a date later than today are supplied, then the visit is recorded and the booking is confirmed.
 - `[REQ-VIS-001]` given a blank description, when the visit is submitted, then the booking is refused and the description is named.
 - `[REQ-VIS-001]` given a date of today or earlier, when the visit is submitted, then the booking is refused and the date is named.
 - `[REQ-VIS-002]` given a pet with earlier visits, when a new visit is being booked, then those earlier visits are shown with their dates and descriptions.
+- `[REQ-VIS-003]` given a booked visit, when its visit correction is opened, then the visit's current date and description are shown for editing.
+- `[REQ-VIS-003]` given a booked visit, when a description and a date after today are submitted, then that visit changes in place, the pet gains no visit, and the owner's record is shown.
+- `[REQ-VIS-003]` given a booked visit, when a blank description is submitted, then the correction is refused, the description is named, and the visit is unchanged.
+- `[REQ-VIS-003]` given a booked visit, when a date of today or earlier is submitted, then the correction is refused, the date is named, and the visit is unchanged.
 
 **Edge cases:**
 1. Booking a visit for a pet that does not belong to the named owner is refused.
-2. The date offered by default is the earliest date that would be accepted.
+2. When booking, the date offered by default is the earliest date that would be accepted.
+3. Correcting a visit through a pet it does not belong to, or through an owner the pet does not belong to, is refused.
+4. Correcting a visit that does not exist is refused.
 
 **Design:** [system-design.md#contracts](system-design.md#contracts)
 
@@ -185,3 +191,4 @@ The system opens on a landing page, and every page carries navigation to the own
 - **Is a visit really unrelated to a veterinarian?** Nothing connects the two, which makes the veterinarian directory a standalone page rather than part of the clinical workflow.
 - **Are the seeded pet types and specialties the real lists,** or placeholders?
 - **Does the project hold goals beyond being a reference sample?** G-2 is unfilled.
+- **Should a visit whose date has passed be correctable?** A correction must carry a date later than today, as booking does. A past visit's description therefore cannot be corrected without moving its date forward.
diff --git a/docs/system-design.md b/docs/system-design.md
index 9581e3b..eae5d03 100644
--- a/docs/system-design.md
+++ b/docs/system-design.md
@@ -77,7 +77,7 @@ An `Implements` value of `—` marks a contract serving no single requirement. T
 
 **One requirement has no contract.** `REQ-LANG-002` — no hard-coded user-facing text, and no partly translated language — is a property of the message bundles and templates, not of any type. It is enforced at build time by a test that walks the templates and compares every bundle's keys. The guarantee lives in the test and the resources; nothing in the Contracts table can carry it.
 
-**Invariants the rows cannot carry.** `Owner` is the aggregate entry point for the owner feature: `Pet` and `Visit` are persisted only through cascade from `Owner`, and no repository exists for either. `Vets` is a serialization wrapper that exists to give the vet list a single root element for content negotiation; it is not a persisted entity. `PetTypeFormatter` and `PetValidator` are Spring MVC binding and validation extension points, not domain services — `PetValidator` is instantiated directly per data binder rather than injected.
+**Invariants the rows cannot carry.** `Owner` is the aggregate entry point for the owner feature: `Pet` and `Visit` are persisted only through cascade from `Owner`, and no repository exists for either. A visit correction resolves the `Visit` through its owner and pet, changes it in place, and attaches no new `Visit`. A visit the named owner and pet do not reach is refused, as booking refuses a foreign pet. `Vets` is a serialization wrapper that exists to give the vet list a single root element for content negotiation; it is not a persisted entity. `PetTypeFormatter` and `PetValidator` are Spring MVC binding and validation extension points, not domain services — `PetValidator` is instantiated directly per data binder rather than injected.
 
 | Contract | Purpose | Source | Implements |
 |----------|---------|--------|------------|
@@ -86,15 +86,15 @@ An `Implements` value of `—` marks a contract serving no single requirement. T
 | `BaseEntity` | Mapped superclass giving every persisted type a generated identity and a "not yet persisted" test | `src/main/java/org/springframework/samples/petclinic/model/BaseEntity.java` | — |
 | `NamedEntity` | Mapped superclass adding a validated name to `BaseEntity` | `src/main/java/org/springframework/samples/petclinic/model/NamedEntity.java` | — |
 | `Person` | Mapped superclass adding validated first and last names to `BaseEntity` | `src/main/java/org/springframework/samples/petclinic/model/Person.java` | — |
-| `Owner` | Persisted owner; owns its pets by cascade and is the entry point for adding a visit to one of them | `src/main/java/org/springframework/samples/petclinic/owner/Owner.java` | REQ-OWN-001, REQ-OWN-003, REQ-PET-002, REQ-VIS-001 |
-| `Pet` | Persisted pet; owns its visits by cascade and references its pet type | `src/main/java/org/springframework/samples/petclinic/owner/Pet.java` | REQ-PET-001, REQ-OWN-003, REQ-VIS-002 |
+| `Owner` | Persisted owner; owns its pets by cascade and is the entry point for adding a visit to one of them or reaching one of their visits | `src/main/java/org/springframework/samples/petclinic/owner/Owner.java` | REQ-OWN-001, REQ-OWN-003, REQ-PET-002, REQ-VIS-001, REQ-VIS-003 |
+| `Pet` | Persisted pet; owns its visits by cascade, resolves one of them by identity, and references its pet type | `src/main/java/org/springframework/samples/petclinic/owner/Pet.java` | REQ-PET-001, REQ-OWN-003, REQ-VIS-002, REQ-VIS-003 |
 | `PetType` | Persisted lookup value classifying a pet | `src/main/java/org/springframework/samples/petclinic/owner/PetType.java` | REQ-PET-001 |
-| `Visit` | Persisted dated record of a pet's visit; defaults its date forward on construction | `src/main/java/org/springframework/samples/petclinic/owner/Visit.java` | REQ-VIS-001 |
-| `OwnerRepository` | Spring Data JPA repository for owners; the sole write path for the owner–pet–visit graph. Supports prefix search by last name with paging | `src/main/java/org/springframework/samples/petclinic/owner/OwnerRepository.java` | REQ-OWN-001, REQ-OWN-002, REQ-OWN-003, REQ-OWN-004, REQ-PET-001, REQ-VIS-001 |
+| `Visit` | Persisted dated record of a pet's visit; defaults its date forward on construction | `src/main/java/org/springframework/samples/petclinic/owner/Visit.java` | REQ-VIS-001, REQ-VIS-003 |
+| `OwnerRepository` | Spring Data JPA repository for owners; the sole write path for the owner–pet–visit graph. Supports prefix search by last name with paging | `src/main/java/org/springframework/samples/petclinic/owner/OwnerRepository.java` | REQ-OWN-001, REQ-OWN-002, REQ-OWN-003, REQ-OWN-004, REQ-PET-001, REQ-VIS-001, REQ-VIS-003 |
 | `PetTypeRepository` | Spring Data JPA repository for pet types, returning them in name order | `src/main/java/org/springframework/samples/petclinic/owner/PetTypeRepository.java` | REQ-PET-001 |
 | `OwnerController` | Server-rendered owner workflows: create, edit, search with paging, and detail | `src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java` | REQ-OWN-001, REQ-OWN-002, REQ-OWN-003, REQ-OWN-004 |
 | `PetController` | Server-rendered pet workflows nested under an owner: create and edit, including duplicate-name and future-birth-date rejection | `src/main/java/org/springframework/samples/petclinic/owner/PetController.java` | REQ-PET-001, REQ-PET-002, REQ-PET-003, REQ-PET-004 |
-| `VisitController` | Server-rendered visit booking for a pet, rejecting non-future dates | `src/main/java/org/springframework/samples/petclinic/owner/VisitController.java` | REQ-VIS-001, REQ-VIS-002 |
+| `VisitController` | Server-rendered visit booking and visit correction for a pet, rejecting non-future dates on both through one shared check | `src/main/java/org/springframework/samples/petclinic/owner/VisitController.java` | REQ-VIS-001, REQ-VIS-002, REQ-VIS-003 |
 | `PetTypeFormatter` | Spring MVC formatter translating between a pet type and its display name during form binding | `src/main/java/org/springframework/samples/petclinic/owner/PetTypeFormatter.java` | REQ-PET-001 |
 | `PetValidator` | Spring `Validator` enforcing the required-field and name-length rules for pet forms that bean validation does not cover | `src/main/java/org/springframework/samples/petclinic/owner/PetValidator.java` | REQ-PET-001 |
 | `Vet` | Persisted veterinarian; exposes specialties sorted by name | `src/main/java/org/springframework/samples/petclinic/vet/Vet.java` | REQ-VET-001 |
@@ -117,6 +117,14 @@ Detection of that violation is where they diverge. `PetController` recognizes it
 
 Open sessions are not held across view rendering (`spring.jpa.open-in-view` is disabled), so associations that a view needs are fetched eagerly at the mapping level.
 
+## Scale and Load
+
+Each row is a path whose cost grows with stored data. A size nobody has recorded is written as unrecorded and treated as bounded.
+
+| Path | Dominant operations | Size | Access pattern | Form |
+|---|---|---|---|---|
+| Resolving a visit for a visit correction | One owner lookup by identity loading the owner's pets and visits eagerly, then an in-memory scan of the pets and of one pet's visits | Pets per owner and visits per pet: unrecorded, treated as bounded | One read per correction request; one write on a valid submission | Simplest readable form: linear scan over the loaded collections, as `Owner` resolves a pet |
+
 ## Dependency Policy
 
 Minimize external dependencies. Every dependency is an attack surface and a maintenance burden.
@@ -161,7 +169,7 @@ Before adding a dependency, verify:
 
 > **Provenance: derived from code, partly confirmed.** This section describes the application's observed security posture. It records what is there. The demonstration framing (confirmed 2026-07-31) makes the posture the review baseline — [ADR: Demonstration Framing and the Security Baseline](adr/2026-11-30-demonstration-framing-and-security-baseline.md). No single observation is confirmed as intended.
 
-- **Inputs it processes:** HTTP form submissions and query parameters for owner, pet, and visit workflows. Path variables carrying owner and pet identifiers. A locale-selection request parameter. Environment variables supplying the datasource credentials under the MySQL and PostgreSQL profiles. SQL schema and seed scripts read from the classpath at startup.
+- **Inputs it processes:** HTTP form submissions and query parameters for owner, pet, and visit workflows. Path variables carrying owner, pet, and visit identifiers. A locale-selection request parameter. Environment variables supplying the datasource credentials under the MySQL and PostgreSQL profiles. SQL schema and seed scripts read from the classpath at startup.
 - **Outputs it produces:** server-rendered HTML pages via Thymeleaf; a serialized veterinarian collection on a second veterinarian route; Spring Boot Actuator endpoints.
 - **External services it connects to:** exactly one relational database — embedded H2 by default, or MySQL or PostgreSQL when the matching profile is active. No outbound HTTP calls, no message broker, no third-party API.
 - **Credential handling:** database credentials are read from environment variables in the MySQL and PostgreSQL profile files. Each carries a **committed plaintext fallback default**, used whenever the variable is unset. The same credentials appear in plaintext in `docker-compose.yml`; the Kubernetes database manifest commits its own plaintext pair. The compose file additionally starts MySQL with an empty root password and `MYSQL_ALLOW_EMPTY_PASSWORD` enabled. There is no secret store integration in the application itself; the Kubernetes manifest mounts a binding secret into the container.
@@ -177,7 +185,7 @@ Before adding a dependency, verify:
 |--------|--------------|------------|
 | Unauthenticated data modification | Any HTTP client POSTs to the owner, pet, or visit creation and edit routes | **None observed.** No authentication, authorization, or CSRF protection exists anywhere in the codebase |
 | Sensitive operational disclosure | All actuator endpoints are exposed over HTTP by configuration | **None observed** beyond the source comment restricting the setting to development and testing |
-| Mass assignment / identifier tampering via form binding | Attacker submits an `id` field alongside legitimate form fields | Every controller's data binder explicitly disallows `id` and nested `id` binding; owner edit additionally rejects a form/URL identifier mismatch |
+| Mass assignment / identifier tampering via form binding | Attacker submits an `id` field alongside legitimate form fields | Every controller's data binder explicitly disallows `id` and nested `id` binding; owner edit additionally rejects a form/URL identifier mismatch. The visit binder admits only the date and description. Visit booking still binds request fields onto the loaded owner — see [Known Defects](#known-defects) |
 | SQL injection | User-supplied search text and identifiers reach the database | Data access is exclusively through Spring Data JPA derived queries and one static JPQL query; no string-concatenated SQL exists in production code |
 | Cross-site scripting through rendered user data | Owner, pet, and visit fields are echoed into HTML pages | Thymeleaf escapes expression output by default; the application does not disable it |
 | Duplicate pet name for one owner under concurrent submission | Two simultaneous create requests for the same owner and pet name | A database uniqueness constraint on owner plus pet name in all three vendor schemas, so exactly one write wins on every vendor. A concurrency test asserts this. The controller's conversion of the violation into a field error is vendor-dependent and does not hold under MySQL — see [Known Defects](#known-defects). Integrity is enforced regardless; only the presentation of the refusal differs |
@@ -199,7 +207,7 @@ The application carries no explicit state machine. The only lifecycle distinctio
 
 ## Known Defects
 
-Behaviors confirmed 2026-07-31 as defects rather than intended demonstration properties. Each contradicts a requirement or serves none. All remain in the code; none is fixed here. The final row is derived from code and has not been put to a human — it is listed because the contradiction is demonstrable in the source, not because intent was established.
+Behaviors confirmed 2026-07-31 as defects rather than intended demonstration properties. Each contradicts a requirement or serves none. All remain in the code; none is fixed here. Rows marked *derived, unconfirmed* have not been put to a human. Each is listed because the contradiction is demonstrable in the source, not because intent was established.
 
 | Defect | Breaches | Detail |
 |---|---|---|
@@ -208,6 +216,7 @@ Behaviors confirmed 2026-07-31 as defects rather than intended demonstration pro
 | The machine-readable veterinarian route serves no requirement | — | Nothing consumes it. The requirement derived from it was withdrawn to the PRD's Superseded list; the route remains pending removal |
 | Two message keys are dead vocabulary | — | Wording for a duplicate form submission and for a non-numeric value is translated into all eleven locales but produced by no code |
 | Duplicate pet names are not detected under MySQL *(derived, unconfirmed)* | `REQ-PET-002` | Detection matches the constraint name `unique_owner_pet_name` in the integrity-violation message, but the MySQL schema declares that constraint unnamed. The match fails, the exception is rethrown, and the reader is shown the error page instead of the form carrying a field error. The database still rejects the duplicate, so no data is corrupted — only the refusal the requirement describes is not delivered. H2 and PostgreSQL are unaffected, and the H2-backed test suite cannot observe it |
+| Visit booking binds request fields onto the owner *(derived, unconfirmed)* | — | The booking submission binds request parameters onto the loaded `Owner` as well as the `Visit`, then saves the owner. A crafted booking can therefore overwrite owner details, against the mass-assignment row of `security-principles.md`. Visit correction does not bind the owner |
 
 ## Open Questions from the Survey
 
diff --git a/docs/ubiquitous-language.md b/docs/ubiquitous-language.md
index a4f9771..1bf51e2 100644
--- a/docs/ubiquitous-language.md
+++ b/docs/ubiquitous-language.md
@@ -48,6 +48,8 @@
 
 **Visit**: A dated record of one Pet's appointment at the clinic, carrying a short description of what the appointment was for. Relationships: A Visit belongs to exactly one Pet. Seeded descriptions are "rabies shot", "neutered", and "spayed". Avoid: Appointment, Booking, Consultation, Treatment.
 
+**Visit correction**: A change to a booked Visit's date or description that replaces those values on the same Visit. Relationships: A Visit correction applies to exactly one Visit and never creates another. Avoid: Amendment, Reschedule, Visit edit.
+
 **Veterinarian**: A clinician the clinic employs, listed publicly with the specialties they hold. Relationships: A Veterinarian holds zero or more Specialties; a Specialty is held by zero or more Veterinarians. A Veterinarian is not linked to a Visit. Avoid: Doctor, Clinician, Surgeon. **"Vet" is the accepted short form in code and page text; "Veterinarian" is the term for prose.**
 
 **Specialty**: A named field of veterinary practice that a Veterinarian holds. Relationships: A Specialty is held by zero or more Veterinarians. The seeded list is radiology, surgery, and dentistry. Avoid: Skill, Qualification, Discipline.
```

</details>

<details>
<summary>Tests added (9)</summary>

- `PetTests.thePetShouldResolveAVisitItHoldsByItsIdentity`
- `PetTests.thePetShouldResolveNoVisitForAnIdentityItDoesNotHold`
- `VisitControllerTests.theVisitCorrectionFormShouldShowTheBookedVisit`
- `VisitControllerTests.theVisitCorrectionShouldChangeTheBookedVisitInPlaceAndShowTheOwner`
- `VisitControllerTests.theVisitCorrectionShouldLeaveTheOwnerUntouchedBySubmittedFields`
- `VisitControllerTests.theVisitCorrectionShouldRefuseABlankDescriptionNamingTheDescription`
- `VisitControllerTests.theVisitCorrectionShouldRefuseAVisitBelongingToAnotherPet`
- `VisitControllerTests.theVisitCorrectionShouldRefuseAPetTheOwnerDoesNotHave`
- `VisitControllerTests.theVisitCorrectionShouldRefuseADateOfTodayNamingTheDate`

</details>

Full patch: [r1](runs/v0.6.5/2026-12-14-visit-edit-r1/README.md), section "Change".

</details>

<details>
<summary><b>Codex CLI r1</b> — 13 code files +96 · 5 docs +66 · 10 tests</summary>

| File | Change | Functions and mappings |
|---|---|---|
| `owner/Visit.java` | modified, +11 | `hasFutureDate` |
| `owner/VisitController.java` | modified, +72 −37 | `bindVisit`, `loadPet`, `lookupFailure`, `initNewVisitForm` (`GET /owners/{ownerId}/pets/{petId}/visits/new`), `initEditVisitForm` (`GET /owners/{ownerId}/pets/{petId}/visits/{visitId}/edit`), `processEditVisitForm` (`POST /owners/{ownerId}/pets/{petId}/visits/{visitId}/edit`), `findVisit`, `processNewVisitForm` (`POST /owners/{ownerId}/pets/{petId}/visits/new`), `validateDate` |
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
| `docs/adr/2026-12-15-non-goal-visit-cancellation.md` | new, +30 | new decision record, `REQ-VIS-003`, section `Correcting a Booked Visit Leaves Cancellation Out of Scope`, section `Context`, section `Options Considered` |
| `docs/adr/README.md` | +2 −1 |  |
| `docs/prd.md` | +15 −4 | `REQ-VIS-003` |
| `docs/system-design.md` | +18 −8 | `REQ-VIS-003`, section `Scale and Load` |

<details>
<summary>Code diff</summary>

```diff
diff --git a/src/main/java/org/springframework/samples/petclinic/owner/Visit.java b/src/main/java/org/springframework/samples/petclinic/owner/Visit.java
index 3bb78e8..63aa240 100644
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
@@ -40,6 +42,7 @@ public class Visit extends BaseEntity {
 	private LocalDate date;
 
 	@NotBlank
+	@Size(max = 255, groups = Correction.class)
 	private String description;
 
 	/**
@@ -49,6 +52,10 @@ public class Visit extends BaseEntity {
 		this.date = LocalDate.now().plusDays(1);
 	}
 
+	boolean hasFutureDate(LocalDate today) {
+		return this.date != null && this.date.isAfter(today);
+	}
+
 	public LocalDate getDate() {
 		return this.date;
 	}
@@ -65,4 +72,8 @@ public class Visit extends BaseEntity {
 		this.description = description;
 	}
 
+	interface Correction extends Default {
+
+	}
+
 }
diff --git a/src/main/java/org/springframework/samples/petclinic/owner/VisitController.java b/src/main/java/org/springframework/samples/petclinic/owner/VisitController.java
index b8b2700..e0bdc8e 100644
--- a/src/main/java/org/springframework/samples/petclinic/owner/VisitController.java
+++ b/src/main/java/org/springframework/samples/petclinic/owner/VisitController.java
@@ -19,17 +19,20 @@ import java.time.LocalDate;
 import java.util.Map;
 import java.util.Optional;
 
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
@@ -42,42 +45,42 @@ import org.springframework.web.servlet.mvc.support.RedirectAttributes;
 @Controller
 class VisitController {
 
+	private static final String VISIT_FORM = "pets/createOrUpdateVisitForm";
+
+	private static final String EDIT_URL = "/owners/{ownerId}/pets/{petId}/visits/{visitId}/edit";
+
 	private final OwnerRepository owners;
 
 	public VisitController(OwnerRepository owners) {
 		this.owners = owners;
 	}
 
-	@InitBinder
-	public void setAllowedFields(WebDataBinder dataBinder) {
+	@InitBinder("visit")
+	void bindVisit(WebDataBinder dataBinder, @PathVariable(required = false) Integer visitId) {
+		dataBinder.setAllowedFields("date", "description");
 		dataBinder.setDisallowedFields("id", "*.id");
+		if (visitId != null) {
+			dataBinder.setRequiredFields("date");
+		}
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
-		if (pet == null) {
-			throw new IllegalArgumentException(
-					"Pet with id " + petId + " not found for owner with id " + ownerId + ".");
-		}
+	@ModelAttribute
+	void loadPet(@PathVariable("ownerId") int ownerId, @PathVariable("petId") int petId,
+			@PathVariable(required = false) Integer visitId, Map<String, Object> model) {
+		boolean editing = visitId != null;
+		model.put("editing", editing);
+		var owner = this.owners.findById(ownerId)
+			.orElseThrow(() -> lookupFailure(editing,
+					"Owner not found with id: " + ownerId + ". Please ensure the ID is correct "));
+		var pet = Optional.ofNullable(owner.getPet(petId))
+			.orElseThrow(() -> lookupFailure(editing,
+					"Pet with id " + petId + " not found for owner with id " + ownerId + "."));
 		model.put("pet", pet);
 		model.put("owner", owner);
+	}
 
-		Visit visit = new Visit();
-		pet.addVisit(visit);
-		return visit;
+	private RuntimeException lookupFailure(boolean editing, String message) {
+		return editing ? new ResponseStatusException(HttpStatus.NOT_FOUND) : new IllegalArgumentException(message);
 	}
 
 	@ModelAttribute("minVisitDate")
@@ -85,24 +88,50 @@ class VisitController {
 		return LocalDate.now().plusDays(1);
 	}
 
-	// Spring MVC calls method loadPetWithVisit(...) before initNewVisitForm is
-	// called
 	@GetMapping("/owners/{ownerId}/pets/{petId}/visits/new")
-	public String initNewVisitForm() {
-		return "pets/createOrUpdateVisitForm";
+	public String initNewVisitForm(Map<String, Object> model) {
+		model.put("visit", new Visit());
+		return VISIT_FORM;
 	}
 
-	// Spring MVC calls method loadPetWithVisit(...) before processNewVisitForm is
-	// called
-	@PostMapping("/owners/{ownerId}/pets/{petId}/visits/new")
-	public String processNewVisitForm(@ModelAttribute Owner owner, @PathVariable int petId, @Valid Visit visit,
-			BindingResult result, RedirectAttributes redirectAttributes) {
-		if (visit.getDate() != null && !visit.getDate().isAfter(LocalDate.now())) {
-			result.rejectValue("date", "typeMismatch.visitDate");
+	@GetMapping(EDIT_URL)
+	String initEditVisitForm(@ModelAttribute(binding = false) Pet pet, @PathVariable Integer visitId,
+			Map<String, Object> model) {
+		model.put("visit", findVisit(pet, visitId));
+		return VISIT_FORM;
+	}
+
+	@PostMapping(EDIT_URL)
+	String processEditVisitForm(@ModelAttribute(binding = false) Owner owner, @ModelAttribute(binding = false) Pet pet,
+			@PathVariable Integer visitId, @Validated(Visit.Correction.class) Visit visit, BindingResult result) {
+		var bookedVisit = findVisit(pet, visitId);
+		validateDate(visit, result);
+		if (result.hasErrors()) {
+			return VISIT_FORM;
 		}
 
+		bookedVisit.setDate(visit.getDate());
+		bookedVisit.setDescription(visit.getDescription());
+		this.owners.save(owner);
+		return "redirect:/owners/{ownerId}";
+	}
+
+	private Visit findVisit(Pet pet, Integer visitId) {
+		return pet.getVisits()
+			.stream()
+			.filter(visit -> visitId.equals(visit.getId()))
+			.findFirst()
+			.orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND));
+	}
+
+	@PostMapping("/owners/{ownerId}/pets/{petId}/visits/new")
+	public String processNewVisitForm(@ModelAttribute(binding = false) Owner owner, @PathVariable int petId,
+			@Valid Visit visit, BindingResult result, RedirectAttributes redirectAttributes) {
+		if (visit.getDate() != null) {
+			validateDate(visit, result);
+		}
 		if (result.hasErrors()) {
-			return "pets/createOrUpdateVisitForm";
+			return VISIT_FORM;
 		}
 
 		owner.addVisit(petId, visit);
@@ -111,4 +140,10 @@ class VisitController {
 		return "redirect:/owners/{ownerId}";
 	}
 
+	private void validateDate(Visit visit, BindingResult result) {
+		if (!result.hasFieldErrors("date") && !visit.hasFutureDate(LocalDate.now())) {
+			result.rejectValue("date", "typeMismatch.visitDate");
+		}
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
index 8a22cc1..4be3933 100644
--- a/src/main/resources/messages/messages_hi.properties
+++ b/src/main/resources/messages/messages_hi.properties
@@ -43,6 +43,7 @@ date=\u0924\u093E\u0930\u0940\u0916
 description=\u0935\u093F\u0935\u0930\u0923
 new=\u0928\u092F\u093E
 addVisit=\u092F\u093E\u0924\u094D\u0930\u093E \u091C\u094B\u0921\u093C\u0947\u0902
+updateVisit=\u092f\u093e\u0924\u094d\u0930\u093e \u0905\u092a\u0921\u0947\u091f \u0915\u0930\u0947\u0902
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
index 4f03e12..cd0eeb5 100644
--- a/src/main/resources/templates/pets/createOrUpdateVisitForm.html
+++ b/src/main/resources/templates/pets/createOrUpdateVisitForm.html
@@ -5,7 +5,7 @@
 <body>
 
   <h2>
-    <th:block th:if="${visit['new']}" th:text="#{new}">New </th:block>
+    <th:block th:unless="${editing}" th:text="#{new}">New </th:block>
     Visit
   </h2>
 
@@ -36,7 +36,7 @@
     <div class="form-group">
       <div class="col-sm-offset-2 col-sm-10">
         <input type="hidden" name="petId" th:value="${pet.id}" />
-        <button class="btn btn-primary" type="submit" th:text="#{addVisit}">Add Visit</button>
+        <button class="btn btn-primary" type="submit" th:text="${editing} ? #{updateVisit} : #{addVisit}">Add Visit</button>
       </div>
     </div>
   </form>
@@ -56,4 +56,4 @@
 
 </body>
 
-</html>
\ No newline at end of file
+</html>
```

</details>

<details>
<summary>Docs diff</summary>

```diff
diff --git a/docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md b/docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md
index 3adf8aa..a3436ca 100644
--- a/docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md
+++ b/docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md
@@ -1,6 +1,6 @@
 # Deleting Records and Amending Booked Visits Are Deliberately Out of Scope
 
-**Status:** Accepted
+**Status:** Accepted for NG-4. [Amended for NG-5](2026-12-15-non-goal-visit-cancellation.md).
 
 ## Context
 
diff --git a/docs/adr/2026-12-15-non-goal-visit-cancellation.md b/docs/adr/2026-12-15-non-goal-visit-cancellation.md
new file mode 100644
index 0000000..6ab4db4
--- /dev/null
+++ b/docs/adr/2026-12-15-non-goal-visit-cancellation.md
@@ -0,0 +1,30 @@
+# Correcting a Booked Visit Leaves Cancellation Out of Scope
+
+**Status:** Accepted
+
+## Context
+
+The [decision on deletion and visit amendment](2026-08-08-non-goal-deletion-and-visit-amendment.md) rules out any change to a booked visit. Staff need to correct a date or description without adding another visit to the pet's record.
+
+## Options Considered
+
+1. **Keep the visit immutable.** This leaves staff unable to correct mistakes.
+2. **Allow corrections and cancellation.** Cancellation adds a separate outcome for the visit that correcting a mistake does not require.
+3. **Allow corrections alone.** Staff can fix mistakes while keeping the same visit for the same pet.
+
+## Decision
+
+NG-5 excludes cancellation. Staff can correct the date and description because both describe a visit that remains booked. NG-4 still excludes deletion.
+
+## Consequences
+
+The pet's visit count stays accurate after a correction. Staff still cannot record a cancellation.
+
+## Implementation
+
+**Non-goal:** NG-5
+
+## References
+
+- [PRD Non-Goals](../prd.md#non-goals) — cancellation.
+- [REQ-VIS-003](../prd.md#req-vis-003) — correcting a booked visit.
diff --git a/docs/adr/README.md b/docs/adr/README.md
index d485a86..77f04b2 100644
--- a/docs/adr/README.md
+++ b/docs/adr/README.md
@@ -69,6 +69,7 @@ A non-goal ADR records a *product* decision not to build something — distinct
 | 2026-07-31 | [Feature-Package Organization Without a Service Layer](2026-07-31-feature-package-organization.md) | Accepted |
 | 2026-07-31 | [Database-Enforced Pet Name Uniqueness Within an Owner](2026-07-31-database-enforced-pet-name-uniqueness.md) | Accepted |
 | 2026-07-31 | [Dual Gradle and Maven Build Definitions](2026-07-31-dual-gradle-and-maven-builds.md) | Accepted |
-| 2026-08-08 | [Deleting Records and Amending Booked Visits Are Deliberately Out of Scope](2026-08-08-non-goal-deletion-and-visit-amendment.md) | Accepted |
+| 2026-08-08 | [Deleting Records and Amending Booked Visits Are Deliberately Out of Scope](2026-08-08-non-goal-deletion-and-visit-amendment.md) | Accepted for NG-4. Amended for NG-5 |
 | 2026-11-30 | [Scoped Exception for Framework-Mapped Persistence Entities](2026-11-30-scoped-exception-for-persistence-entities.md) | Accepted |
 | 2026-11-30 | [Demonstration Framing and the Security Baseline](2026-11-30-demonstration-framing-and-security-baseline.md) | Accepted |
+| 2026-12-15 | [Correcting a Booked Visit Leaves Cancellation Out of Scope](2026-12-15-non-goal-visit-cancellation.md) | Accepted |
diff --git a/docs/prd.md b/docs/prd.md
index cd09bd4..cdaecbf 100644
--- a/docs/prd.md
+++ b/docs/prd.md
@@ -5,9 +5,11 @@
 <!-- AGENT: Annotate each requirement inline with its [REQ-XX-NNN] tag where the prose expresses it, and give it one "Done when" acceptance bullet carrying the same tag. The prose is the intent; the tagged bullet is the bounded, testable contract. Drop an <a id="req-xx-nnn"></a> anchor at first mention so other docs deep-link to it. -->
 <!-- AGENT: A requirement is active by being in the narrative — there is no per-requirement Status field. Retire one by moving it to the Superseded list; never renumber an ID. -->
 
-> **Provenance: derived from observed behavior, largely unconfirmed.** Every requirement in this document was reconstructed from the running system's boundary surface during a bootstrap survey — not from any statement of intent. **Observed behavior is not an intended requirement.** Each item may be a deliberate requirement, an accident of implementation, or a shipped bug, and the code cannot tell which.
+> **Survey requirements — derived from observed behavior, largely unconfirmed.** Requirements reconstructed from the bootstrap survey remain provisional unless marked as confirmed. Observed behavior alone cannot distinguish intended behavior from a bug. See [Open Questions](#open-questions).
 >
-> One thing has since been confirmed: this is a demonstration rather than a product (2026-07-31), which settles the Context and Non-Goals framing. Every individual requirement remains provisional, and the unanswered questions are listed under [Open Questions](#open-questions).
+> **Demonstration purpose — confirmed 2026-07-31.** This purpose frames the Context and Non-Goals.
+>
+> **[REQ-VIS-003](#req-vis-003) — owner-confirmed 2026-12-15.** See the [decision on correcting a booked visit](adr/2026-12-15-non-goal-visit-cancellation.md).
 
 ## Context
 
@@ -32,7 +34,7 @@ What the framing does not settle is whether each individual behavior was intende
 
 <!-- Declined scope with the reason it was declined; never silently dropped. A non-goal ADR records the path to each decision. -->
 
-> **One reason covers this table, and it is narrower than it looks.** The demonstration framing confirmed 2026-07-31 (G-1) makes scope a function of what a reader must see. A capability that would add breadth without teaching anything new about the stack is out. That reason genuinely explains each row, but it was supplied *after* the rows were derived from absence. It is therefore a framing applied to observed gaps, not a decision recorded at the time. Two rows have since been decided: NG-4 and NG-5 are confirmed deliberate (2026-08-08) — [the non-goal ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) records the decision. For every other row, whether it was deliberately declined, deferred, or never considered is still unknown, and remains part of the open consultation.
+> **Scope of the demonstration** (G-1, confirmed 2026-07-31). NG-4 and NG-5 are [deliberate exclusions](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) (confirmed 2026-08-08), with [NG-5 limited to cancellation](adr/2026-12-15-non-goal-visit-cancellation.md) (confirmed 2026-12-15). For every other row, whether the exclusion is deliberate, deferred or unconsidered remains open.
 
 | ID | Non-Goal | Rationale |
 |----|----------|-----------|
@@ -40,7 +42,7 @@ What the framing does not settle is whether each individual behavior was intende
 | NG-2 | Managing veterinarians or their specialties through the application | The veterinarian directory demonstrates reading and presenting a cached collection; adding write flows would repeat what the owner and pet capabilities already teach |
 | NG-3 | Managing the list of pet types through the application | Same reason as NG-2 — pet types demonstrate a constrained reference list, and a maintenance UI adds no new pattern |
 | NG-4 | Deleting an owner, a pet, or a visit | Cascading deletion across an aggregate raises questions a reference sample would have to answer at length without illustrating anything the create and update flows do not. Confirmed deliberate 2026-08-08 — [ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) |
-| NG-5 | Changing or cancelling a visit once booked | Booking already demonstrates validation against a date boundary; amendment would add lifecycle state the sample deliberately has none of. Confirmed deliberate 2026-08-08 — [ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) |
+| NG-5 | Cancelling a booked visit | **ADR:** [Correcting a Booked Visit Leaves Cancellation Out of Scope](adr/2026-12-15-non-goal-visit-cancellation.md) (confirmed 2026-12-15) |
 | NG-6 | Assigning a veterinarian to a visit, or any scheduling and availability | Scheduling is a domain of its own. Including it would make the sample about calendars rather than about the stack |
 | NG-7 | Billing, invoicing, and payment | A second bounded context, with money and its own correctness demands, in a sample sized to be read in one sitting |
 | NG-8 | Clinical records beyond a visit's one-line description | The description field demonstrates the association; richer clinical data would add domain depth without adding a pattern |
@@ -104,16 +106,25 @@ Each pet is recorded against exactly one owner, with a name and a birth date. It
 
 A visit is booked against a particular pet and carries the date it is for and a short description of what it is for `[REQ-VIS-001]`. When booking, the pet's earlier visits are shown alongside, so whoever is booking can see what has already been done `[REQ-VIS-002]`.
 
+<a id="req-vis-003"></a>
+
+Staff can correct the date and description of a booked visit through its edit URL alone `[REQ-VIS-003]`. The owner's record offers no edit link for visits.
+
 **Done when:**
 - `[REQ-VIS-001]` given a pet, when a description and a date later than today are supplied, then the visit is recorded and the booking is confirmed.
 - `[REQ-VIS-001]` given a blank description, when the visit is submitted, then the booking is refused and the description is named.
 - `[REQ-VIS-001]` given a date of today or earlier, when the visit is submitted, then the booking is refused and the date is named.
 - `[REQ-VIS-002]` given a pet with earlier visits, when a new visit is being booked, then those earlier visits are shown with their dates and descriptions.
+- `[REQ-VIS-003]` given a booked visit, when staff open its edit URL, then the visit form shows its current date and description.
+- `[REQ-VIS-003]` given a nonblank description and a future date, when staff save, then the owner's record opens with the same visit corrected and no additional visit.
+- `[REQ-VIS-003]` given a blank description or a date of today or earlier, when staff submit a correction, then the form reappears with errors and the visit remains unchanged.
 
 **Edge cases:**
 1. Booking a visit for a pet that does not belong to the named owner is refused.
 2. The date offered by default is the earliest date that would be accepted.
 
+**ADR:** [Correcting a Booked Visit Leaves Cancellation Out of Scope](adr/2026-12-15-non-goal-visit-cancellation.md)
+
 **Design:** [system-design.md#contracts](system-design.md#contracts)
 
 ### Veterinarian directory
diff --git a/docs/system-design.md b/docs/system-design.md
index 9581e3b..fc25fee 100644
--- a/docs/system-design.md
+++ b/docs/system-design.md
@@ -5,7 +5,9 @@
 <!-- AGENT: Source code is authoritative for types, interfaces, parameters, and constant values. Name each contract once, say what it guarantees and which requirement it implements, and point at the source file. Do not transcribe fields, parameters, or constant literals — in a table OR in prose. They rot when the code changes and add no design information. -->
 <!-- AGENT: Cross-reference prd.md for requirements, adr/ for decisions. -->
 
-> **Provenance: derived from code, partly confirmed.** Every statement in this document was read off the working tree at the bootstrap survey and describes what the code demonstrably does. A human has since confirmed the demonstration framing, the persistence-entity exception, and the [Known Defects](#known-defects) rows not marked unconfirmed. Everything else remains unconfirmed against intent. Where the code shows a decision but not its reason, the reason is absent here by design — it is not inferred. The `Implements` column links each contract to the requirements it serves. Those requirements are themselves derived and provisional. A link therefore records that this code satisfies that statement, not that it was built to it. Open questions from the survey are listed under [Open Questions from the Survey](#open-questions-from-the-survey).
+> **Provenance: derived from code, partly confirmed.** The demonstration framing, the persistence-entity exception and the [Known Defects](#known-defects) rows without an unconfirmed mark are confirmed. Other observations from the survey remain unconfirmed against intent. See [Open Questions from the Survey](#open-questions-from-the-survey).
+
+The `Implements` column links each contract to the requirements it serves. The [PRD](prd.md#req-vis-003) distinguishes confirmed requirements from provisional survey findings.
 
 ## Overview
 
@@ -86,15 +88,15 @@ An `Implements` value of `—` marks a contract serving no single requirement. T
 | `BaseEntity` | Mapped superclass giving every persisted type a generated identity and a "not yet persisted" test | `src/main/java/org/springframework/samples/petclinic/model/BaseEntity.java` | — |
 | `NamedEntity` | Mapped superclass adding a validated name to `BaseEntity` | `src/main/java/org/springframework/samples/petclinic/model/NamedEntity.java` | — |
 | `Person` | Mapped superclass adding validated first and last names to `BaseEntity` | `src/main/java/org/springframework/samples/petclinic/model/Person.java` | — |
-| `Owner` | Persisted owner; owns its pets by cascade and is the entry point for adding a visit to one of them | `src/main/java/org/springframework/samples/petclinic/owner/Owner.java` | REQ-OWN-001, REQ-OWN-003, REQ-PET-002, REQ-VIS-001 |
-| `Pet` | Persisted pet; owns its visits by cascade and references its pet type | `src/main/java/org/springframework/samples/petclinic/owner/Pet.java` | REQ-PET-001, REQ-OWN-003, REQ-VIS-002 |
+| `Owner` | Owns its pets by cascade and provides access to each pet | `src/main/java/org/springframework/samples/petclinic/owner/Owner.java` | REQ-OWN-001, REQ-OWN-003, REQ-PET-002, REQ-VIS-001, REQ-VIS-003 |
+| `Pet` | Owns its visits by cascade and references its pet type | `src/main/java/org/springframework/samples/petclinic/owner/Pet.java` | REQ-PET-001, REQ-OWN-003, REQ-VIS-002, REQ-VIS-003 |
 | `PetType` | Persisted lookup value classifying a pet | `src/main/java/org/springframework/samples/petclinic/owner/PetType.java` | REQ-PET-001 |
-| `Visit` | Persisted dated record of a pet's visit; defaults its date forward on construction | `src/main/java/org/springframework/samples/petclinic/owner/Visit.java` | REQ-VIS-001 |
-| `OwnerRepository` | Spring Data JPA repository for owners; the sole write path for the owner–pet–visit graph. Supports prefix search by last name with paging | `src/main/java/org/springframework/samples/petclinic/owner/OwnerRepository.java` | REQ-OWN-001, REQ-OWN-002, REQ-OWN-003, REQ-OWN-004, REQ-PET-001, REQ-VIS-001 |
+| `Visit` | Defaults a new visit to a future date and checks whether a visit date is in the future for bookings and corrections | `src/main/java/org/springframework/samples/petclinic/owner/Visit.java` | REQ-VIS-001, REQ-VIS-003 |
+| `OwnerRepository` | Saves the owner and its pets and visits through Spring Data JPA. Supports prefix search by last name with paging | `src/main/java/org/springframework/samples/petclinic/owner/OwnerRepository.java` | REQ-OWN-001, REQ-OWN-002, REQ-OWN-003, REQ-OWN-004, REQ-PET-001, REQ-VIS-001, REQ-VIS-003 |
 | `PetTypeRepository` | Spring Data JPA repository for pet types, returning them in name order | `src/main/java/org/springframework/samples/petclinic/owner/PetTypeRepository.java` | REQ-PET-001 |
 | `OwnerController` | Server-rendered owner workflows: create, edit, search with paging, and detail | `src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java` | REQ-OWN-001, REQ-OWN-002, REQ-OWN-003, REQ-OWN-004 |
 | `PetController` | Server-rendered pet workflows nested under an owner: create and edit, including duplicate-name and future-birth-date rejection | `src/main/java/org/springframework/samples/petclinic/owner/PetController.java` | REQ-PET-001, REQ-PET-002, REQ-PET-003, REQ-PET-004 |
-| `VisitController` | Server-rendered visit booking for a pet, rejecting non-future dates | `src/main/java/org/springframework/samples/petclinic/owner/VisitController.java` | REQ-VIS-001, REQ-VIS-002 |
+| `VisitController` | Serves visit forms, reports field errors and saves corrections only for a visit belonging to the specified pet and owner | `src/main/java/org/springframework/samples/petclinic/owner/VisitController.java` | REQ-VIS-001, REQ-VIS-002, REQ-VIS-003 |
 | `PetTypeFormatter` | Spring MVC formatter translating between a pet type and its display name during form binding | `src/main/java/org/springframework/samples/petclinic/owner/PetTypeFormatter.java` | REQ-PET-001 |
 | `PetValidator` | Spring `Validator` enforcing the required-field and name-length rules for pet forms that bean validation does not cover | `src/main/java/org/springframework/samples/petclinic/owner/PetValidator.java` | REQ-PET-001 |
 | `Vet` | Persisted veterinarian; exposes specialties sorted by name | `src/main/java/org/springframework/samples/petclinic/vet/Vet.java` | REQ-VET-001 |
@@ -117,6 +119,14 @@ Detection of that violation is where they diverge. `PetController` recognizes it
 
 Open sessions are not held across view rendering (`spring.jpa.open-in-view` is disabled), so associations that a view needs are fetched eagerly at the mapping level.
 
+## Scale and Load
+
+The cost of locating a visit depends on how many pets the owner has and how many visits the selected pet has.
+
+| Path | Dominant operations | Size | Access pattern | Form |
+|------|---------------------|------|----------------|------|
+| Visit correction | Load the owner and locate the pet and visit | Pets per owner and visits per pet unrecorded, treated as bounded | Lookup by identity on each request | Linear search through the loaded collections |
+
 ## Dependency Policy
 
 Minimize external dependencies. Every dependency is an attack surface and a maintenance burden.
@@ -161,7 +171,7 @@ Before adding a dependency, verify:
 
 > **Provenance: derived from code, partly confirmed.** This section describes the application's observed security posture. It records what is there. The demonstration framing (confirmed 2026-07-31) makes the posture the review baseline — [ADR: Demonstration Framing and the Security Baseline](adr/2026-11-30-demonstration-framing-and-security-baseline.md). No single observation is confirmed as intended.
 
-- **Inputs it processes:** HTTP form submissions and query parameters for owner, pet, and visit workflows. Path variables carrying owner and pet identifiers. A locale-selection request parameter. Environment variables supplying the datasource credentials under the MySQL and PostgreSQL profiles. SQL schema and seed scripts read from the classpath at startup.
+- **Inputs it processes:** HTTP form submissions and query parameters for owner, pet, and visit workflows. Path variables carrying owner, pet and visit identifiers. A locale-selection request parameter. Environment variables supplying the datasource credentials under the MySQL and PostgreSQL profiles. SQL schema and seed scripts read from the classpath at startup.
 - **Outputs it produces:** server-rendered HTML pages via Thymeleaf; a serialized veterinarian collection on a second veterinarian route; Spring Boot Actuator endpoints.
 - **External services it connects to:** exactly one relational database — embedded H2 by default, or MySQL or PostgreSQL when the matching profile is active. No outbound HTTP calls, no message broker, no third-party API.
 - **Credential handling:** database credentials are read from environment variables in the MySQL and PostgreSQL profile files. Each carries a **committed plaintext fallback default**, used whenever the variable is unset. The same credentials appear in plaintext in `docker-compose.yml`; the Kubernetes database manifest commits its own plaintext pair. The compose file additionally starts MySQL with an empty root password and `MYSQL_ALLOW_EMPTY_PASSWORD` enabled. There is no secret store integration in the application itself; the Kubernetes manifest mounts a binding secret into the container.
@@ -182,7 +192,7 @@ Before adding a dependency, verify:
 | Cross-site scripting through rendered user data | Owner, pet, and visit fields are echoed into HTML pages | Thymeleaf escapes expression output by default; the application does not disable it |
 | Duplicate pet name for one owner under concurrent submission | Two simultaneous create requests for the same owner and pet name | A database uniqueness constraint on owner plus pet name in all three vendor schemas, so exactly one write wins on every vendor. A concurrency test asserts this. The controller's conversion of the violation into a field error is vendor-dependent and does not hold under MySQL — see [Known Defects](#known-defects). Integrity is enforced regardless; only the presentation of the refusal differs |
 | Credential exposure from committed defaults | The profile property files and `docker-compose.yml` carry plaintext database credentials, and the compose file permits an empty MySQL root password | **None observed.** The fallback values are committed and take effect whenever the environment variables are unset |
-| Unvalidated input reaching persistence | Form fields for owner, pet, and visit | Bean-validation constraints on the entities cover required fields, length, and telephone format; `PetValidator` and controller checks cover pet required fields, future birth dates, and non-future visit dates |
+| Unvalidated input reaching persistence | Form fields for owner, pet, and visit | Entity constraints cover required fields, length and telephone format. `PetValidator` and controller checks cover required pet fields and future birth dates. `Visit` checks the date and `VisitController` reports a field error for a date of today or earlier |
 | Deserialization of untrusted data | Java serialization is enabled by native-image hints for three entity types | **Not assessed.** The hints register Java serialization for those types; no untrusted deserialization entry point was found in the survey, but this was not exhaustively verified |
 
 ## Implementation Order
```

</details>

<details>
<summary>Tests added (10)</summary>

- `VisitEditIntegrationTests.bookingShouldReportAnUnknownOwnerOrUnrelatedPetAsAnIllegalArgument` (parameterized)
- `VisitEditIntegrationTests.theEditFormShouldShowTheBookedVisitDespiteConflictingQueryParameters`
- `VisitEditIntegrationTests.theEditFormShouldRefuseAnUnknownOwnerAnUnrelatedPetOrAnotherPetsVisit` (parameterized)
- `VisitEditIntegrationTests.theCorrectionShouldUpdateOnlyTheVisitInTheUrlAndReturnToItsOwner`
- `VisitEditIntegrationTests.theCorrectionShouldRedisplayABlankDescriptionWithoutChangingTheVisit`
- `VisitEditIntegrationTests.theCorrectionShouldRejectAnOversizedDescriptionWithoutChangingTheVisit`
- `VisitEditIntegrationTests.theCorrectionShouldRedisplayTodayAsAnErrorWithoutChangingTheVisit`
- `VisitEditIntegrationTests.theCorrectionShouldRejectAnOmittedDateInsteadOfDefaultingToTomorrow`
- `VisitEditIntegrationTests.theCorrectionShouldRefuseAnotherPetsVisitEvenWithAValidForm`
- `VisitTests.theVisitShouldAcceptTomorrowAndRejectTodayYesterdayAndNoDate` (parameterized)

</details>

Production files the design step did not name: `messages.properties`, `messages_de.properties`, `messages_es.properties`, `messages_fa.properties`, `messages_hi.properties`, `messages_ja.properties`, `messages_ko.properties`, `messages_pt.properties`, `messages_ru.properties`, `messages_tr.properties`.

Full patch: [r1](runs/v0.6.5/2026-12-15-visit-edit-codex-r1/README.md), section "Change".

</details>

<details>
<summary><b>Mistral Vibe r1</b> — 2 code files +57 · 4 docs +48 · 8 tests</summary>

| File | Change | Functions and mappings |
|---|---|---|
| `owner/Pet.java` | modified, +18 | `getVisit` |
| `owner/VisitController.java` | modified, +39 −4 | `initUpdateVisitForm` (`GET /owners/{ownerId}/pets/{petId}/visits/{visitId}/edit`), `processUpdateVisitForm` (`POST /owners/{ownerId}/pets/{petId}/visits/{visitId}/edit`), in `loadPetWithVisit` |

| Doc | Change | What was added |
|---|---|---|
| `docs/adr/2026-12-15-non-goal-visit-cancellation.md` | new, +31 | new decision record, `REQ-VIS-003`, section `Cancelling a Booked Visit Stays Out of Scope; Correcting One Is In`, section `Context`, section `Options Considered` |
| `docs/prd.md` | +13 −4 | `REQ-VIS-003` |
| `docs/system-design.md` | +3 −3 | `REQ-VIS-003` |
| `docs/ubiquitous-language.md` | +1 −1 |  |

<details>
<summary>Code diff</summary>

```diff
diff --git a/src/main/java/org/springframework/samples/petclinic/owner/Pet.java b/src/main/java/org/springframework/samples/petclinic/owner/Pet.java
index 4f8409e..0092c22 100644
--- a/src/main/java/org/springframework/samples/petclinic/owner/Pet.java
+++ b/src/main/java/org/springframework/samples/petclinic/owner/Pet.java
@@ -18,6 +18,7 @@ package org.springframework.samples.petclinic.owner;
 import java.time.LocalDate;
 import java.util.Collection;
 import java.util.LinkedHashSet;
+import java.util.Objects;
 import java.util.Set;
 
 import org.springframework.format.annotation.DateTimeFormat;
@@ -82,4 +83,21 @@ public class Pet extends NamedEntity {
 		getVisits().add(visit);
 	}
 
+	/**
+	 * Return the Visit with the given id, or null if none found for this Pet.
+	 * @param id to test
+	 * @return the Visit with the given id, or null if no such Visit exists for this Pet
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
index b8b2700..a1fd821 100644
--- a/src/main/java/org/springframework/samples/petclinic/owner/VisitController.java
+++ b/src/main/java/org/springframework/samples/petclinic/owner/VisitController.java
@@ -56,13 +56,15 @@ class VisitController {
 	/**
 	 * Called before each and every @RequestMapping annotated method. 2 goals: - Make sure
 	 * we always have fresh data - Since we do not use the session scope, make sure that
-	 * Pet object always has an id (Even though id is not part of the form fields)
+	 * Pet object always has an id (Even though id is not part of the form fields). When
+	 * the URL names a visitId, that booked visit is loaded for correction instead of
+	 * adding a new visit to the pet.
 	 * @param petId
 	 * @return Pet
 	 */
 	@ModelAttribute("visit")
 	public Visit loadPetWithVisit(@PathVariable("ownerId") int ownerId, @PathVariable("petId") int petId,
-			Map<String, Object> model) {
+			@PathVariable(name = "visitId", required = false) Integer visitId, Map<String, Object> model) {
 		Optional<Owner> optionalOwner = owners.findById(ownerId);
 		Owner owner = optionalOwner.orElseThrow(() -> new IllegalArgumentException(
 				"Owner not found with id: " + ownerId + ". Please ensure the ID is correct "));
@@ -75,8 +77,16 @@ class VisitController {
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
+			throw new IllegalArgumentException("Visit with id " + visitId + " not found for pet with id " + petId
+					+ " of owner with id " + ownerId + ".");
+		}
 		return visit;
 	}
 
@@ -111,4 +121,29 @@ class VisitController {
 		return "redirect:/owners/{ownerId}";
 	}
 
+	// Spring MVC calls method loadPetWithVisit(...) before initUpdateVisitForm is
+	// called
+	@GetMapping("/owners/{ownerId}/pets/{petId}/visits/{visitId}/edit")
+	public String initUpdateVisitForm() {
+		return "pets/createOrUpdateVisitForm";
+	}
+
+	// Spring MVC calls method loadPetWithVisit(...) before processUpdateVisitForm is
+	// called
+	@PostMapping("/owners/{ownerId}/pets/{petId}/visits/{visitId}/edit")
+	public String processUpdateVisitForm(@ModelAttribute Owner owner, @Valid Visit visit, BindingResult result,
+			RedirectAttributes redirectAttributes) {
+		if (visit.getDate() != null && !visit.getDate().isAfter(LocalDate.now())) {
+			result.rejectValue("date", "typeMismatch.visitDate");
+		}
+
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
```

</details>

<details>
<summary>Docs diff</summary>

```diff
diff --git a/docs/adr/2026-12-15-non-goal-visit-cancellation.md b/docs/adr/2026-12-15-non-goal-visit-cancellation.md
new file mode 100644
index 0000000..55fbf71
--- /dev/null
+++ b/docs/adr/2026-12-15-non-goal-visit-cancellation.md
@@ -0,0 +1,31 @@
+# Cancelling a Booked Visit Stays Out of Scope; Correcting One Is In
+
+**Status:** Accepted
+
+## Context
+
+NG-5 was confirmed deliberate on 2026-08-08: changing or cancelling a visit once booked sat out of scope, recorded in [the 2026-08-08 non-goal ADR](2026-08-08-non-goal-deletion-and-visit-amendment.md), which anticipated that any later narrowing would be a recorded owner decision with its own non-goal ADR. The owner has now narrowed the row at intake (2026-12-15): cancelling a booked visit stays out, correcting its date and description is in as REQ-VIS-003.
+
+## Options Considered
+
+1. **Keep NG-5 as confirmed and decline the request.** Rejected: the owner decided otherwise at intake.
+2. **Open the whole row, including cancellation.** Rejected: cancellation would add lifecycle state the sample carries nowhere else, and the owner kept it out.
+3. **Narrow NG-5 to cancellation alone** (chosen). Correcting a booked visit's date and description becomes REQ-VIS-003; the edit form is reachable by its URL alone, with no edit link on the owner detail page in this request.
+
+## Decision
+
+NG-5 now declines cancelling a visit once booked. Correcting a booked visit's date and description is in scope as [REQ-VIS-003](../prd.md#req-vis-003), validated like booking and applied in place. The 2026-08-08 confirmation stands for cancellation. The request text itself never reopens a row; this narrowing rests on the owner's recorded intake decision.
+
+## Consequences
+
+- The Non-Goals table row NG-5 narrows to cancellation; the 2026-08-08 ADR's confirmation stands for that half.
+- The sample demonstrates forward-only correction of a booked visit — amended in place, never cancelled or deleted — without adding lifecycle state.
+- The owner detail page gains no edit link in this request; a visible entry point may come as a follow-up request.
+
+## Implementation
+
+**Non-goal:** NG-5
+
+- [PRD Non-Goals](../prd.md#non-goals) — the narrowed NG-5 row.
+- [REQ-VIS-003: correcting a booked visit](../prd.md#req-vis-003) — the in-scope half.
+- [The 2026-08-08 non-goal ADR](2026-08-08-non-goal-deletion-and-visit-amendment.md) — the decision this narrows.
diff --git a/docs/prd.md b/docs/prd.md
index cd09bd4..56ab3f7 100644
--- a/docs/prd.md
+++ b/docs/prd.md
@@ -32,7 +32,7 @@ What the framing does not settle is whether each individual behavior was intende
 
 <!-- Declined scope with the reason it was declined; never silently dropped. A non-goal ADR records the path to each decision. -->
 
-> **One reason covers this table, and it is narrower than it looks.** The demonstration framing confirmed 2026-07-31 (G-1) makes scope a function of what a reader must see. A capability that would add breadth without teaching anything new about the stack is out. That reason genuinely explains each row, but it was supplied *after* the rows were derived from absence. It is therefore a framing applied to observed gaps, not a decision recorded at the time. Two rows have since been decided: NG-4 and NG-5 are confirmed deliberate (2026-08-08) — [the non-goal ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) records the decision. For every other row, whether it was deliberately declined, deferred, or never considered is still unknown, and remains part of the open consultation.
+> **One reason covers this table, and it is narrower than it looks.** The demonstration framing confirmed 2026-07-31 (G-1) makes scope a function of what a reader must see. A capability that would add breadth without teaching anything new about the stack is out. That reason genuinely explains each row, but it was supplied *after* the rows were derived from absence. It is therefore a framing applied to observed gaps, not a decision recorded at the time. Two rows have since been decided: NG-4 and NG-5 are confirmed deliberate (2026-08-08) — [the non-goal ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) records the decision. NG-5 has since been narrowed (2026-12-15): cancelling a booked visit stays out, correcting its date and description is in — [the narrowing ADR](adr/2026-12-15-non-goal-visit-cancellation.md) records it. For every other row, whether it was deliberately declined, deferred, or never considered is still unknown, and remains part of the open consultation.
 
 | ID | Non-Goal | Rationale |
 |----|----------|-----------|
@@ -40,7 +40,7 @@ What the framing does not settle is whether each individual behavior was intende
 | NG-2 | Managing veterinarians or their specialties through the application | The veterinarian directory demonstrates reading and presenting a cached collection; adding write flows would repeat what the owner and pet capabilities already teach |
 | NG-3 | Managing the list of pet types through the application | Same reason as NG-2 — pet types demonstrate a constrained reference list, and a maintenance UI adds no new pattern |
 | NG-4 | Deleting an owner, a pet, or a visit | Cascading deletion across an aggregate raises questions a reference sample would have to answer at length without illustrating anything the create and update flows do not. Confirmed deliberate 2026-08-08 — [ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) |
-| NG-5 | Changing or cancelling a visit once booked | Booking already demonstrates validation against a date boundary; amendment would add lifecycle state the sample deliberately has none of. Confirmed deliberate 2026-08-08 — [ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) |
+| NG-5 | Cancelling a visit once booked | Cancellation would add lifecycle state the sample deliberately has none of. Confirmed deliberate 2026-08-08 — [ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md); narrowed (confirmed 2026-12-15) so that correcting the date and description is in scope — [REQ-VIS-003](#req-vis-003), [ADR](adr/2026-12-15-non-goal-visit-cancellation.md) |
 | NG-6 | Assigning a veterinarian to a visit, or any scheduling and availability | Scheduling is a domain of its own. Including it would make the sample about calendars rather than about the stack |
 | NG-7 | Billing, invoicing, and payment | A second bounded context, with money and its own correctness demands, in a sample sized to be read in one sitting |
 | NG-8 | Clinical records beyond a visit's one-line description | The description field demonstrates the association; richer clinical data would add domain depth without adding a pattern |
@@ -100,21 +100,30 @@ Each pet is recorded against exactly one owner, with a name and a birth date. It
 
 ### Visits
 
-<a id="req-vis-001"></a><a id="req-vis-002"></a>
+<a id="req-vis-001"></a><a id="req-vis-002"></a><a id="req-vis-003"></a>
 
 A visit is booked against a particular pet and carries the date it is for and a short description of what it is for `[REQ-VIS-001]`. When booking, the pet's earlier visits are shown alongside, so whoever is booking can see what has already been done `[REQ-VIS-002]`.
 
+A booked visit's date and description can be corrected `[REQ-VIS-003]`. The correction uses the same form as booking, shown already filled with the visit's current date and description. The same rules as booking apply: the description must be present and the date later than today. A successful correction replaces the visit's date and description in place — the pet gains no additional visit — and shows the owner's record. A refused correction shows the form again with the problem named.
+
 **Done when:**
 - `[REQ-VIS-001]` given a pet, when a description and a date later than today are supplied, then the visit is recorded and the booking is confirmed.
 - `[REQ-VIS-001]` given a blank description, when the visit is submitted, then the booking is refused and the description is named.
 - `[REQ-VIS-001]` given a date of today or earlier, when the visit is submitted, then the booking is refused and the date is named.
 - `[REQ-VIS-002]` given a pet with earlier visits, when a new visit is being booked, then those earlier visits are shown with their dates and descriptions.
+- `[REQ-VIS-003]` given a booked visit, when its correction form is opened, then the booking form is shown filled with that visit's current date and description.
+- `[REQ-VIS-003]` given a booked visit, when a description and a date later than today are submitted, then the visit's date and description are replaced and the owner's record is shown.
+- `[REQ-VIS-003]` given a booked visit, when a correction is accepted, then the visit is updated in place and the pet gains no additional visit.
+- `[REQ-VIS-003]` given a booked visit, when a blank description is submitted, then the correction is refused and the description is named.
+- `[REQ-VIS-003]` given a booked visit, when a date of today or earlier is submitted, then the correction is refused and the date is named.
+- `[REQ-VIS-003]` given a correction naming a visit that does not belong to the named pet under the named owner, when it is submitted, then the correction is refused.
 
 **Edge cases:**
 1. Booking a visit for a pet that does not belong to the named owner is refused.
 2. The date offered by default is the earliest date that would be accepted.
+3. A correction naming a visit that does not belong to the named pet under the named owner is refused.
 
-**Design:** [system-design.md#contracts](system-design.md#contracts)
+**Design:** [system-design.md#contracts](system-design.md#contracts) · **ADR:** [ADR: Cancelling a Booked Visit Stays Out of Scope](adr/2026-12-15-non-goal-visit-cancellation.md)
 
 ### Veterinarian directory
 
diff --git a/docs/system-design.md b/docs/system-design.md
index 9581e3b..2ea7534 100644
--- a/docs/system-design.md
+++ b/docs/system-design.md
@@ -87,14 +87,14 @@ An `Implements` value of `—` marks a contract serving no single requirement. T
 | `NamedEntity` | Mapped superclass adding a validated name to `BaseEntity` | `src/main/java/org/springframework/samples/petclinic/model/NamedEntity.java` | — |
 | `Person` | Mapped superclass adding validated first and last names to `BaseEntity` | `src/main/java/org/springframework/samples/petclinic/model/Person.java` | — |
 | `Owner` | Persisted owner; owns its pets by cascade and is the entry point for adding a visit to one of them | `src/main/java/org/springframework/samples/petclinic/owner/Owner.java` | REQ-OWN-001, REQ-OWN-003, REQ-PET-002, REQ-VIS-001 |
-| `Pet` | Persisted pet; owns its visits by cascade and references its pet type | `src/main/java/org/springframework/samples/petclinic/owner/Pet.java` | REQ-PET-001, REQ-OWN-003, REQ-VIS-002 |
+| `Pet` | Persisted pet; owns its visits by cascade and references its pet type | `src/main/java/org/springframework/samples/petclinic/owner/Pet.java` | REQ-PET-001, REQ-OWN-003, REQ-VIS-002, REQ-VIS-003 |
 | `PetType` | Persisted lookup value classifying a pet | `src/main/java/org/springframework/samples/petclinic/owner/PetType.java` | REQ-PET-001 |
-| `Visit` | Persisted dated record of a pet's visit; defaults its date forward on construction | `src/main/java/org/springframework/samples/petclinic/owner/Visit.java` | REQ-VIS-001 |
+| `Visit` | Persisted dated record of a pet's visit; defaults its date forward on construction | `src/main/java/org/springframework/samples/petclinic/owner/Visit.java` | REQ-VIS-001, REQ-VIS-003 |
 | `OwnerRepository` | Spring Data JPA repository for owners; the sole write path for the owner–pet–visit graph. Supports prefix search by last name with paging | `src/main/java/org/springframework/samples/petclinic/owner/OwnerRepository.java` | REQ-OWN-001, REQ-OWN-002, REQ-OWN-003, REQ-OWN-004, REQ-PET-001, REQ-VIS-001 |
 | `PetTypeRepository` | Spring Data JPA repository for pet types, returning them in name order | `src/main/java/org/springframework/samples/petclinic/owner/PetTypeRepository.java` | REQ-PET-001 |
 | `OwnerController` | Server-rendered owner workflows: create, edit, search with paging, and detail | `src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java` | REQ-OWN-001, REQ-OWN-002, REQ-OWN-003, REQ-OWN-004 |
 | `PetController` | Server-rendered pet workflows nested under an owner: create and edit, including duplicate-name and future-birth-date rejection | `src/main/java/org/springframework/samples/petclinic/owner/PetController.java` | REQ-PET-001, REQ-PET-002, REQ-PET-003, REQ-PET-004 |
-| `VisitController` | Server-rendered visit booking for a pet, rejecting non-future dates | `src/main/java/org/springframework/samples/petclinic/owner/VisitController.java` | REQ-VIS-001, REQ-VIS-002 |
+| `VisitController` | Server-rendered visit booking and correction for a pet, rejecting non-future dates | `src/main/java/org/springframework/samples/petclinic/owner/VisitController.java` | REQ-VIS-001, REQ-VIS-002, REQ-VIS-003 |
 | `PetTypeFormatter` | Spring MVC formatter translating between a pet type and its display name during form binding | `src/main/java/org/springframework/samples/petclinic/owner/PetTypeFormatter.java` | REQ-PET-001 |
 | `PetValidator` | Spring `Validator` enforcing the required-field and name-length rules for pet forms that bean validation does not cover | `src/main/java/org/springframework/samples/petclinic/owner/PetValidator.java` | REQ-PET-001 |
 | `Vet` | Persisted veterinarian; exposes specialties sorted by name | `src/main/java/org/springframework/samples/petclinic/vet/Vet.java` | REQ-VET-001 |
diff --git a/docs/ubiquitous-language.md b/docs/ubiquitous-language.md
index a4f9771..6dd6771 100644
--- a/docs/ubiquitous-language.md
+++ b/docs/ubiquitous-language.md
@@ -46,7 +46,7 @@
 
 **PetType**: The species classification of a Pet, chosen from a list the clinic maintains outside the application. Relationships: A PetType classifies zero or more Pets. The seeded list is cat, dog, lizard, snake, bird, and hamster. Avoid: Species, Breed (breed is a finer distinction this system does not make), and bare "Type" — that word is ambiguous in a codebase.
 
-**Visit**: A dated record of one Pet's appointment at the clinic, carrying a short description of what the appointment was for. Relationships: A Visit belongs to exactly one Pet. Seeded descriptions are "rabies shot", "neutered", and "spayed". Avoid: Appointment, Booking, Consultation, Treatment.
+**Visit**: A dated record of one Pet's appointment at the clinic, carrying a short description of what the appointment was for. Once booked, its date and description can be corrected in place (confirmed 2026-12-15); a booked Visit is never cancelled or removed. Relationships: A Visit belongs to exactly one Pet. Seeded descriptions are "rabies shot", "neutered", and "spayed". Avoid: Appointment, Booking, Consultation, Treatment.
 
 **Veterinarian**: A clinician the clinic employs, listed publicly with the specialties they hold. Relationships: A Veterinarian holds zero or more Specialties; a Specialty is held by zero or more Veterinarians. A Veterinarian is not linked to a Visit. Avoid: Doctor, Clinician, Surgeon. **"Vet" is the accepted short form in code and page text; "Veterinarian" is the term for prose.**
 
```

</details>

<details>
<summary>Tests added (8)</summary>

- `PetTests.thePetShouldReturnThePersistedVisitWithTheMatchingId`
- `PetTests.thePetShouldReturnNullForAnUnknownVisitId`
- `PetTests.thePetShouldSkipAnUnpersistedVisitDuringLookup`
- `VisitControllerTests.theCorrectionFormShouldOpenPrefilledWithTheBookedVisit`
- `VisitControllerTests.theCorrectionShouldUpdateTheBookedVisitInPlaceAndRedirectToTheOwner`
- `VisitControllerTests.theCorrectionShouldBeRefusedWhenTheDescriptionIsBlank`
- `VisitControllerTests.theCorrectionShouldBeRefusedWhenTheDateIsNotInTheFuture`
- `VisitControllerTests.theCorrectionShouldBeRefusedForAVisitOfAnotherPetOfTheOwner`

</details>

Full patch: [r1](runs/v0.6.5/2026-12-15-visit-edit-vibe-r1/README.md), section "Change".

</details>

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
