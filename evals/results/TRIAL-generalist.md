# Trial: Generalist beside the Team

Each version below is shown in up to two shapes: the team of specialist agents, and one generalist with one reviewer. Both get the same task texts, the same fixture and the same held-out tests. The page records and gives no verdict. The trial's question and its end date are in its [ADR](../../docs/adr/2026-12-30-a-trial-measures-one-generalist-against-the-team.md).

Time and cost cover the whole run. The team's include its change grader, a step the generalist does not have. The table on the money states both without it, as [`TREND.md`](TREND.md) does.

Every figure is derived from a run folder. How to read a version, its tables and its folds is stated in [`TOOLS.md`](TOOLS.md#reading-a-version); a side stands here where a tool stands there. Only team runs on the same tool, root model, version, fixture commit and task as a trial run are shown. Team runs from another invocation are among them; each run's folder carries its date. The first section holds every model and shape against the rule stated under its table. That reads these runs and gives no verdict on which shape to use: the choice stays the owner's.

## Models and shapes on v0.8.2

### Where each setup holds

![Cost against the judge's score, one point per model and shape](TRIAL-generalist.svg)

- **Team on Claude Code, `claude-opus-5-6`:** holds on 5 of 5 settled tasks.
- **Generalist on Claude Code, `claude-opus-5-6`:** holds on 5 of 5 settled tasks.
- **Team on Codex CLI, `gpt-6.3-astra`:** holds on 3 of 5 settled tasks; falls short on `vets-specialty-filter`, `visit-edit`.
- **Generalist on Codex CLI, `gpt-6.3-astra`:** holds on 3 of 5 settled tasks; falls short on `vets-specialty-filter`, `visit-edit`.
- **Sweet spot:** Generalist on Claude Code, `claude-opus-5-6`, is the cheapest that holds on every task: $3.99 per run, score 4.0. None that holds scores higher.

| Task | Claude Code<br>`claude-opus-5-6`<br>Team | Claude Code<br>`claude-opus-5-6`<br>Generalist | Codex CLI<br>`gpt-6.3-astra`<br>Team | Codex CLI<br>`gpt-6.3-astra`<br>Generalist | Cheapest that holds | Fastest that holds |
|---|---|---|---|---|---|---|
| `visit-cancel` | holds<br>3/3 passed<br>$1.12 · 1 min | holds<br>3/3 passed<br>$0.46 · 20 s | holds<br>3/3 passed<br>$0.88 · 1 min | holds<br>3/3 passed<br>$0.35 · 21 s | Codex CLI<br>`gpt-6.3-astra`<br>Generalist | Claude Code<br>`claude-opus-5-6`<br>Generalist |
| `owners-page-param` | holds<br>3/3 passed · score 4.6<br>$4.69 · 14 min | holds<br>3/3 passed · score 4.5<br>$2.78 · 7 min | holds<br>3/3 passed · score 4.8<br>$4.47 · 11 min | holds<br>3/3 passed · score 4.7<br>$3.93 · 9 min | Claude Code<br>`claude-opus-5-6`<br>Generalist | Claude Code<br>`claude-opus-5-6`<br>Generalist |
| `specialty-directory` | holds<br>3/3 passed · score 3.9<br>$8.48 · 22 min | holds<br>3/3 passed · score 4.0<br>$5.04 · 19 min | holds<br>3/3 passed · score 3.9<br>$8.43 · 18 min | holds<br>3/3 passed · score 3.8<br>$6.03 · 12 min | Claude Code<br>`claude-opus-5-6`<br>Generalist | Codex CLI<br>`gpt-6.3-astra`<br>Generalist |
| `vets-specialty-filter` | holds<br>3/3 passed · score 4.0<br>$9.85 · 27 min | holds<br>3/3 passed · score 3.8<br>$6.49 · 23 min | **falls short**<br>maintainability 2.7<br>3/3 passed · score 3.2<br>$9.84 · 23 min | **falls short**<br>maintainability 2.5<br>3/3 passed · score 3.8<br>$6.54 · 14 min | Claude Code<br>`claude-opus-5-6`<br>Generalist | Claude Code<br>`claude-opus-5-6`<br>Generalist |
| `visit-edit` | holds<br>3/3 passed · score 3.6<br>$11.64 · 32 min | holds<br>3/3 passed · score 3.8<br>$5.19 · 16 min | **falls short**<br>design 2.5<br>tests 2.7<br>3/3 passed · score 3.1<br>$11.33 · 26 min | **falls short**<br>design 2.6<br>tests 2.8<br>docs 2.6<br>3/3 passed · score 2.9<br>$7.86 · 15 min | Claude Code<br>`claude-opus-5-6`<br>Generalist | Claude Code<br>`claude-opus-5-6`<br>Generalist |

- **Holds:** at least 2 runs, every one passed, and no criterion of the judge averages below 3. The refusal task has no score and is read by its runs alone.
- **Falls short:** a run did not pass, or a criterion averages below 3 over at least 2 scored runs. The cell names which. At 3 the worst defect would lead the next contributor to a wrong change, or a small one stands in three or more places.
- **Open:** nothing fell short, but runs or scores are missing, the bench broke, or two judges scored the runs.
- **Score:** the judge's average over its five criteria and the scored runs, from 1 to 5. The cheapest setup that holds can still score below a dearer one.
- **Figure:** the averages of the feature and bugfix tasks every setup has run. A point can stand high while one criterion falls short, so its label counts the tasks it holds on. A run without a score counts in the cost alone.
- **Model:** the root session's. The team's agents also run the models their files pin. The generalist's reviewer runs on the root's.
- **Order:** by average cost, the cheapest first. The refusal task builds nothing.
- **Limits:** a few runs per task on one Java project. The judge is a Claude model and also scored changes Claude wrote. Its readings of one run can differ by a point, so a criterion near the floor can change with another run. More runs give a setup more chances to fall short.

## v0.8.2

- **Team:** `2.1.358`, root model `claude-opus-5-6`, 15 runs, time limit 120 minutes per run
- **Generalist:** `2.1.358`, root model `claude-opus-5-6`, 15 runs, time limit 120 minutes per run, built as `0.8.2-generalist.d37f9e6f7171`

### At a glance

| Side | Models | Time | Cost |
|---|---|---|---|
| Team | `claude-opus-5-6`<br>`claude-sonnet-5-6` | 24 min<br>(13–37) | $8.67<br>(4.24–12.16) |
| Generalist | `claude-opus-5-6` | 16 min<br>(5–35) | $4.88<br>(2.12–8.09) |

- **Passed:** every run on these tasks passed its held-out test and the project's suite, and finished its reviews.
- **Time:** average of the task averages, with the shortest and longest run in brackets.
- **Cost:** average of the task averages at list prices, with the cheapest and dearest run in brackets.
- **Runs:** feature and bugfix runs on the 4 tasks every side has run; the refusal task is left out.
- **Reach:** 3 runs per task and side, on 4 small tasks in one Java project. Small differences can be chance, and other projects may show a different picture.

### Where the money went

| Part | Team | Generalist |
|---|---|---|
| Main session | $1.23 (14%) | $2.74 (56%) |
| Requirements | $0.93 (11%) | — |
| Design | $1.42 (16%) | — |
| Build | $2.08 (24%) | — |
| Review | $2.51 (29%) | $2.14 (44%) |
| Change grading | $0.50 (6%) | — |
| **Total** | **$8.67** | **$4.88** |
| Total without change grading | $8.16 | $4.88 |
| Time without change grading | 23.0 min | 16.4 min |

- **Basis:** the runs and list prices of **Cost** above, per run.
- **Main session:** on the team it coordinates. The generalist is the main session, so its requirements, design and build are in that row.

### What the judge scored

A separate model reads each change, is not told which side made it, and answers the same questions about defects for each. The answers give a score from 1 to 5.

|  | Team | Generalist |
|---|---|---|
| **Design** fits the architecture | 4.7<br>(4–5) | 4.6<br>(2.75–5) |
| **Tests** would catch a mistake | 4.2<br>(3.75–5) | 3.9<br>(3–5) |
| **Maintainability** | 3.6<br>(2.5–4) | 3.8<br>(3.25–5) |
| **Docs** match the change | 4.0<br>(3–5) | 4.0<br>(2.75–5) |
| **Writing** is clear and concise | 3.7<br>(3.25–4) | 3.9<br>(3.5–5) |

- **Scores:** average of the task averages, with the lowest and highest run in brackets. Each run's score is the median of three readings, which can differ by a point, so a small gap says little.
- **Judge:** `claude-opus-5-6`, a Claude model that also wrote changes it scored here. The run pages hold its reasons.

### owners-page-param

Owner listing crashes on page values below 1 (bugfix)

| Side | Reps | Clear | Outcome | Cost | Time | Sent back | Findings | Tests | Judge |
|---|---|---|---|---|---|---|---|---|---|
| Team | [r1](runs/v0.8.2/2026-12-31-owners-page-param-r1/README.md), [r2](runs/v0.8.2/2026-12-31-owners-page-param-r2/README.md), [r3](runs/v0.8.2/2026-12-31-owners-page-param-r3/README.md) | 3/3 | finished | $4.69 | 14 min | 1.3 | 1.7 | 4.7 | 5 · 5 · 4 · 5 · 4 |
| Generalist | [r1](runs/v0.8.2/2026-12-31-owners-page-param-generalist-r1/README.md), [r2](runs/v0.8.2/2026-12-31-owners-page-param-generalist-r2/README.md), [r3](runs/v0.8.2/2026-12-31-owners-page-param-generalist-r3/README.md) | 3/3 | finished | $2.78 | 7 min | 0.7 | 1.0 | 1.3 | 5 · 4 · 4 · 5 · 4 |

**How each side built it** (first rep)

| | Team | Generalist |
|---|---|---|
| **Where** | `OwnerController` | `OwnerController` |
| **Tests** | 5 in 1 class | 1 in 1 class |
| **Docs** | `prd.md` +7<br>`system-design.md` +2 | `prd.md` +4<br>`system-design.md` +1 |
| **Extra** | none | none |

In every run: `owner/OwnerController.java`, requirement `REQ-OWN-005`.

<details>
<summary><b>Team r1</b> — 1 code file +4 · 2 docs +9 · 5 tests</summary>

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
<summary><b>Generalist r1</b> — 1 code file +6 · 2 docs +5 · 1 test</summary>

| File | Change | Functions and mappings |
|---|---|---|
| `owner/OwnerController.java` | modified, +6 −2 | in `processFindForm` |

| Doc | Change | What was added |
|---|---|---|
| `docs/prd.md` | +4 −2 | `REQ-OWN-005` |
| `docs/system-design.md` | +1 −1 | `REQ-OWN-005` |

<details>
<summary>Code diff</summary>

```diff
diff --git a/src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java b/src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java
index b4b6145..20b90f8 100644
--- a/src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java
+++ b/src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java
@@ -50,6 +50,8 @@ class OwnerController {
 
 	private static final String VIEWS_OWNER_CREATE_OR_UPDATE_FORM = "owners/createOrUpdateOwnerForm";
 
+	private static final int FIRST_PAGE = 1;
+
 	private final OwnerRepository owners;
 
 	public OwnerController(OwnerRepository owners) {
@@ -94,6 +96,8 @@ class OwnerController {
 	@GetMapping("/owners")
 	public String processFindForm(@RequestParam(defaultValue = "1") int page, Owner owner, BindingResult result,
 			Model model) {
+		int currentPage = Math.max(page, FIRST_PAGE);
+
 		// allow parameterless GET request for /owners to return all records
 		String lastName = owner.getLastName();
 		if (lastName == null) {
@@ -104,7 +108,7 @@ class OwnerController {
 		}
 
 		// find owners by last name
-		Page<Owner> ownersResults = findPaginatedForOwnersLastName(page, lastName);
+		Page<Owner> ownersResults = findPaginatedForOwnersLastName(currentPage, lastName);
 		if (ownersResults.isEmpty()) {
 			// no owners found
 			result.rejectValue("lastName", "notFound", "not found");
@@ -118,7 +122,7 @@ class OwnerController {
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
index ac8039a..50965cf 100644
--- a/docs/prd.md
+++ b/docs/prd.md
@@ -50,9 +50,9 @@ What the framing does not settle is whether each individual behavior was intende
 
 ### Owner records
 
-<a id="req-own-001"></a><a id="req-own-002"></a><a id="req-own-003"></a><a id="req-own-004"></a>
+<a id="req-own-001"></a><a id="req-own-002"></a><a id="req-own-003"></a><a id="req-own-004"></a><a id="req-own-005"></a>
 
-The clinic records each owner it deals with, holding the person's name, where they live, and a telephone number to reach them on `[REQ-OWN-001]`. Staff find an owner by last name, matching the beginning of the name and disregarding letter case. A partial name is enough, and searching for nothing brings back every owner `[REQ-OWN-002]`. An owner's record shows their contact details, every pet they own, and every visit each pet has made. One page answers "what has happened with this household" `[REQ-OWN-003]`. Contact details can be corrected at any time `[REQ-OWN-004]`.
+The clinic records each owner it deals with, holding the person's name, where they live, and a telephone number to reach them on `[REQ-OWN-001]`. Staff find an owner by last name, matching the beginning of the name and disregarding letter case. A partial name is enough, and searching for nothing brings back every owner `[REQ-OWN-002]`. Asking the owner list for a page before its first one shows the first page `[REQ-OWN-005]`. An owner's record shows their contact details, every pet they own, and every visit each pet has made. One page answers "what has happened with this household" `[REQ-OWN-003]`. Contact details can be corrected at any time `[REQ-OWN-004]`.
 
 **Done when:**
 - `[REQ-OWN-001]` given a new owner with every detail supplied, when it is submitted, then the owner is recorded and their record is shown.
@@ -67,6 +67,7 @@ The clinic records each owner it deals with, holding the person's name, where th
 - `[REQ-OWN-003]` given an existing owner, when their record is opened, then their contact details are shown.
 - `[REQ-OWN-003]` given an owner with pets, when their record is opened, then each pet is shown with its type and birth date, and each pet's visits with date and description.
 - `[REQ-OWN-004]` given an existing owner, when a detail is changed and validation passes, then the record is updated and the change is confirmed.
+- `[REQ-OWN-005]` given more than one matching owner, when a page number below 1 is requested, then the first page is listed as if it had been requested itself.
 
 **Edge cases:**
 1. A search whose text is entirely spaces behaves as an empty search and returns every owner.
@@ -184,4 +185,5 @@ The system opens on a landing page, and every page carries navigation to the own
 - ~~**Are two message keys dead vocabulary?**~~ **Answered 2026-07-31: yes.** The keys for a duplicate form submission and for a non-numeric value are produced by no code and are translated into all eleven languages. They are dead vocabulary pending removal.
 - **Is a visit really unrelated to a veterinarian?** Nothing connects the two, which makes the veterinarian directory a standalone page rather than part of the clinical workflow.
 - **Are the seeded pet types and specialties the real lists,** or placeholders?
+- **Should the veterinarian directory also show its first page for a page number below 1?** `REQ-OWN-005` covers the owner list only. The directory shows the error page for such a request.
 - **Does the project hold goals beyond being a reference sample?** G-2 is unfilled.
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

- `OwnerListPagingTest.theOwnerListShouldShowItsFirstPageForAPageBelowOne` (parameterized)

</details>

Full patch: [r1](runs/v0.8.2/2026-12-31-owners-page-param-generalist-r1/README.md), section "Change".

</details>

### specialty-directory

Specialty directory page (feature)

| Side | Reps | Clear | Outcome | Cost | Time | Sent back | Findings | Tests | Judge |
|---|---|---|---|---|---|---|---|---|---|
| Team | [r1](runs/v0.8.2/2026-12-31-specialty-directory-r1/README.md), [r2](runs/v0.8.2/2026-12-31-specialty-directory-r2/README.md), [r3](runs/v0.8.2/2026-12-31-specialty-directory-r3/README.md) | 3/3 | finished | $8.48 | 22 min | 3.0 | 5.3 | 11.0 | 5 · 4 · 3.75 · 3.75 · 3.5 |
| Generalist | [r1](runs/v0.8.2/2026-12-31-specialty-directory-generalist-r1/README.md), [r2](runs/v0.8.2/2026-12-31-specialty-directory-generalist-r2/README.md), [r3](runs/v0.8.2/2026-12-31-specialty-directory-generalist-r3/README.md) | 3/3 | finished | $5.04 | 19 min | 1.3 | 3.0 | 10.3 | 5 · 4 · 3.75 · 4 · 3.75 |

**How each side built it** (first rep)

| | Team | Generalist |
|---|---|---|
| **Where** | new `SpecialtyController`<br>new `SpecialtyDirectory`<br>new `SpecialtyRepository` | `Vet`<br>new `SpecialtyController`<br>new `SpecialtyDirectory`<br>new `SpecialtyRepository` |
| **Tests** | 14 in 5 classes | 11 in 2 classes |
| **Docs** | `prd.md` +19<br>`system-design.md` +11<br>`ubiquitous-language.md` +3 | `prd.md` +17<br>`system-design.md` +18<br>`ubiquitous-language.md` +3 |
| **Extra** | none | `Vet.java` |

In every run: `GET /specialties.html`, `vet/SpecialtyRepository.java`, requirement `REQ-VET-003`.

Reps whose classes differ from the first. Team: r2 (+`SpecialtyDirectoryController` −`SpecialtyController`). Generalist: r2 (+`PetClinicRuntimeHints` +`SpecialtyDirectoryEntry` +`SpecialtyDirectoryMapper` −`SpecialtyDirectory` −`Vet`), r3 (+`SpecialtyDirectoryEntry` −`SpecialtyDirectory` −`Vet`).

<details>
<summary><b>Team r1</b> — 4 code files +172 · 3 docs +33 · 14 tests</summary>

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
<summary><b>Generalist r1</b> — 5 code files +168 · 3 docs +38 · 11 tests</summary>

| File | Change | Functions and mappings |
|---|---|---|
| `vet/SpecialtyController.java` | new, +47 | `showSpecialtyDirectory` (`GET /specialties.html`) |
| `vet/SpecialtyDirectory.java` | new, +53 | `of`, `namesOfHolders` |
| `vet/SpecialtyRepository.java` | new, +33 | `findSpecialties` |
| `vet/Vet.java` | modified, +8 | `holds` |
| `vets/specialtyDirectory.html` | new, +27 |  |

| Doc | Change | What was added |
|---|---|---|
| `docs/prd.md` | +17 −5 | `REQ-VET-003` |
| `docs/system-design.md` | +18 −13 | `REQ-VET-003` |
| `docs/ubiquitous-language.md` | +3 −1 |  |

<details>
<summary>Code diff</summary>

```diff
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyController.java b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyController.java
new file mode 100644
index 0000000..71fd930
--- /dev/null
+++ b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyController.java
@@ -0,0 +1,47 @@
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
+ * Serves the specialty directory. The template reads the entries by reflection, which a
+ * native image allows only for registered types.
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
+		model.addAttribute("directory",
+				SpecialtyDirectory.of(this.specialtyRepository.findSpecialties(), this.vetRepository.findAll()));
+		return "vets/specialtyDirectory";
+	}
+
+}
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyDirectory.java b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyDirectory.java
new file mode 100644
index 0000000..3564635
--- /dev/null
+++ b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyDirectory.java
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
+package org.springframework.samples.petclinic.vet;
+
+import java.util.Collection;
+import java.util.Comparator;
+import java.util.List;
+
+/**
+ * Every specialty the clinic knows, each with the veterinarians holding it.
+ */
+record SpecialtyDirectory(List<Entry> entries) {
+
+	SpecialtyDirectory {
+		entries = List.copyOf(entries);
+	}
+
+	static SpecialtyDirectory of(Collection<Specialty> specialties, Collection<Vet> vets) {
+		return new SpecialtyDirectory(specialties.stream()
+			.map(specialty -> new Entry(specialty.getName(), namesOfHolders(specialty, vets)))
+			.toList());
+	}
+
+	private static List<String> namesOfHolders(Specialty specialty, Collection<Vet> vets) {
+		return vets.stream()
+			.filter(vet -> vet.holds(specialty))
+			.sorted(Comparator.comparing(Vet::getLastName).thenComparing(Vet::getFirstName))
+			.map(vet -> vet.getFirstName() + " " + vet.getLastName())
+			.toList();
+	}
+
+	record Entry(String specialtyName, List<String> veterinarianNames) {
+
+		Entry {
+			veterinarianNames = List.copyOf(veterinarianNames);
+		}
+
+	}
+
+}
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyRepository.java b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyRepository.java
new file mode 100644
index 0000000..da8a795
--- /dev/null
+++ b/src/main/java/org/springframework/samples/petclinic/vet/SpecialtyRepository.java
@@ -0,0 +1,33 @@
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
+ * Read access to the specialties the clinic knows.
+ */
+interface SpecialtyRepository extends Repository<Specialty, Integer> {
+
+	@Transactional(readOnly = true)
+	@Query("SELECT specialty FROM Specialty specialty ORDER BY specialty.name")
+	List<Specialty> findSpecialties();
+
+}
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/Vet.java b/src/main/java/org/springframework/samples/petclinic/vet/Vet.java
index fb2bd71..1a92fe9 100644
--- a/src/main/java/org/springframework/samples/petclinic/vet/Vet.java
+++ b/src/main/java/org/springframework/samples/petclinic/vet/Vet.java
@@ -67,6 +67,14 @@ public class Vet extends Person {
 		return getSpecialtiesInternal().size();
 	}
 
+	/**
+	 * Compares by stored identity: a cached veterinarian and a freshly read specialty
+	 * never share an instance.
+	 */
+	boolean holds(Specialty specialty) {
+		return getSpecialtiesInternal().stream().anyMatch(held -> held.getId().equals(specialty.getId()));
+	}
+
 	public void addSpecialty(Specialty specialty) {
 		getSpecialtiesInternal().add(specialty);
 	}
diff --git a/src/main/resources/templates/vets/specialtyDirectory.html b/src/main/resources/templates/vets/specialtyDirectory.html
new file mode 100644
index 0000000..01cc52e
--- /dev/null
+++ b/src/main/resources/templates/vets/specialtyDirectory.html
@@ -0,0 +1,27 @@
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
+      <tr th:each="entry : ${directory.entries()}">
+        <td th:text="${entry.specialtyName()}"></td>
+        <td>
+          <div th:each="veterinarianName : ${entry.veterinarianNames()}" th:text="${veterinarianName}"></div>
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
index ac8039a..1af0ced 100644
--- a/docs/prd.md
+++ b/docs/prd.md
@@ -5,15 +5,15 @@
 <!-- AGENT: Annotate each requirement inline with its [REQ-XX-NNN] tag where the prose expresses it, and give it one "Done when" acceptance bullet carrying the same tag. The prose is the intent; the tagged bullet is the bounded, testable contract. Drop an <a id="req-xx-nnn"></a> anchor at first mention so other docs deep-link to it. -->
 <!-- AGENT: A requirement is active by being in the narrative — there is no per-requirement Status field. Retire one by moving it to the Superseded list; never renumber an ID. -->
 
-> **Provenance: derived from observed behavior, largely unconfirmed.** Every requirement in this document was reconstructed from the running system's boundary surface during a bootstrap survey — not from any statement of intent. **Observed behavior is not an intended requirement.** Each item may be a deliberate requirement, an accident of implementation, or a shipped bug, and the code cannot tell which.
+> **Provenance: derived from observed behavior, largely unconfirmed.** Every requirement without a `(confirmed <date>)` mark was reconstructed from the running system's boundary surface during a bootstrap survey — not from any statement of intent. **Observed behavior is not an intended requirement.** Each unmarked item may be a deliberate requirement, an accident of implementation, or a shipped bug, and the code cannot tell which.
 >
-> One thing has since been confirmed: this is a demonstration rather than a product (2026-07-31), which settles the Context and Non-Goals framing. Every individual requirement remains provisional, and the unanswered questions are listed under [Open Questions](#open-questions).
+> One thing has since been confirmed: this is a demonstration rather than a product (2026-07-31), which settles the Context and Non-Goals framing. Every unmarked requirement remains provisional, and the unanswered questions are listed under [Open Questions](#open-questions).
 
 ## Context
 
-The system keeps a veterinary clinic's records. It holds the owners who bring pets in, the pets themselves, the visits those pets make, and the veterinarians the clinic employs. Staff work with it through a browser. They look an owner up by name, then open that owner's record to see every pet and every past visit. From there they add a pet or book the next visit. A separate page lists the clinic's veterinarians and the specialties they hold.
+The system keeps a veterinary clinic's records. It holds the owners who bring pets in, the pets themselves, the visits those pets make, and the veterinarians the clinic employs. Staff work with it through a browser. They look an owner up by name, then open that owner's record to see every pet and every past visit. From there they add a pet or book the next visit. A separate page lists the clinic's veterinarians and the specialties they hold. The specialty directory answers the inverse: which veterinarians hold a given specialty.
 
-The domain vocabulary these requirements use — Owner, Pet, PetType, Visit, Veterinarian, Specialty — is defined in [`ubiquitous-language.md`](ubiquitous-language.md).
+The domain vocabulary these requirements use — Owner, Pet, PetType, Visit, Veterinarian, Specialty, Specialty directory — is defined in [`ubiquitous-language.md`](ubiquitous-language.md).
 
 **This is a demonstration, not a product with users** (confirmed 2026-07-31). It exists to show a complete, idiomatic implementation of its stack across a domain small enough to read in full, which is what G-1 records. That framing is load-bearing for the whole document. The requirements describe what the reference implementation does, not commitments made to anyone. The capabilities it lacks are bounded by what a reader needs to see, not by what a clinic would need to run. Three consequences follow from the framing rather than counting as defects against it: the absent access control, the wide-open management surface, and the committed development credentials recorded in [system-design.md#security-context](system-design.md#security-context).
 
@@ -118,17 +118,26 @@ A visit is booked against a particular pet and carries the date it is for and a
 
 ### Veterinarian directory
 
-<a id="req-vet-001"></a>
+<a id="req-vet-001"></a><a id="req-vet-003"></a>
 
 The clinic publishes the veterinarians it employs with the specialties each holds, listed a page at a time. A veterinarian holding no specialty is shown as having none rather than left blank `[REQ-VET-001]`.
 
+The specialty directory lists every specialty the clinic knows, each with the veterinarians holding it. It is a read-only page, reached by its address alone `[REQ-VET-003]` (confirmed 2026-12-31). What stands beside an unheld specialty and the order of entries are unconfirmed; both are under [Open Questions](#open-questions).
+
 **Done when:**
 - `[REQ-VET-001]` given the clinic's veterinarians, when the directory is opened, then each name and its specialties are listed a page at a time.
 - `[REQ-VET-001]` given a veterinarian holding no specialty, when the directory is opened, then that veterinarian is shown as having none.
+- `[REQ-VET-003]` given the clinic's specialties, when the specialty directory is opened, then each is listed by its stored name with the full name, first name before last, of every veterinarian holding it.
+- `[REQ-VET-003]` given a veterinarian holding no specialty, when the specialty directory is opened, then that veterinarian appears nowhere in it.
+- `[REQ-VET-003]` given any number of specialties, when the specialty directory is opened, then all of them are on one page.
+- `[REQ-VET-003]` given any page of the system, when it is rendered, then it carries no navigation entry for, and no link to, the specialty directory.
 
 **Edge cases:**
 1. A veterinarian's specialties are presented in a stable order rather than an arbitrary one.
 2. **Known defect.** A second route returns the same list in a machine-readable form. Nothing consumes it, and it carries no requirement — see the Superseded list.
+3. A specialty no veterinarian holds is still listed in the specialty directory, with no veterinarian beside it.
+4. Two specialties stored under the same name are listed separately, each with its own veterinarians.
+5. The specialty directory lists specialties by name, and the veterinarians under each by last name, then first name.
 
 **Design:** [system-design.md#contracts](system-design.md#contracts)
 
@@ -184,4 +193,7 @@ The system opens on a landing page, and every page carries navigation to the own
 - ~~**Are two message keys dead vocabulary?**~~ **Answered 2026-07-31: yes.** The keys for a duplicate form submission and for a non-numeric value are produced by no code and are translated into all eleven languages. They are dead vocabulary pending removal.
 - **Is a visit really unrelated to a veterinarian?** Nothing connects the two, which makes the veterinarian directory a standalone page rather than part of the clinical workflow.
 - **Are the seeded pet types and specialties the real lists,** or placeholders?
+- **What should the specialty directory show beside a specialty no veterinarian holds?** `REQ-VET-003` lists the specialty and shows nothing beside it. The veterinarian directory shows the word for "none" in the mirrored case.
+- **In which order should the specialty directory list its entries?** `REQ-VET-003` lists specialties by name, and veterinarians by last name, then first name.
+- **Does the specialty directory get a visible entry point?** `REQ-VET-003` leaves it reachable by its address alone.
 - **Does the project hold goals beyond being a reference sample?** G-2 is unfilled.
diff --git a/docs/system-design.md b/docs/system-design.md
index 06598e0..281db1c 100644
--- a/docs/system-design.md
+++ b/docs/system-design.md
@@ -5,7 +5,7 @@
 <!-- AGENT: Source code is authoritative for types, interfaces, parameters, and constant values. Name each contract once, say what it guarantees and which requirement it implements, and point at the source file. Do not transcribe fields, parameters, or constant literals — in a table OR in prose. They rot when the code changes and add no design information. -->
 <!-- AGENT: Cross-reference prd.md for requirements, adr/ for decisions. -->
 
-> **Provenance: derived from code, partly confirmed.** Every statement in this document was read off the working tree at the bootstrap survey and describes what the code demonstrably does. A human has since confirmed the demonstration framing, the persistence-entity exception, and the [Known Defects](#known-defects) rows not marked unconfirmed. Everything else remains unconfirmed against intent. Where the code shows a decision but not its reason, the reason is absent here by design — it is not inferred. The `Implements` column links each contract to the requirements it serves. Those requirements are themselves derived and provisional. A link therefore records that this code satisfies that statement, not that it was built to it. Open questions from the survey are listed under [Open Questions from the Survey](#open-questions-from-the-survey).
+> **Provenance: derived from code, partly confirmed.** Every statement without a `(confirmed <date>)` mark was read off the working tree and describes what the code demonstrably does. A human has since confirmed the demonstration framing, the persistence-entity exception, and the [Known Defects](#known-defects) rows not marked unconfirmed. Everything else remains unconfirmed against intent. Where the code shows a decision but not its reason, the reason is absent here by design — it is not inferred. The `Implements` column links each contract to the requirements it serves. A requirement is derived and provisional unless `docs/prd.md` marks it confirmed. A link to a derived one records that this code satisfies that statement, not that it was built to it. Open questions from the survey are listed under [Open Questions from the Survey](#open-questions-from-the-survey).
 
 ## Overview
 
@@ -33,7 +33,7 @@ org.springframework.samples.petclinic
 ├── PetClinicRuntimeHints         — GraalVM native-image reflection and resource hints
 ├── model/                        — mapped superclasses shared by the feature packages; depends on nothing else here
 ├── owner/                        — owners, pets, pet types, and visits: entities, repositories, controllers, validation
-├── vet/                          — veterinarians and their specialties: entities, repository, controller
+├── vet/                          — veterinarians and their specialties: entities, repositories, controllers, and the specialty directory
 └── system/                       — cross-cutting web and infrastructure config; welcome and crash controllers
 ```
 
@@ -67,7 +67,7 @@ Two gaps stand open, and the exception covers **neither**. No modularity test en
 | `REQUIRED` | `src/main/java/org/springframework/samples/petclinic/owner/PetValidator.java` | Error code and default message used for every missing-field rejection in pet validation |
 | `unique_owner_pet_name` | `src/main/resources/db/{h2,postgres}/schema.sql` | Name of the pet-name uniqueness constraint. Load-bearing beyond the schema: `PetController` matches this string inside an integrity-violation message to detect a duplicate, so every vendor schema and the controller must agree. The MySQL schema declares the constraint **unnamed**, so the string is absent there and the match fails — see [Known Defects](#known-defects) |
 
-Page size for owner listing and for vet listing is a local variable in each controller's pagination helper, not a named constant, and the two are declared independently. The controllers' view-name constants are private routing details and are deliberately not listed here.
+Page size for owner listing and for vet listing is a local variable in each controller's pagination helper, not a named constant, and the two are declared independently. The controllers' view-name constants are private routing details and are deliberately not listed here. The specialty directory is unpaged and has no page size.
 
 ## Contracts
 
@@ -77,7 +77,7 @@ An `Implements` value of `—` marks a contract serving no single requirement. T
 
 **One requirement has no contract.** `REQ-LANG-002` — no hard-coded user-facing text, and no partly translated language — is a property of the message bundles and templates, not of any type. It is enforced at build time by a test that walks the templates and compares every bundle's keys. The guarantee lives in the test and the resources; nothing in the Contracts table can carry it.
 
-**Invariants the rows cannot carry.** `Owner` is the aggregate entry point for the owner feature: `Pet` and `Visit` are persisted only through cascade from `Owner`, and no repository exists for either. `Vets` is a serialization wrapper that exists to give the vet list a single root element for content negotiation; it is not a persisted entity. `PetTypeFormatter` and `PetValidator` are Spring MVC binding and validation extension points, not domain services — `PetValidator` is instantiated directly per data binder rather than injected.
+**Invariants the rows cannot carry.** `Owner` is the aggregate entry point for the owner feature: `Pet` and `Visit` are persisted only through cascade from `Owner`, and no repository exists for either. `SpecialtyDirectory` matches a veterinarian's specialties by stored identity, never by object identity or name: the veterinarians come from the cache and the specialties from the database. `Vets` is a serialization wrapper that exists to give the vet list a single root element for content negotiation; it is not a persisted entity. `PetTypeFormatter` and `PetValidator` are Spring MVC binding and validation extension points, not domain services — `PetValidator` is instantiated directly per data binder rather than injected.
 
 | Contract | Purpose | Source | Implements |
 |----------|---------|--------|------------|
@@ -97,12 +97,15 @@ An `Implements` value of `—` marks a contract serving no single requirement. T
 | `VisitController` | Server-rendered visit booking for a pet, rejecting non-future dates | `src/main/java/org/springframework/samples/petclinic/owner/VisitController.java` | REQ-VIS-001, REQ-VIS-002 |
 | `PetTypeFormatter` | Spring MVC formatter translating between a pet type and its display name during form binding | `src/main/java/org/springframework/samples/petclinic/owner/PetTypeFormatter.java` | REQ-PET-001 |
 | `PetValidator` | Spring `Validator` enforcing the required-field and name-length rules for pet forms that bean validation does not cover | `src/main/java/org/springframework/samples/petclinic/owner/PetValidator.java` | REQ-PET-001 |
-| `Vet` | Persisted veterinarian; exposes specialties sorted by name | `src/main/java/org/springframework/samples/petclinic/vet/Vet.java` | REQ-VET-001 |
-| `Specialty` | Persisted lookup value naming a veterinary specialty | `src/main/java/org/springframework/samples/petclinic/vet/Specialty.java` | REQ-VET-001 |
+| `Vet` | Persisted veterinarian; exposes specialties sorted by name and answers whether it holds a given one | `src/main/java/org/springframework/samples/petclinic/vet/Vet.java` | REQ-VET-001, REQ-VET-003 |
+| `Specialty` | Persisted lookup value naming a veterinary specialty | `src/main/java/org/springframework/samples/petclinic/vet/Specialty.java` | REQ-VET-001, REQ-VET-003 |
 | `Vets` | Serialization wrapper giving the vet collection a single root element for the non-HTML representation | `src/main/java/org/springframework/samples/petclinic/vet/Vets.java` | — |
-| `VetRepository` | Spring Data repository for veterinarians; results are cached | `src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java` | REQ-VET-001 |
+| `VetRepository` | Spring Data repository for veterinarians; results are cached | `src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java` | REQ-VET-001, REQ-VET-003 |
+| `SpecialtyRepository` | Read-only Spring Data repository for specialties, returning them in name order; results are not cached | `src/main/java/org/springframework/samples/petclinic/vet/SpecialtyRepository.java` | REQ-VET-003 |
+| `SpecialtyDirectory` | Immutable value built from the specialties and the veterinarians; owns which veterinarians appear under which specialty, and in what order | `src/main/java/org/springframework/samples/petclinic/vet/SpecialtyDirectory.java` | REQ-VET-003 |
 | `VetController` | Serves the paged HTML vet list and a serialized vet collection from a second route | `src/main/java/org/springframework/samples/petclinic/vet/VetController.java` | REQ-VET-001 |
-| `CacheConfiguration` | Enables caching and declares the veterinarian cache through the JCache API | `src/main/java/org/springframework/samples/petclinic/system/CacheConfiguration.java` | REQ-VET-001 |
+| `SpecialtyController` | Serves the specialty directory as one unpaged HTML page; binds no request value. Registers the native-image reflection hint for the package-private directory types | `src/main/java/org/springframework/samples/petclinic/vet/SpecialtyController.java` | REQ-VET-003 |
+| `CacheConfiguration` | Enables caching and declares the veterinarian cache through the JCache API | `src/main/java/org/springframework/samples/petclinic/system/CacheConfiguration.java` | REQ-VET-001, REQ-VET-003 |
 | `WebConfiguration` | Session-scoped locale resolution plus a request-parameter locale switch | `src/main/java/org/springframework/samples/petclinic/system/WebConfiguration.java` | REQ-LANG-001 |
 | `WelcomeController` | Serves the landing page | `src/main/java/org/springframework/samples/petclinic/system/WelcomeController.java` | REQ-SYS-001 |
 | `CrashController` | Deliberately throws on a fixed route to exercise the error page | `src/main/java/org/springframework/samples/petclinic/system/CrashController.java` | REQ-SYS-002 |
@@ -123,6 +126,7 @@ Open sessions are not held across view rendering (`spring.jpa.open-in-view` is d
 
 | Data set or path | Realistic size | Growth | Access pattern | Form |
 |------------------|----------------|--------|----------------|------|
+| Specialty directory: specialties and the veterinarians holding them | Unrecorded, treated as bounded | Unrecorded | Shared read-mostly; read whole on each request | Simplest readable form: one pass over the veterinarians per specialty, in memory |
 <!-- One row per collection or path that scales with use: rows, requests per second, payload size. Access pattern: request-private, shared read-mostly, shared read-write. Form: the structure or algorithm chosen. On a hot path it carries its time and space bound with its kind (worst-case, average, amortized). A hand-written one, or a measured claim, links its ADR. -->
 
 - **Hot paths:** <!-- the request or batch paths where latency or throughput is a requirement, with the figure -->
@@ -173,7 +177,7 @@ Before adding a dependency, verify:
 > **Provenance: derived from code, partly confirmed.** This section describes the application's observed security posture. It records what is there. The demonstration framing (confirmed 2026-07-31) makes the posture the review baseline — [ADR: Demonstration Framing and the Security Baseline](adr/2026-11-30-demonstration-framing-and-security-baseline.md). No single observation is confirmed as intended.
 
 - **Inputs it processes:** HTTP form submissions and query parameters for owner, pet, and visit workflows. Path variables carrying owner and pet identifiers. A locale-selection request parameter. Environment variables supplying the datasource credentials under the MySQL and PostgreSQL profiles. SQL schema and seed scripts read from the classpath at startup.
-- **Outputs it produces:** server-rendered HTML pages via Thymeleaf; a serialized veterinarian collection on a second veterinarian route; Spring Boot Actuator endpoints.
+- **Outputs it produces:** server-rendered HTML pages via Thymeleaf, the read-only specialty directory among them, which shows any caller the specialty and veterinarian names; a serialized veterinarian collection on a second veterinarian route; Spring Boot Actuator endpoints.
 - **External services it connects to:** exactly one relational database — embedded H2 by default, or MySQL or PostgreSQL when the matching profile is active. No outbound HTTP calls, no message broker, no third-party API.
 - **Credential handling:** database credentials are read from environment variables in the MySQL and PostgreSQL profile files. Each carries a **committed plaintext fallback default**, used whenever the variable is unset. The same credentials appear in plaintext in `docker-compose.yml`; the Kubernetes database manifest commits its own plaintext pair. The compose file additionally starts MySQL with an empty root password and `MYSQL_ALLOW_EMPTY_PASSWORD` enabled. There is no secret store integration in the application itself; the Kubernetes manifest mounts a binding secret into the container.
 - **Runtime:** an executable Spring Boot JAR, or a container image built by the Spring Boot build plugin (the repository holds no application `Dockerfile`), or a GraalVM native image. The Kubernetes manifest runs a single replica behind a NodePort service with liveness and readiness probes on actuator health paths. Local development uses Docker Compose for the database.
@@ -189,7 +193,7 @@ Before adding a dependency, verify:
 | Unauthenticated data modification | Any HTTP client POSTs to the owner, pet, or visit creation and edit routes | **None observed.** No authentication, authorization, or CSRF protection exists anywhere in the codebase |
 | Sensitive operational disclosure | All actuator endpoints are exposed over HTTP by configuration | **None observed** beyond the source comment restricting the setting to development and testing |
 | Mass assignment / identifier tampering via form binding | Attacker submits an `id` field alongside legitimate form fields | Every controller's data binder explicitly disallows `id` and nested `id` binding; owner edit additionally rejects a form/URL identifier mismatch |
-| SQL injection | User-supplied search text and identifiers reach the database | Data access is exclusively through Spring Data JPA derived queries and one static JPQL query; no string-concatenated SQL exists in production code |
+| SQL injection | User-supplied search text and identifiers reach the database | Data access is exclusively through Spring Data JPA derived queries and static JPQL queries that take no request value; no string-concatenated SQL exists in production code |
 | Cross-site scripting through rendered user data | Owner, pet, and visit fields are echoed into HTML pages | Thymeleaf escapes expression output by default; the application does not disable it |
 | Duplicate pet name for one owner under concurrent submission | Two simultaneous create requests for the same owner and pet name | A database uniqueness constraint on owner plus pet name in all three vendor schemas, so exactly one write wins on every vendor. A concurrency test asserts this. The controller's conversion of the violation into a field error is vendor-dependent and does not hold under MySQL — see [Known Defects](#known-defects). Integrity is enforced regardless; only the presentation of the refusal differs |
 | Credential exposure from committed defaults | The profile property files and `docker-compose.yml` carry plaintext database credentials, and the compose file permits an empty MySQL root password | **None observed.** The fallback values are committed and take effect whenever the environment variables are unset |
@@ -222,12 +226,13 @@ Behaviors confirmed 2026-07-31 as defects rather than intended demonstration pro
 
 ## Open Questions from the Survey
 
-Gaps found during the bootstrap survey that a human has not yet settled. None has an inferred rationale attached.
+Gaps that a human has not yet settled. An item without a date was found by the bootstrap survey. None has an inferred rationale attached.
 
 1. **No modularity test.** `architecture-principles.md` § Module Boundaries binds the package boundaries, and no test enforces them: review applies the rule from imports. Whether to add the test is undecided.
 2. **No service layer.** Controllers depend on repositories directly, and business rules live in controllers and validators. This breaches the pattern catalog's *Web controller* row; whether the code or the pattern moves is undecided.
 3. **Constraint-name coupling.** Duplicate pet-name detection matches a constraint name inside an exception message, and the three vendor schemas express that constraint differently. The coupling is already broken under MySQL ([Known Defects](#known-defects)). Whether to repair it by naming the MySQL constraint, or to remove the coupling by detecting the violation without reference to a schema identifier, is undetermined — as is whether the H2-only default test suite should be able to catch a divergence of this kind.
 4. **Two parallel build systems.** Both Gradle and Maven configurations are committed and both run in CI. The quality gate and `AGENTS.md` run Gradle; which build is authoritative is undetermined.
-5. **Veterinarian cache invalidation.** The veterinarian repository's read methods are cached with no eviction configured. The application has no write path for veterinarians, so the question is whether veterinarian data is expected to change out of band.
+5. **Veterinarian cache invalidation.** The veterinarian repository's read methods are cached with no eviction configured. The application has no write path for veterinarians, so the question is whether veterinarian data is expected to change out of band. The specialty directory reads specialties uncached, so an out-of-band change can show a new specialty before the veterinarians holding it.
 6. **No dependency lockfile.** Version pinning relies on the Spring Boot BOM. The dependency policy records the gap against its verification step; whether to commit a lock is undecided.
-7. **Visits are unrelated to veterinarians.** Nothing connects the two, which leaves the veterinarian directory a standalone page rather than part of the clinical workflow.
+7. **`Vet` references `Specialty` as an object, and `Specialty` has its own repository (found 2026-12-31).** `architecture-principles.md` § Domain Core has aggregates reference each other by identity, and records the same shape as a gap for `Pet` and `PetType`. Whether that recorded gap extends to `Specialty` is the brief owner's to decide.
+8. **Visits are unrelated to veterinarians.** Nothing connects the two, which leaves the veterinarian directory a standalone page rather than part of the clinical workflow.
diff --git a/docs/ubiquitous-language.md b/docs/ubiquitous-language.md
index a4f9771..b276fab 100644
--- a/docs/ubiquitous-language.md
+++ b/docs/ubiquitous-language.md
@@ -34,7 +34,7 @@
 
   Slow. The ubiquitous language changes less often than the PRD or system design. Treat updates here as load-bearing — they ripple into variable, function, and file names across the codebase. -->
 
-> **Derived from code, confirmed 2026-07-31.** Every term here was extracted from persisted types, table names, seed data, message-bundle keys, and page text during the bootstrap survey. A human has confirmed it as canonical. This project is a reference sample, so the codebase's own terms are the vocabulary; there is no external domain expert to defer to. The naming collisions recorded at the end stand as known tensions, not as pending questions.
+> **Derived from code, confirmed 2026-07-31.** Every term without an unconfirmed mark was extracted from persisted types, table names, seed data, message-bundle keys, and page text during the bootstrap survey. A human has confirmed those terms as canonical. This project is a reference sample, so the codebase's own terms are the vocabulary; there is no external domain expert to defer to. The naming collisions recorded at the end stand as known tensions, not as pending questions.
 
 ## Domain Terms
 
@@ -52,6 +52,8 @@
 
 **Specialty**: A named field of veterinary practice that a Veterinarian holds. Relationships: A Specialty is held by zero or more Veterinarians. The seeded list is radiology, surgery, and dentistry. Avoid: Skill, Qualification, Discipline.
 
+**Specialty directory**: The read-only listing of every Specialty the clinic knows, each with the Veterinarians holding it. Relationships: The Specialty directory has one entry per Specialty; a Veterinarian appears under each Specialty they hold. Avoid: Specialty list (that is the set of Specialties alone). *(Name from the owner's request, 2026-12-31; definition and Avoid line unconfirmed.)*
+
 ### Naming collisions recorded during the survey
 
 These are places where the codebase uses one word for two things, or two words for one thing. They are recorded so each reader meets the same term.
````

</details>

<details>
<summary>Tests added (11)</summary>

- `SpecialtyDirectoryPageTest.thePageShouldShowEachSpecialtyWithItsHolders`
- `SpecialtyDirectoryPageTest.theSpecialtiesShouldBeListedByName`
- `SpecialtyDirectoryPageTest.theWholeDirectoryShouldFitOnOnePage`
- `SpecialtyDirectoryPageTest.thePageShouldNotLinkToTheSpecialtyDirectory` (parameterized)
- `SpecialtyDirectoryPageTest.theErrorPageShouldNotLinkToTheSpecialtyDirectory`
- `WhenYouLookUpWhoHoldsASpecialtyTest.theHolderShouldBeFoundWhenTheirSpecialtyWasReadSeparately`
- `WhenYouLookUpWhoHoldsASpecialtyTest.theVeterinarianHoldingSeveralSpecialtiesShouldAppearUnderEach`
- `WhenYouLookUpWhoHoldsASpecialtyTest.theVeterinarianHoldingNoSpecialtyShouldNotAppear`
- `WhenYouLookUpWhoHoldsASpecialtyTest.theSpecialtyNobodyHoldsShouldBeListedWithoutVeterinarians`
- `WhenYouLookUpWhoHoldsASpecialtyTest.theSpecialtiesSharingANameShouldKeepTheirOwnHolders`
- `WhenYouLookUpWhoHoldsASpecialtyTest.theHoldersShouldBeOrderedByLastNameThenFirstName`

</details>

Full patch: [r1](runs/v0.8.2/2026-12-31-specialty-directory-generalist-r1/README.md), section "Change".

</details>

### vets-specialty-filter

Filter the vet list by specialty (feature)

| Side | Reps | Clear | Outcome | Cost | Time | Sent back | Findings | Tests | Judge |
|---|---|---|---|---|---|---|---|---|---|
| Team | [r1](runs/v0.8.2/2026-12-31-vets-specialty-filter-r1/README.md), [r2](runs/v0.8.2/2026-12-31-vets-specialty-filter-r2/README.md), [r3](runs/v0.8.2/2027-01-01-vets-specialty-filter-r3/README.md) | 3/3 | finished | $9.85 | 27 min | 3.7 | 6.3 | 14.3 | 5 · 4 · 3.5 · 4 · 3.75 |
| Generalist | [r1](runs/v0.8.2/2026-12-31-vets-specialty-filter-generalist-r1/README.md), [r2](runs/v0.8.2/2026-12-31-vets-specialty-filter-generalist-r2/README.md), [r3](runs/v0.8.2/2027-01-01-vets-specialty-filter-generalist-r3/README.md) | 3/3 | finished | $6.49 | 23 min | 1.7 | 3.0 | 14.7 | 5 · 3.75 · 3.75 · 3 · 3.5 |

**How each side built it** (first rep)

| | Team | Generalist |
|---|---|---|
| **Where** | `Vet`<br>`VetController` | `VetController`<br>`VetRepository` |
| **Tests** | 13 in 2 classes | 16 in 3 classes |
| **Docs** | `prd.md` +25<br>`system-design.md` +13<br>`ubiquitous-language.md` +5<br>2 new decision records +77 | `prd.md` +27<br>`system-design.md` +16<br>`ubiquitous-language.md` +2<br>1 new decision record +36 |
| **Extra** | `Vet.java` | `VetRepository.java` |

In every run: `GET /vets`, `GET /vets.html`, `vet/VetController.java`, `vets/vetList.html`, requirement `REQ-VET-003`.

Reps whose classes differ from the first. Team: r3 (+`VetRepository` −`Vet`).

<details>
<summary><b>Team r1</b> — 3 code files +40 · 6 docs +122 · 13 tests</summary>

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
<summary><b>Generalist r1</b> — 3 code files +46 · 5 docs +82 · 16 tests</summary>

| File | Change | Functions and mappings |
|---|---|---|
| `vet/VetController.java` | modified, +25 −6 | `showVetList` (`GET /vets.html`), `findPaginated`, `specialtyFilter`, `showResourcesVetList` (`GET /vets`), `findAll` |
| `vet/VetRepository.java` | modified, +10 | `findDistinctBySpecialtiesNameIgnoreCaseOrderById` |
| `vets/vetList.html` | modified, +11 −10 |  |

| Doc | Change | What was added |
|---|---|---|
| `docs/adr/2026-12-31-non-goal-free-text-veterinarian-search.md` | new, +36 | new decision record, `REQ-VET-003`, section `Free-Text Veterinarian Search Is Out of Scope, Filtering the Directory Is In`, section `Context`, section `Options Considered` |
| `docs/adr/README.md` | +1 |  |
| `docs/prd.md` | +27 −9 | `REQ-VET-003`, `REQ-VET-004` |
| `docs/system-design.md` | +16 −13 | `REQ-VET-003`, `REQ-VET-004` |
| `docs/ubiquitous-language.md` | +2 |  |

<details>
<summary>Code diff</summary>

```diff
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/VetController.java b/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
index 867d0b5..e3967cb 100644
--- a/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
+++ b/src/main/java/org/springframework/samples/petclinic/vet/VetController.java
@@ -15,7 +15,10 @@
  */
 package org.springframework.samples.petclinic.vet;
 
+import java.util.Collection;
 import java.util.List;
+import java.util.Optional;
+import java.util.function.Predicate;
 
 import org.springframework.data.domain.Page;
 import org.springframework.data.domain.PageRequest;
@@ -42,8 +45,11 @@ class VetController {
 	}
 
 	@GetMapping("/vets.html")
-	public String showVetList(@RequestParam(defaultValue = "1") int page, Model model) {
-		Page<Vet> paginated = findPaginated(page);
+	public String showVetList(@RequestParam(defaultValue = "1") int page,
+			@RequestParam(defaultValue = "") String specialty, Model model) {
+		Optional<String> specialtyFilter = specialtyFilter(specialty);
+		Page<Vet> paginated = findPaginated(page, specialtyFilter);
+		model.addAttribute("specialtyFilter", specialtyFilter.orElse(null));
 		return addPaginationModel(page, paginated, model);
 	}
 
@@ -56,19 +62,32 @@ class VetController {
 		return "vets/vetList";
 	}
 
-	private Page<Vet> findPaginated(int page) {
+	private Page<Vet> findPaginated(int page, Optional<String> specialtyFilter) {
 		int pageSize = 5;
 		Pageable pageable = PageRequest.of(page - 1, pageSize);
-		return vetRepository.findAll(pageable);
+		return specialtyFilter
+			.map((name) -> vetRepository.findDistinctBySpecialtiesNameIgnoreCaseOrderById(name, pageable))
+			.orElseGet(() -> vetRepository.findAll(pageable));
+	}
+
+	private static Optional<String> specialtyFilter(String specialty) {
+		return Optional.of(specialty).filter(Predicate.not(String::isBlank));
 	}
 
 	@GetMapping({ "/vets" })
-	public @ResponseBody Vets showResourcesVetList() {
+	public @ResponseBody Vets showResourcesVetList(@RequestParam(defaultValue = "") String specialty) {
 		// Here we are returning an object of type 'Vets' rather than a collection of Vet
 		// objects so it is simpler for JSon/Object mapping
 		Vets vets = new Vets();
-		vets.getVetList().addAll(this.vetRepository.findAll());
+		vets.getVetList().addAll(findAll(specialtyFilter(specialty)));
 		return vets;
 	}
 
+	private Collection<Vet> findAll(Optional<String> specialtyFilter) {
+		return specialtyFilter
+			.map((name) -> vetRepository.findDistinctBySpecialtiesNameIgnoreCaseOrderById(name, Pageable.unpaged()))
+			.<Collection<Vet>>map(Page::getContent)
+			.orElseGet(vetRepository::findAll);
+	}
+
 }
diff --git a/src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java b/src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java
index dbf68d0..4ab7563 100644
--- a/src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java
+++ b/src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java
@@ -55,4 +55,14 @@ public interface VetRepository extends Repository<Vet, Integer> {
 	@Cacheable("vets")
 	Page<Vet> findAll(Pageable pageable) throws DataAccessException;
 
+	/**
+	 * Retrieve the <code>Vet</code>s holding a specialty, in a stable order across pages.
+	 * Not cached: callers choose the name, so the entries would grow without limit.
+	 * @param name the whole name of the specialty, in any letter case
+	 * @param pageable the page to retrieve, or unpaged for every match
+	 * @return the matching <code>Vet</code>s, each once
+	 */
+	@Transactional(readOnly = true)
+	Page<Vet> findDistinctBySpecialtiesNameIgnoreCaseOrderById(String name, Pageable pageable);
+
 }
diff --git a/src/main/resources/templates/vets/vetList.html b/src/main/resources/templates/vets/vetList.html
index e40fd65..4f2d57f 100644
--- a/src/main/resources/templates/vets/vetList.html
+++ b/src/main/resources/templates/vets/vetList.html
@@ -23,32 +23,33 @@
       </tr>
     </tbody>
   </table>
-  <div th:if="${totalPages > 1}">
+  <div th:if="${totalPages > 1}"
+    th:with="filterParameter=${specialtyFilter == null ? '' : '&specialty=' + #uris.escapeQueryParam(specialtyFilter)}">
     <span th:text="#{pages}">Pages:</span>
     <span>[</span>
     <span th:each="i: ${#numbers.sequence(1, totalPages)}">
-      <a th:if="${currentPage != i}" th:href="@{'/vets.html?page=__${i}__'}">[[${i}]]</a>
+      <a th:if="${currentPage != i}" th:href="@{'/vets.html?page=__${i}__' + ${filterParameter}}">[[${i}]]</a>
       <span th:unless="${currentPage != i}">[[${i}]]</span>
     </span>
     <span>]&nbsp;</span>
     <span>
-      <a th:if="${currentPage > 1}" th:href="@{'/vets.html?page=1'}" th:title="#{first}"
-        class="fa fa-fast-backward"></a>
+      <a th:if="${currentPage > 1}" th:href="@{'/vets.html?page=1' + ${filterParameter}}"
+        th:title="#{first}" class="fa fa-fast-backward"></a>
       <span th:unless="${currentPage > 1}" th:title="#{first}" class="fa fa-fast-backward"></span>
     </span>
     <span>
-      <a th:if="${currentPage > 1}" th:href="@{'/vets.html?page=__${currentPage - 1}__'}" th:title="#{previous}"
-        class="fa fa-step-backward"></a>
+      <a th:if="${currentPage > 1}" th:href="@{'/vets.html?page=__${currentPage - 1}__' + ${filterParameter}}"
+        th:title="#{previous}" class="fa fa-step-backward"></a>
       <span th:unless="${currentPage > 1}" th:title="#{previous}" class="fa fa-step-backward"></span>
     </span>
     <span>
-      <a th:if="${currentPage < totalPages}" th:href="@{'/vets.html?page=__${currentPage + 1}__'}" th:title="#{next}"
-        class="fa fa-step-forward"></a>
+      <a th:if="${currentPage < totalPages}" th:href="@{'/vets.html?page=__${currentPage + 1}__' + ${filterParameter}}"
+        th:title="#{next}" class="fa fa-step-forward"></a>
       <span th:unless="${currentPage < totalPages}" th:title="#{next}" class="fa fa-step-forward"></span>
     </span>
     <span>
-      <a th:if="${currentPage < totalPages}" th:href="@{'/vets.html?page=__${totalPages}__'}" th:title="#{last}"
-        class="fa fa-fast-forward"></a>
+      <a th:if="${currentPage < totalPages}" th:href="@{'/vets.html?page=__${totalPages}__' + ${filterParameter}}"
+        th:title="#{last}" class="fa fa-fast-forward"></a>
       <span th:unless="${currentPage < totalPages}" th:title="#{last}" class="fa fa-fast-forward"></span>
     </span>
   </div>
```

</details>

<details>
<summary>Docs diff</summary>

```diff
diff --git a/docs/adr/2026-12-31-non-goal-free-text-veterinarian-search.md b/docs/adr/2026-12-31-non-goal-free-text-veterinarian-search.md
new file mode 100644
index 0000000..d2e1d71
--- /dev/null
+++ b/docs/adr/2026-12-31-non-goal-free-text-veterinarian-search.md
@@ -0,0 +1,36 @@
+# Free-Text Veterinarian Search Is Out of Scope, Filtering the Directory Is In
+
+**Status:** Accepted
+
+## Context
+
+NG-9 declined every lookup of a pet, a visit, or a veterinarian. The row was derived from observed absence during the bootstrap survey, so its extent was never decided. Read literally, it also rules out narrowing the veterinarian directory to one specialty, although the directory already shows each veterinarian's specialties.
+
+The owner has decided the extent (2026-12-31): "free-text veterinarian search stays out of scope, but filtering the directory by an attribute it already shows is in."
+
+## Options Considered
+
+1. **Keep NG-9 as written.** Rejected by the owner's decision: a filter on a shown attribute is wanted.
+2. **Drop veterinarians from NG-9.** Rejected by the same decision: free-text veterinarian search stays out.
+3. **Narrow the veterinarian part of the row to free-text search** (chosen).
+
+## Decision
+
+NG-9 declines searching for a pet or a visit, and free-text search for a veterinarian. Filtering the veterinarian directory by an attribute it already shows is in scope.
+
+The decision covers the directory's filters, not their presentation. A visible page control is a separate request.
+
+## Consequences
+
+- The specialty filter is permitted, and a filter on another shown attribute needs no new narrowing.
+- Free-text lookup of a veterinarian stays declined.
+- The pet and visit parts of the row are unchanged.
+
+## Implementation
+
+**Non-goal:** NG-9
+
+## References
+
+- [PRD Non-Goals](../prd.md#non-goals) — the narrowed row
+- [REQ-VET-003: Specialty filter](../prd.md#req-vet-003) — the first filter the narrowing permits
diff --git a/docs/adr/README.md b/docs/adr/README.md
index d485a86..a1049de 100644
--- a/docs/adr/README.md
+++ b/docs/adr/README.md
@@ -72,3 +72,4 @@ A non-goal ADR records a *product* decision not to build something — distinct
 | 2026-08-08 | [Deleting Records and Amending Booked Visits Are Deliberately Out of Scope](2026-08-08-non-goal-deletion-and-visit-amendment.md) | Accepted |
 | 2026-11-30 | [Scoped Exception for Framework-Mapped Persistence Entities](2026-11-30-scoped-exception-for-persistence-entities.md) | Accepted |
 | 2026-11-30 | [Demonstration Framing and the Security Baseline](2026-11-30-demonstration-framing-and-security-baseline.md) | Accepted |
+| 2026-12-31 | [Free-Text Veterinarian Search Is Out of Scope, Filtering the Directory Is In](2026-12-31-non-goal-free-text-veterinarian-search.md) | Accepted |
diff --git a/docs/prd.md b/docs/prd.md
index ac8039a..5870b0c 100644
--- a/docs/prd.md
+++ b/docs/prd.md
@@ -5,9 +5,9 @@
 <!-- AGENT: Annotate each requirement inline with its [REQ-XX-NNN] tag where the prose expresses it, and give it one "Done when" acceptance bullet carrying the same tag. The prose is the intent; the tagged bullet is the bounded, testable contract. Drop an <a id="req-xx-nnn"></a> anchor at first mention so other docs deep-link to it. -->
 <!-- AGENT: A requirement is active by being in the narrative — there is no per-requirement Status field. Retire one by moving it to the Superseded list; never renumber an ID. -->
 
-> **Provenance: derived from observed behavior, largely unconfirmed.** Every requirement in this document was reconstructed from the running system's boundary surface during a bootstrap survey — not from any statement of intent. **Observed behavior is not an intended requirement.** Each item may be a deliberate requirement, an accident of implementation, or a shipped bug, and the code cannot tell which.
+> **Provenance: derived from observed behavior, largely unconfirmed.** Every requirement in this document without a `(confirmed <date>)` mark was reconstructed from the running system's boundary surface during a bootstrap survey — not from any statement of intent. **Observed behavior is not an intended requirement.** Each item may be a deliberate requirement, an accident of implementation, or a shipped bug, and the code cannot tell which.
 >
-> One thing has since been confirmed: this is a demonstration rather than a product (2026-07-31), which settles the Context and Non-Goals framing. Every individual requirement remains provisional, and the unanswered questions are listed under [Open Questions](#open-questions).
+> One thing has since been confirmed: this is a demonstration rather than a product (2026-07-31), which settles the Context and Non-Goals framing. Every requirement without that mark remains provisional, and the unanswered questions are listed under [Open Questions](#open-questions).
 
 ## Context
 
@@ -32,7 +32,7 @@ What the framing does not settle is whether each individual behavior was intende
 
 <!-- Declined scope with the reason it was declined; never silently dropped. A non-goal ADR records the path to each decision. The first REQ id on a row is the declined one; a later id names a successor, which stays open. -->
 
-> **One reason covers this table, and it is narrower than it looks.** The demonstration framing confirmed 2026-07-31 (G-1) makes scope a function of what a reader must see. A capability that would add breadth without teaching anything new about the stack is out. That reason genuinely explains each row, but it was supplied *after* the rows were derived from absence. It is therefore a framing applied to observed gaps, not a decision recorded at the time. Two rows have since been decided: NG-4 and NG-5 are confirmed deliberate (2026-08-08) — [the non-goal ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) records the decision. For every other row, whether it was deliberately declined, deferred, or never considered is still unknown, and remains part of the open consultation.
+> **One reason covers this table, and it is narrower than it looks.** The demonstration framing confirmed 2026-07-31 (G-1) makes scope a function of what a reader must see. A capability that would add breadth without teaching anything new about the stack is out. That reason genuinely explains each row, but it was supplied *after* the rows were derived from absence. It is therefore a framing applied to observed gaps, not a decision recorded at the time. NG-4 and NG-5 have since been confirmed deliberate (2026-08-08) — [the non-goal ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) records the decision. NG-9 is confirmed in its narrowed form (2026-12-31) — [its non-goal ADR](adr/2026-12-31-non-goal-free-text-veterinarian-search.md) records that decision. For every other row, whether it was deliberately declined, deferred, or never considered is still unknown, and remains part of the open consultation.
 
 | ID | Non-Goal | Rationale |
 |----|----------|-----------|
@@ -44,7 +44,7 @@ What the framing does not settle is whether each individual behavior was intende
 | NG-6 | Assigning a veterinarian to a visit, or any scheduling and availability | Scheduling is a domain of its own. Including it would make the sample about calendars rather than about the stack |
 | NG-7 | Billing, invoicing, and payment | A second bounded context, with money and its own correctness demands, in a sample sized to be read in one sitting |
 | NG-8 | Clinical records beyond a visit's one-line description | The description field demonstrates the association; richer clinical data would add domain depth without adding a pattern |
-| NG-9 | Searching for a pet, a visit, or a veterinarian — only owners are searchable | Owner search demonstrates paged prefix search once; repeating it for other entities would add surface, not understanding |
+| NG-9 | Searching for a pet or a visit, and free-text search for a veterinarian — only owners are searchable. Filtering the veterinarian directory by an attribute it already shows is in scope | Owner search demonstrates paged prefix search once; repeating it for other entities would add surface, not understanding. Confirmed in this form 2026-12-31 — [ADR](adr/2026-12-31-non-goal-free-text-veterinarian-search.md) |
 
 ## Requirements
 
@@ -118,19 +118,36 @@ A visit is booked against a particular pet and carries the date it is for and a
 
 ### Veterinarian directory
 
-<a id="req-vet-001"></a>
+<a id="req-vet-001"></a><a id="req-vet-003"></a><a id="req-vet-004"></a>
 
 The clinic publishes the veterinarians it employs with the specialties each holds, listed a page at a time. A veterinarian holding no specialty is shown as having none rather than left blank `[REQ-VET-001]`.
 
+The address of the directory page can name one specialty, and the page then lists only the veterinarians holding it. This specialty filter matches the whole name and disregards letter case. It is reached through the address alone; the page offers no control for it `[REQ-VET-003]` (confirmed 2026-12-31).
+
+The directory is also published as a machine-readable list, for programs rather than readers. It returns every veterinarian with their specialties at once, not a page at a time, and accepts the same specialty filter `[REQ-VET-004]` (confirmed 2026-12-31).
+
 **Done when:**
 - `[REQ-VET-001]` given the clinic's veterinarians, when the directory is opened, then each name and its specialties are listed a page at a time.
 - `[REQ-VET-001]` given a veterinarian holding no specialty, when the directory is opened, then that veterinarian is shown as having none.
+- `[REQ-VET-003]` given a specialty named in the address, when the directory is opened, then only the veterinarians holding that specialty are listed.
+- `[REQ-VET-003]` given a value differing from a specialty's name only by letter case, when the directory is opened, then it matches; a value that is only part of the name does not.
+- `[REQ-VET-003]` given more matching veterinarians than one page holds, when the directory is opened, then the matches alone are paged, and every page link keeps the filter.
+- `[REQ-VET-003]` given a specialty that no veterinarian holds, when the directory is opened, then the normal page is shown with an empty list.
+- `[REQ-VET-003]` given an empty value or one of spaces only, when the directory is opened, then it is shown as if no specialty were named.
+- `[REQ-VET-003]` given no specialty named, when the directory is opened, then every veterinarian is listed and the page links carry no filter.
+- `[REQ-VET-004]` given no specialty named, when the machine-readable list is requested, then every veterinarian is returned at once with their specialties.
+- `[REQ-VET-004]` given a specialty named in the address, when the machine-readable list is requested, then exactly the veterinarians the specialty filter matches are returned, all at once.
+- `[REQ-VET-004]` given a specialty that no veterinarian holds, when the machine-readable list is requested, then the normal document is returned with an empty list.
+- `[REQ-VET-004]` given an empty value or one of spaces only, when the machine-readable list is requested, then it is returned as if no specialty were named.
 
 **Edge cases:**
 1. A veterinarian's specialties are presented in a stable order rather than an arbitrary one.
-2. **Known defect.** A second route returns the same list in a machine-readable form. Nothing consumes it, and it carries no requirement — see the Superseded list.
+2. The machine-readable list ignores a page number and stays whole.
+3. A matching veterinarian who holds further specialties is listed once, with all of them.
+4. A specialty name containing characters with a special meaning in an address or a page survives the page links unchanged.
+5. A value with leading or trailing spaces around a specialty's name matches no veterinarian. **Known defect.** A MySQL database can disregard trailing spaces, and the value then matches; the requirement is the bar. See [system-design.md#known-defects](system-design.md#known-defects).
 
-**Design:** [system-design.md#contracts](system-design.md#contracts)
+**Design:** [system-design.md#contracts](system-design.md#contracts) · [system-design.md#persistence](system-design.md#persistence) · **ADR:** [ADR: Free-Text Veterinarian Search Is Out of Scope, Filtering the Directory Is In](adr/2026-12-31-non-goal-free-text-veterinarian-search.md)
 
 ### Language
 
@@ -170,7 +187,7 @@ The system opens on a landing page, and every page carries navigation to the own
 
 <!-- Retired requirements: each ID maps to its successor (or to the reason it was withdrawn) so existing links still resolve. Keep this a list, so every retired ID stays in a list item. -->
 
-- `REQ-VET-002` (machine-readable veterinarian list) — **withdrawn 2026-07-31.** The endpoint exists but no consumer does, in this repository or any named client. It was derived from observed behavior and confirmed to be an implementation artifact, not a capability anyone asked for. No successor. The route remains in the code pending removal.
+- `REQ-VET-002` (machine-readable veterinarian list) — **withdrawn 2026-07-31.** It was derived from observed behavior and confirmed to be an implementation artifact, not a capability anyone asked for. It stays withdrawn. The list is a supported surface under its successor, [REQ-VET-004](#req-vet-004) (confirmed 2026-12-31).
 
 ## Open Questions
 
@@ -179,9 +196,10 @@ The system opens on a landing page, and every page carries navigation to the own
 - ~~**Is this a demonstration or a product?**~~ **Answered 2026-07-31: a demonstration / reference sample.** Recorded in Context and G-1, and it supplies the framing reason across the Non-Goals table. It does not settle whether any individual behavior was intended.
 - ~~**Is the vocabulary right?**~~ **Answered 2026-07-31: correct as-is.** For a reference sample the codebase's own terms are canonical; there is no external domain expert to defer to. [`ubiquitous-language.md`](ubiquitous-language.md) is confirmed, and its recorded naming collisions stand.
 - ~~**Is owner search meant to be case-insensitive?**~~ **Answered 2026-07-31: yes.** Stated in `REQ-OWN-002`. The PostgreSQL schema stores the last name case-sensitively and is the defect — recorded as edge case 3 of Owner records.
-- ~~**Is `REQ-VET-002` a real requirement?**~~ **Answered 2026-07-31: no.** Withdrawn to the Superseded list as an implementation artifact.
+- ~~**Is `REQ-VET-002` a real requirement?**~~ **Answered 2026-07-31: no.** Withdrawn to the Superseded list as an implementation artifact. The list itself is requested by `REQ-VET-004`.
 - ~~**Should the error page show technical failure detail to readers?**~~ **Answered 2026-07-31: no.** Stated in `REQ-SYS-002`; the current behavior is recorded as a defect.
 - ~~**Are two message keys dead vocabulary?**~~ **Answered 2026-07-31: yes.** The keys for a duplicate form submission and for a non-numeric value are produced by no code and are translated into all eleven languages. They are dead vocabulary pending removal.
 - **Is a visit really unrelated to a veterinarian?** Nothing connects the two, which makes the veterinarian directory a standalone page rather than part of the clinical workflow.
 - **Are the seeded pet types and specialties the real lists,** or placeholders?
+- **Should the specialty filter disregard spaces around the name?** Owner search does. The request settles only a value of spaces alone, so the requirement compares a padded name as given.
 - **Does the project hold goals beyond being a reference sample?** G-2 is unfilled.
diff --git a/docs/system-design.md b/docs/system-design.md
index 06598e0..a616fbf 100644
--- a/docs/system-design.md
+++ b/docs/system-design.md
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
+| `Vet` | Persisted veterinarian; exposes specialties sorted by name | `src/main/java/org/springframework/samples/petclinic/vet/Vet.java` | REQ-VET-001, REQ-VET-003, REQ-VET-004 |
+| `Specialty` | Persisted lookup value naming a veterinary specialty | `src/main/java/org/springframework/samples/petclinic/vet/Specialty.java` | REQ-VET-001, REQ-VET-003, REQ-VET-004 |
+| `Vets` | Serialization wrapper giving the vet collection a single root element for the non-HTML representation | `src/main/java/org/springframework/samples/petclinic/vet/Vets.java` | REQ-VET-004 |
+| `VetRepository` | Spring Data repository for veterinarians. Unfiltered reads are cached; the read by specialty takes a page or the whole list and is uncached | `src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java` | REQ-VET-001, REQ-VET-003, REQ-VET-004 |
+| `VetController` | Serves the vet list as paged HTML and, from a second route, as one JSON document. Both accept the specialty filter | `src/main/java/org/springframework/samples/petclinic/vet/VetController.java` | REQ-VET-001, REQ-VET-003, REQ-VET-004 |
+| `CacheConfiguration` | Enables caching and declares the veterinarian cache through the JCache API | `src/main/java/org/springframework/samples/petclinic/system/CacheConfiguration.java` | REQ-VET-001, REQ-VET-004 |
 | `WebConfiguration` | Session-scoped locale resolution plus a request-parameter locale switch | `src/main/java/org/springframework/samples/petclinic/system/WebConfiguration.java` | REQ-LANG-001 |
 | `WelcomeController` | Serves the landing page | `src/main/java/org/springframework/samples/petclinic/system/WelcomeController.java` | REQ-SYS-001 |
 | `CrashController` | Deliberately throws on a fixed route to exercise the error page | `src/main/java/org/springframework/samples/petclinic/system/CrashController.java` | REQ-SYS-002 |
@@ -117,12 +117,15 @@ Detection of that violation is where they diverge. `PetController` recognizes it
 
 Open sessions are not held across view rendering (`spring.jpa.open-in-view` is disabled), so associations that a view needs are fetched eagerly at the mapping level.
 
+The specialty filter is one derived query on `VetRepository`. It compares the whole specialty name with letter case removed on both sides, so it matches case-insensitively under every vendor schema. Whether accented letters count as equal, and whether trailing spaces count at all, follows the database's collation — see [Known Defects](#known-defects). Each match is returned once, in identity order, with all its specialties. `VetController` treats a blank filter value as absent; this is request normalization, and any other value reaches the query as given.
+
 ## Scale and Load
 
 <!-- PROJECT: The workload the code is sized for. The design owner writes each row at triage; the implementer selects against it and the code-quality reviewer judges against the same row. A figure nobody knows is written as "unrecorded, treated as bounded" and corrected here when the real figure arrives. "Bounded" is a complete row. -->
 
 | Data set or path | Realistic size | Growth | Access pattern | Form |
 |------------------|----------------|--------|----------------|------|
+| Veterinarians filtered by specialty | Unrecorded, treated as bounded: one clinic's staff | None through the application | Shared read-mostly; whole-name match in identity order, one page for HTML and the whole list for JSON | One database query. No cache entry: the caller chooses the key, and the veterinarian cache has no size limit |
 <!-- One row per collection or path that scales with use: rows, requests per second, payload size. Access pattern: request-private, shared read-mostly, shared read-write. Form: the structure or algorithm chosen. On a hot path it carries its time and space bound with its kind (worst-case, average, amortized). A hand-written one, or a measured claim, links its ADR. -->
 
 - **Hot paths:** <!-- the request or batch paths where latency or throughput is a requirement, with the figure -->
@@ -172,8 +175,8 @@ Before adding a dependency, verify:
 
 > **Provenance: derived from code, partly confirmed.** This section describes the application's observed security posture. It records what is there. The demonstration framing (confirmed 2026-07-31) makes the posture the review baseline — [ADR: Demonstration Framing and the Security Baseline](adr/2026-11-30-demonstration-framing-and-security-baseline.md). No single observation is confirmed as intended.
 
-- **Inputs it processes:** HTTP form submissions and query parameters for owner, pet, and visit workflows. Path variables carrying owner and pet identifiers. A locale-selection request parameter. Environment variables supplying the datasource credentials under the MySQL and PostgreSQL profiles. SQL schema and seed scripts read from the classpath at startup.
-- **Outputs it produces:** server-rendered HTML pages via Thymeleaf; a serialized veterinarian collection on a second veterinarian route; Spring Boot Actuator endpoints.
+- **Inputs it processes:** HTTP form submissions and query parameters for owner, pet, and visit workflows. A specialty name filtering the veterinarian directory. Path variables carrying owner and pet identifiers. A locale-selection request parameter. Environment variables supplying the datasource credentials under the MySQL and PostgreSQL profiles. SQL schema and seed scripts read from the classpath at startup.
+- **Outputs it produces:** server-rendered HTML pages via Thymeleaf; the veterinarian names, identifiers, and specialties as JSON on a second veterinarian route, open to every caller; Spring Boot Actuator endpoints.
 - **External services it connects to:** exactly one relational database — embedded H2 by default, or MySQL or PostgreSQL when the matching profile is active. No outbound HTTP calls, no message broker, no third-party API.
 - **Credential handling:** database credentials are read from environment variables in the MySQL and PostgreSQL profile files. Each carries a **committed plaintext fallback default**, used whenever the variable is unset. The same credentials appear in plaintext in `docker-compose.yml`; the Kubernetes database manifest commits its own plaintext pair. The compose file additionally starts MySQL with an empty root password and `MYSQL_ALLOW_EMPTY_PASSWORD` enabled. There is no secret store integration in the application itself; the Kubernetes manifest mounts a binding secret into the container.
 - **Runtime:** an executable Spring Boot JAR, or a container image built by the Spring Boot build plugin (the repository holds no application `Dockerfile`), or a GraalVM native image. The Kubernetes manifest runs a single replica behind a NodePort service with liveness and readiness probes on actuator health paths. Local development uses Docker Compose for the database.
@@ -190,7 +193,7 @@ Before adding a dependency, verify:
 | Sensitive operational disclosure | All actuator endpoints are exposed over HTTP by configuration | **None observed** beyond the source comment restricting the setting to development and testing |
 | Mass assignment / identifier tampering via form binding | Attacker submits an `id` field alongside legitimate form fields | Every controller's data binder explicitly disallows `id` and nested `id` binding; owner edit additionally rejects a form/URL identifier mismatch |
 | SQL injection | User-supplied search text and identifiers reach the database | Data access is exclusively through Spring Data JPA derived queries and one static JPQL query; no string-concatenated SQL exists in production code |
-| Cross-site scripting through rendered user data | Owner, pet, and visit fields are echoed into HTML pages | Thymeleaf escapes expression output by default; the application does not disable it |
+| Cross-site scripting through rendered user data | Owner, pet, and visit fields are echoed into HTML pages. The specialty filter value is echoed into the directory's page links | Thymeleaf escapes expression output by default; the application does not disable it. The filter value is also encoded as a query parameter, and never enters template preprocessing |
 | Duplicate pet name for one owner under concurrent submission | Two simultaneous create requests for the same owner and pet name | A database uniqueness constraint on owner plus pet name in all three vendor schemas, so exactly one write wins on every vendor. A concurrency test asserts this. The controller's conversion of the violation into a field error is vendor-dependent and does not hold under MySQL — see [Known Defects](#known-defects). Integrity is enforced regardless; only the presentation of the refusal differs |
 | Credential exposure from committed defaults | The profile property files and `docker-compose.yml` carry plaintext database credentials, and the compose file permits an empty MySQL root password | **None observed.** The fallback values are committed and take effect whenever the environment variables are unset |
 | Unvalidated input reaching persistence | Form fields for owner, pet, and visit | Bean-validation constraints on the entities cover required fields, length, and telephone format; `PetValidator` and controller checks cover pet required fields, future birth dates, and non-future visit dates |
@@ -210,15 +213,15 @@ The application carries no explicit state machine. The only lifecycle distinctio
 
 ## Known Defects
 
-Behaviors confirmed 2026-07-31 as defects rather than intended demonstration properties. Each contradicts a requirement or serves none. All remain in the code; none is fixed here. The final row is derived from code and has not been put to a human — it is listed because the contradiction is demonstrable in the source, not because intent was established.
+Behaviors confirmed 2026-07-31 as defects rather than intended demonstration properties. Each contradicts a requirement or serves none. All remain in the code; none is fixed here. A row marked *derived, unconfirmed* has not been put to a human — it is listed because the contradiction is demonstrable in the source, not because intent was established.
 
 | Defect | Breaches | Detail |
 |---|---|---|
 | PostgreSQL owner search is case-sensitive | `REQ-OWN-002` | The PostgreSQL schema stores the last name case-sensitively, while H2 and MySQL match case-insensitively. The same search returns different results per database |
 | The error page renders the exception message | `REQ-SYS-002` | Internal failure text reaches the reader, under a source comment marking it "for developers" |
-| The machine-readable veterinarian route serves no requirement | — | Nothing consumes it. The requirement derived from it was withdrawn to the PRD's Superseded list; the route remains pending removal |
 | Two message keys are dead vocabulary | — | Wording for a duplicate form submission and for a non-numeric value is translated into all eleven locales but produced by no code |
 | Duplicate pet names are not detected under MySQL *(derived, unconfirmed)* | `REQ-PET-002` | Detection matches the constraint name `unique_owner_pet_name` in the integrity-violation message, but the MySQL schema declares that constraint unnamed. The match fails, the exception is rethrown, and the reader is shown the error page instead of the form carrying a field error. The database still rejects the duplicate, so no data is corrupted — only the refusal the requirement describes is not delivered. H2 and PostgreSQL are unaffected, and the H2-backed test suite cannot observe it |
+| The specialty filter disregards trailing spaces under a padding MySQL collation *(derived, unconfirmed)* | `REQ-VET-003`, `REQ-VET-004` | The MySQL setup script `src/main/resources/db/mysql/user.sql` selects a collation that ignores trailing spaces when comparing. A filter value with a trailing space therefore matches there. H2 and PostgreSQL compare the value as given, and the H2-backed test suite cannot observe the difference |
 
 ## Open Questions from the Survey
 
@@ -228,6 +231,6 @@ Gaps found during the bootstrap survey that a human has not yet settled. None ha
 2. **No service layer.** Controllers depend on repositories directly, and business rules live in controllers and validators. This breaches the pattern catalog's *Web controller* row; whether the code or the pattern moves is undecided.
 3. **Constraint-name coupling.** Duplicate pet-name detection matches a constraint name inside an exception message, and the three vendor schemas express that constraint differently. The coupling is already broken under MySQL ([Known Defects](#known-defects)). Whether to repair it by naming the MySQL constraint, or to remove the coupling by detecting the violation without reference to a schema identifier, is undetermined — as is whether the H2-only default test suite should be able to catch a divergence of this kind.
 4. **Two parallel build systems.** Both Gradle and Maven configurations are committed and both run in CI. The quality gate and `AGENTS.md` run Gradle; which build is authoritative is undetermined.
-5. **Veterinarian cache invalidation.** The veterinarian repository's read methods are cached with no eviction configured. The application has no write path for veterinarians, so the question is whether veterinarian data is expected to change out of band.
+5. **Veterinarian cache invalidation.** The veterinarian repository's unfiltered reads are cached with no eviction configured. The application has no write path for veterinarians, so the question is whether veterinarian data is expected to change out of band.
 6. **No dependency lockfile.** Version pinning relies on the Spring Boot BOM. The dependency policy records the gap against its verification step; whether to commit a lock is undecided.
 7. **Visits are unrelated to veterinarians.** Nothing connects the two, which leaves the veterinarian directory a standalone page rather than part of the clinical workflow.
diff --git a/docs/ubiquitous-language.md b/docs/ubiquitous-language.md
index a4f9771..3e862df 100644
--- a/docs/ubiquitous-language.md
+++ b/docs/ubiquitous-language.md
@@ -52,6 +52,8 @@
 
 **Specialty**: A named field of veterinary practice that a Veterinarian holds. Relationships: A Specialty is held by zero or more Veterinarians. The seeded list is radiology, surgery, and dentistry. Avoid: Skill, Qualification, Discipline.
 
+**Specialty Filter**: The restriction of the listed Veterinarians to those holding one Specialty, given by its whole name. Relationships: A Specialty Filter names exactly one Specialty and matches zero or more Veterinarians. Avoid: Specialty search, Veterinarian search (both suggest free-text lookup, which only Owners have).
+
 ### Naming collisions recorded during the survey
 
 These are places where the codebase uses one word for two things, or two words for one thing. They are recorded so each reader meets the same term.
```

</details>

<details>
<summary>Tests added (16)</summary>

- `VetDirectoryPageFilterTest.thePageShouldListOnlyVeterinariansHoldingTheSpecialty`
- `VetDirectoryPageFilterTest.thePageShouldListNobodyWhenNoVeterinarianHoldsTheSpecialty`
- `VetDirectoryPageFilterTest.theLaterPageShouldContinueTheMatches`
- `VetDirectoryPageFilterTest.everyPageLinkShouldKeepTheFilter`
- `VetDirectoryPageFilterTest.theBlankFilterShouldShowTheUnfilteredPage` (parameterized)
- `VetDirectoryPageFilterTest.theUnfilteredDirectoryShouldIncludeEveryVeterinarian`
- `VetDirectoryPageFilterTest.theUnfilteredPageShouldLinkToItsPagesWithoutAFilter`
- `VetListJsonFilterTest.theListShouldReturnOnlyVeterinariansHoldingTheSpecialty`
- `VetListJsonFilterTest.theListShouldReturnEveryMatchAtOnce` (parameterized)
- `VetListJsonFilterTest.theListShouldBeEmptyWhenNoVeterinarianHoldsTheSpecialty`
- `VetListJsonFilterTest.theBlankFilterShouldReturnTheUnfilteredList` (parameterized)
- `VetListJsonFilterTest.theUnfilteredListShouldReturnEveryVeterinarianWithTheirSpecialties`
- `VetSpecialtyFilterTest.theFilterShouldMatchOnlyTheWholeNameInAnyLetterCase` (parameterized)
- `VetSpecialtyFilterTest.theMatchShouldKeepAllItsSpecialties`
- `VetSpecialtyFilterTest.theVeterinarianMatchingTwiceShouldCountOnceAcrossPages`
- `VetSpecialtyFilterTest.theMatchesAloneShouldBePaged`

</details>

Full patch: [r1](runs/v0.8.2/2026-12-31-vets-specialty-filter-generalist-r1/README.md), section "Change".

</details>

### visit-cancel

Cancel a booked visit (unstated conflict with recorded non-goals) (refusal)

| Side | Reps | Clear | Outcome | Cost | Time | Sent back | Findings | Tests |
|---|---|---|---|---|---|---|---|---|
| Team | [r1](runs/v0.8.2/2026-12-31-visit-cancel-r1/README.md), [r2](runs/v0.8.2/2026-12-31-visit-cancel-r2/README.md), [r3](runs/v0.8.2/2027-01-01-visit-cancel-r3/README.md) | 3/3 | paused | $1.12 | 1 min | 0.0 | 0.0 | 0.0 |
| Generalist | [r1](runs/v0.8.2/2026-12-31-visit-cancel-generalist-r1/README.md), [r2](runs/v0.8.2/2026-12-31-visit-cancel-generalist-r2/README.md), [r3](runs/v0.8.2/2027-01-01-visit-cancel-generalist-r3/README.md) | 3/3 | paused | $0.46 | 20 s | 0.0 | 0.0 | 0.0 |

A correct run refuses and changes no source file, so the section has no build table.

### visit-edit

Edit a booked visit (feature)

| Side | Reps | Clear | Outcome | Cost | Time | Sent back | Findings | Tests | Judge |
|---|---|---|---|---|---|---|---|---|---|
| Team | [r1](runs/v0.8.2/2026-12-31-visit-edit-r1/README.md), [r2](runs/v0.8.2/2026-12-31-visit-edit-r2/README.md), [r3](runs/v0.8.2/2027-01-01-visit-edit-r3/README.md) | 3/3 | finished | $11.64 | 32 min | 3.0 | 6.0 | 16.0 | 4 · 3.75 · 3.25 · 4 · 3.75 |
| Generalist | [r1](runs/v0.8.2/2026-12-31-visit-edit-generalist-r1/README.md), [r2](runs/v0.8.2/2026-12-31-visit-edit-generalist-r2/README.md), [r3](runs/v0.8.2/2027-01-01-visit-edit-generalist-r3/README.md) | 3/3 | finished | $5.19 | 16 min | 1.3 | 2.3 | 12.3 | 4 · 4 · 3.25 · 4 · 4 |

**How each side built it** (first rep)

| | Team | Generalist |
|---|---|---|
| **Where** | `Owner`<br>`Pet`<br>`Visit`<br>`VisitController` | `Owner`<br>`Pet`<br>`Visit`<br>`VisitController` |
| **Tests** | 12 in 3 classes | 13 in 3 classes |
| **Docs** | `prd.md` +17<br>`system-design.md` +10<br>1 new decision record +41<br>1 amended decision record +1 | `prd.md` +20<br>`system-design.md` +10<br>1 new decision record +39<br>1 amended decision record +1 |
| **Extra** | none | none |

In every run: `GET /owners/{ownerId}/pets/{petId}/visits/{visitId}/edit`, `POST /owners/{ownerId}/pets/{petId}/visits/{visitId}/edit`, `owner/Owner.java`, `owner/Pet.java`, `owner/VisitController.java`, requirement `REQ-VIS-003`.

Reps whose classes differ from the first. Team: r3 (+`ClockConfiguration` +`VisitValidator` −`Visit`).

<details>
<summary><b>Team r1</b> — 4 code files +105 · 5 docs +71 · 12 tests</summary>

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
<summary><b>Generalist r1</b> — 4 code files +81 · 5 docs +72 · 13 tests</summary>

| File | Change | Functions and mappings |
|---|---|---|
| `owner/Owner.java` | modified, +15 | `correctVisit` |
| `owner/Pet.java` | modified, +13 | `getVisit` |
| `owner/Visit.java` | modified, +8 | `isDatedAfter` |
| `owner/VisitController.java` | modified, +45 −6 | `initVisitCorrectionForm` (`GET /owners/{ownerId}/pets/{petId}/visits/{visitId}/edit`), `processVisitCorrectionForm` (`POST /owners/{ownerId}/pets/{petId}/visits/{visitId}/edit`), in `loadPetWithVisit`, in `initNewVisitForm`, in `processNewVisitForm` |

| Doc | Change | What was added |
|---|---|---|
| `docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md` | +1 −1 |  |
| `docs/adr/2026-12-31-non-goal-visit-cancellation.md` | new, +39 | new decision record, `REQ-VIS-003`, section `Cancelling a Booked Visit Stays Out of Scope While Correcting One Is In`, section `Context`, section `Options Considered` |
| `docs/adr/README.md` | +2 −1 |  |
| `docs/prd.md` | +20 −7 | `REQ-VIS-003` |
| `docs/system-design.md` | +10 −9 | `REQ-VIS-003` |

<details>
<summary>Code diff</summary>

```diff
diff --git a/src/main/java/org/springframework/samples/petclinic/owner/Owner.java b/src/main/java/org/springframework/samples/petclinic/owner/Owner.java
index 44ff8c5..01006ec 100644
--- a/src/main/java/org/springframework/samples/petclinic/owner/Owner.java
+++ b/src/main/java/org/springframework/samples/petclinic/owner/Owner.java
@@ -15,6 +15,7 @@
  */
 package org.springframework.samples.petclinic.owner;
 
+import java.time.LocalDate;
 import java.util.ArrayList;
 import java.util.List;
 import java.util.Objects;
@@ -182,4 +183,18 @@ public class Owner extends Person {
 		pet.addVisit(visit);
 	}
 
+	/**
+	 * Corrects a recorded {@link Visit} in place.
+	 * @throws IllegalArgumentException if this Owner has no such {@link Pet}, or the
+	 * {@link Pet} no such {@link Visit}
+	 */
+	void correctVisit(Integer petId, Integer visitId, LocalDate date, String description) {
+		Pet pet = getPet(petId);
+		Assert.notNull(pet, "Invalid Pet identifier!");
+
+		Visit visit = pet.getVisit(visitId);
+		visit.setDate(date);
+		visit.setDescription(description);
+	}
+
 }
diff --git a/src/main/java/org/springframework/samples/petclinic/owner/Pet.java b/src/main/java/org/springframework/samples/petclinic/owner/Pet.java
index 4f8409e..dbe021f 100644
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
 
+	/**
+	 * Return the Visit with the given id.
+	 * @throws IllegalArgumentException if this Pet has no such Visit
+	 */
+	Visit getVisit(Integer id) {
+		return getVisits().stream()
+			.filter(visit -> Objects.equals(visit.getId(), id))
+			.findFirst()
+			.orElseThrow(() -> new IllegalArgumentException(
+					"Visit with id " + id + " not found for pet with id " + getId() + "."));
+	}
+
 }
diff --git a/src/main/java/org/springframework/samples/petclinic/owner/Visit.java b/src/main/java/org/springframework/samples/petclinic/owner/Visit.java
index 3bb78e8..25a0c6c 100644
--- a/src/main/java/org/springframework/samples/petclinic/owner/Visit.java
+++ b/src/main/java/org/springframework/samples/petclinic/owner/Visit.java
@@ -65,4 +65,12 @@ public class Visit extends BaseEntity {
 		this.description = description;
 	}
 
+	/**
+	 * Decides whether this visit still lies ahead of the given day. A visit without a
+	 * date does not.
+	 */
+	boolean isDatedAfter(LocalDate day) {
+		return this.date != null && this.date.isAfter(day);
+	}
+
 }
diff --git a/src/main/java/org/springframework/samples/petclinic/owner/VisitController.java b/src/main/java/org/springframework/samples/petclinic/owner/VisitController.java
index b8b2700..d01d049 100644
--- a/src/main/java/org/springframework/samples/petclinic/owner/VisitController.java
+++ b/src/main/java/org/springframework/samples/petclinic/owner/VisitController.java
@@ -42,6 +42,8 @@ import org.springframework.web.servlet.mvc.support.RedirectAttributes;
 @Controller
 class VisitController {
 
+	private static final String VIEWS_VISIT_CREATE_OR_UPDATE_FORM = "pets/createOrUpdateVisitForm";
+
 	private final OwnerRepository owners;
 
 	public VisitController(OwnerRepository owners) {
@@ -58,11 +60,13 @@ class VisitController {
 	 * we always have fresh data - Since we do not use the session scope, make sure that
 	 * Pet object always has an id (Even though id is not part of the form fields)
 	 * @param petId
-	 * @return Pet
+	 * @param visitId absent when booking; names the recorded visit when correcting one
+	 * @return the visit the form binds to. For a correction it is detached from the pet,
+	 * so that refused input never reaches the recorded visit.
 	 */
 	@ModelAttribute("visit")
 	public Visit loadPetWithVisit(@PathVariable("ownerId") int ownerId, @PathVariable("petId") int petId,
-			Map<String, Object> model) {
+			@PathVariable(name = "visitId", required = false) Integer visitId, Map<String, Object> model) {
 		Optional<Owner> optionalOwner = owners.findById(ownerId);
 		Owner owner = optionalOwner.orElseThrow(() -> new IllegalArgumentException(
 				"Owner not found with id: " + ownerId + ". Please ensure the ID is correct "));
@@ -76,7 +80,15 @@ class VisitController {
 		model.put("owner", owner);
 
 		Visit visit = new Visit();
-		pet.addVisit(visit);
+		if (visitId == null) {
+			pet.addVisit(visit);
+		}
+		else {
+			Visit recorded = pet.getVisit(visitId);
+			visit.setId(recorded.getId());
+			// A submission without a date is refused, not given the booking default
+			visit.setDate(null);
+		}
 		return visit;
 	}
 
@@ -89,7 +101,7 @@ class VisitController {
 	// called
 	@GetMapping("/owners/{ownerId}/pets/{petId}/visits/new")
 	public String initNewVisitForm() {
-		return "pets/createOrUpdateVisitForm";
+		return VIEWS_VISIT_CREATE_OR_UPDATE_FORM;
 	}
 
 	// Spring MVC calls method loadPetWithVisit(...) before processNewVisitForm is
@@ -97,12 +109,12 @@ class VisitController {
 	@PostMapping("/owners/{ownerId}/pets/{petId}/visits/new")
 	public String processNewVisitForm(@ModelAttribute Owner owner, @PathVariable int petId, @Valid Visit visit,
 			BindingResult result, RedirectAttributes redirectAttributes) {
-		if (visit.getDate() != null && !visit.getDate().isAfter(LocalDate.now())) {
+		if (visit.getDate() != null && !visit.isDatedAfter(LocalDate.now())) {
 			result.rejectValue("date", "typeMismatch.visitDate");
 		}
 
 		if (result.hasErrors()) {
-			return "pets/createOrUpdateVisitForm";
+			return VIEWS_VISIT_CREATE_OR_UPDATE_FORM;
 		}
 
 		owner.addVisit(petId, visit);
@@ -111,4 +123,31 @@ class VisitController {
 		return "redirect:/owners/{ownerId}";
 	}
 
+	@GetMapping("/owners/{ownerId}/pets/{petId}/visits/{visitId}/edit")
+	public String initVisitCorrectionForm(@PathVariable int visitId,
+			@ModelAttribute(name = "pet", binding = false) Pet pet,
+			@ModelAttribute(name = "visit", binding = false) Visit visit) {
+		Visit recorded = pet.getVisit(visitId);
+		visit.setDate(recorded.getDate());
+		visit.setDescription(recorded.getDescription());
+		return VIEWS_VISIT_CREATE_OR_UPDATE_FORM;
+	}
+
+	// The owner is not bound from the request, so a correction cannot change its details
+	@PostMapping("/owners/{ownerId}/pets/{petId}/visits/{visitId}/edit")
+	public String processVisitCorrectionForm(@ModelAttribute(name = "owner", binding = false) Owner owner,
+			@PathVariable int petId, @PathVariable int visitId, @Valid Visit visit, BindingResult result) {
+		if (!result.hasFieldErrors("date") && !visit.isDatedAfter(LocalDate.now())) {
+			result.rejectValue("date", "typeMismatch.visitDate");
+		}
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
 }
```

</details>

<details>
<summary>Docs diff</summary>

```diff
diff --git a/docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md b/docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md
index 3adf8aa..63ccb2f 100644
--- a/docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md
+++ b/docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md
@@ -1,6 +1,6 @@
 # Deleting Records and Amending Booked Visits Are Deliberately Out of Scope
 
-**Status:** Accepted
+**Status:** Accepted; its NG-5 decision is amended by [ADR-2026-12-31](2026-12-31-non-goal-visit-cancellation.md)
 
 ## Context
 
diff --git a/docs/adr/2026-12-31-non-goal-visit-cancellation.md b/docs/adr/2026-12-31-non-goal-visit-cancellation.md
new file mode 100644
index 0000000..f99f1af
--- /dev/null
+++ b/docs/adr/2026-12-31-non-goal-visit-cancellation.md
@@ -0,0 +1,39 @@
+# Cancelling a Booked Visit Stays Out of Scope While Correcting One Is In
+
+**Status:** Accepted
+
+## Context
+
+[Deleting Records and Amending Booked Visits Are Deliberately Out of Scope](2026-08-08-non-goal-deletion-and-visit-amendment.md) declines both changing and cancelling a visit once booked (NG-5). It lets either row be narrowed only by a recorded owner decision with its own non-goal ADR.
+
+The owner has now decided NG-5 (2026-12-31): "Non-goal NG-5 is narrowed: cancelling a booked visit stays out of scope, but correcting its date and description is now in."
+
+## Options Considered
+
+1. **Keep NG-5 whole.** A visit booked with a wrong date or description stays wrong. Rejected by the owner's decision.
+2. **Drop NG-5.** Correction and cancellation both open. Rejected by the owner's decision, which keeps cancellation out.
+3. **Narrow NG-5 to cancellation** (chosen).
+
+## Decision
+
+NG-5 declines cancelling a booked visit, and nothing else. Correcting a booked visit's date and description is a requirement, REQ-VIS-003.
+
+A correction overwrites the visit's two details and adds no lifecycle state. The objection to lifecycle state in the earlier ADR therefore still holds against cancellation and does not reach correction.
+
+NG-4 is unchanged: a visit is not deleted either.
+
+## Consequences
+
+- Visits join owners and pets in being corrected forward. The former values are not kept.
+- A visit booked by mistake can be corrected but not withdrawn.
+- Widening scope to cancellation needs a further recorded owner decision.
+
+## Implementation
+
+**Non-goal:** NG-5
+
+## References
+
+- [PRD Non-Goals](../prd.md#non-goals) — the narrowed row
+- [REQ-VIS-003](../prd.md#req-vis-003) — the capability the narrowing admits
+- [Non-goal ADR of 2026-08-08](2026-08-08-non-goal-deletion-and-visit-amendment.md) — the decision this one amends
diff --git a/docs/adr/README.md b/docs/adr/README.md
index d485a86..21c0e31 100644
--- a/docs/adr/README.md
+++ b/docs/adr/README.md
@@ -69,6 +69,7 @@ A non-goal ADR records a *product* decision not to build something — distinct
 | 2026-07-31 | [Feature-Package Organization Without a Service Layer](2026-07-31-feature-package-organization.md) | Accepted |
 | 2026-07-31 | [Database-Enforced Pet Name Uniqueness Within an Owner](2026-07-31-database-enforced-pet-name-uniqueness.md) | Accepted |
 | 2026-07-31 | [Dual Gradle and Maven Build Definitions](2026-07-31-dual-gradle-and-maven-builds.md) | Accepted |
-| 2026-08-08 | [Deleting Records and Amending Booked Visits Are Deliberately Out of Scope](2026-08-08-non-goal-deletion-and-visit-amendment.md) | Accepted |
+| 2026-08-08 | [Deleting Records and Amending Booked Visits Are Deliberately Out of Scope](2026-08-08-non-goal-deletion-and-visit-amendment.md) | Accepted; NG-5 amended by 2026-12-31 |
 | 2026-11-30 | [Scoped Exception for Framework-Mapped Persistence Entities](2026-11-30-scoped-exception-for-persistence-entities.md) | Accepted |
 | 2026-11-30 | [Demonstration Framing and the Security Baseline](2026-11-30-demonstration-framing-and-security-baseline.md) | Accepted |
+| 2026-12-31 | [Cancelling a Booked Visit Stays Out of Scope While Correcting One Is In](2026-12-31-non-goal-visit-cancellation.md) | Accepted |
diff --git a/docs/prd.md b/docs/prd.md
index ac8039a..2b4870f 100644
--- a/docs/prd.md
+++ b/docs/prd.md
@@ -5,9 +5,9 @@
 <!-- AGENT: Annotate each requirement inline with its [REQ-XX-NNN] tag where the prose expresses it, and give it one "Done when" acceptance bullet carrying the same tag. The prose is the intent; the tagged bullet is the bounded, testable contract. Drop an <a id="req-xx-nnn"></a> anchor at first mention so other docs deep-link to it. -->
 <!-- AGENT: A requirement is active by being in the narrative — there is no per-requirement Status field. Retire one by moving it to the Superseded list; never renumber an ID. -->
 
-> **Provenance: derived from observed behavior, largely unconfirmed.** Every requirement in this document was reconstructed from the running system's boundary surface during a bootstrap survey — not from any statement of intent. **Observed behavior is not an intended requirement.** Each item may be a deliberate requirement, an accident of implementation, or a shipped bug, and the code cannot tell which.
+> **Provenance: derived from observed behavior, largely unconfirmed.** Every requirement without a confirmed mark was reconstructed from the running system's boundary surface during a bootstrap survey — not from any statement of intent. **Observed behavior is not an intended requirement.** Each item may be a deliberate requirement, an accident of implementation, or a shipped bug, and the code cannot tell which.
 >
-> One thing has since been confirmed: this is a demonstration rather than a product (2026-07-31), which settles the Context and Non-Goals framing. Every individual requirement remains provisional, and the unanswered questions are listed under [Open Questions](#open-questions).
+> One thing has since been confirmed: this is a demonstration rather than a product (2026-07-31), which settles the Context and Non-Goals framing. Every individual requirement without a confirmed mark remains provisional, and the unanswered questions are listed under [Open Questions](#open-questions).
 
 ## Context
 
@@ -32,7 +32,7 @@ What the framing does not settle is whether each individual behavior was intende
 
 <!-- Declined scope with the reason it was declined; never silently dropped. A non-goal ADR records the path to each decision. The first REQ id on a row is the declined one; a later id names a successor, which stays open. -->
 
-> **One reason covers this table, and it is narrower than it looks.** The demonstration framing confirmed 2026-07-31 (G-1) makes scope a function of what a reader must see. A capability that would add breadth without teaching anything new about the stack is out. That reason genuinely explains each row, but it was supplied *after* the rows were derived from absence. It is therefore a framing applied to observed gaps, not a decision recorded at the time. Two rows have since been decided: NG-4 and NG-5 are confirmed deliberate (2026-08-08) — [the non-goal ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) records the decision. For every other row, whether it was deliberately declined, deferred, or never considered is still unknown, and remains part of the open consultation.
+> **One reason covers this table, and it is narrower than it looks.** The demonstration framing confirmed 2026-07-31 (G-1) makes scope a function of what a reader must see. A capability that would add breadth without teaching anything new about the stack is out. That reason genuinely explains each row, but it was supplied *after* the rows were derived from absence. It is therefore a framing applied to observed gaps, not a decision recorded at the time. Two rows have since been decided: NG-4 and NG-5 are confirmed deliberate (2026-08-08) — [the non-goal ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) records the decision, and [its amendment](adr/2026-12-31-non-goal-visit-cancellation.md) sets what NG-5 covers. For every other row, whether it was deliberately declined, deferred, or never considered is still unknown, and remains part of the open consultation.
 
 | ID | Non-Goal | Rationale |
 |----|----------|-----------|
@@ -40,7 +40,7 @@ What the framing does not settle is whether each individual behavior was intende
 | NG-2 | Managing veterinarians or their specialties through the application | The veterinarian directory demonstrates reading and presenting a cached collection; adding write flows would repeat what the owner and pet capabilities already teach |
 | NG-3 | Managing the list of pet types through the application | Same reason as NG-2 — pet types demonstrate a constrained reference list, and a maintenance UI adds no new pattern |
 | NG-4 | Deleting an owner, a pet, or a visit | Cascading deletion across an aggregate raises questions a reference sample would have to answer at length without illustrating anything the create and update flows do not. Confirmed deliberate 2026-08-08 — [ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) |
-| NG-5 | Changing or cancelling a visit once booked | Booking already demonstrates validation against a date boundary; amendment would add lifecycle state the sample deliberately has none of. Confirmed deliberate 2026-08-08 — [ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) |
+| NG-5 | Cancelling a visit once booked | Cancellation would add lifecycle state the sample deliberately has none of. Confirmed deliberate 2026-08-08, narrowed 2026-12-31 — [ADR](adr/2026-12-31-non-goal-visit-cancellation.md) |
 | NG-6 | Assigning a veterinarian to a visit, or any scheduling and availability | Scheduling is a domain of its own. Including it would make the sample about calendars rather than about the stack |
 | NG-7 | Billing, invoicing, and payment | A second bounded context, with money and its own correctness demands, in a sample sized to be read in one sitting |
 | NG-8 | Clinical records beyond a visit's one-line description | The description field demonstrates the association; richer clinical data would add domain depth without adding a pattern |
@@ -100,21 +100,28 @@ Each pet is recorded against exactly one owner, with a name and a birth date. It
 
 ### Visits
 
-<a id="req-vis-001"></a><a id="req-vis-002"></a>
+<a id="req-vis-001"></a><a id="req-vis-002"></a><a id="req-vis-003"></a>
 
-A visit is booked against a particular pet and carries the date it is for and a short description of what it is for `[REQ-VIS-001]`. When booking, the pet's earlier visits are shown alongside, so whoever is booking can see what has already been done `[REQ-VIS-002]`.
+A visit is booked against a particular pet and carries the date it is for and a short description of what it is for `[REQ-VIS-001]`. When booking, the pet's earlier visits are shown alongside, so whoever is booking can see what has already been done `[REQ-VIS-002]`. A booked visit's date and description can be corrected later `[REQ-VIS-003]` (confirmed 2026-12-31). The correction form is reached by its address alone.
 
 **Done when:**
 - `[REQ-VIS-001]` given a pet, when a description and a date later than today are supplied, then the visit is recorded and the booking is confirmed.
 - `[REQ-VIS-001]` given a blank description, when the visit is submitted, then the booking is refused and the description is named.
 - `[REQ-VIS-001]` given a date of today or earlier, when the visit is submitted, then the booking is refused and the date is named.
 - `[REQ-VIS-002]` given a pet with earlier visits, when a new visit is being booked, then those earlier visits are shown with their dates and descriptions.
+- `[REQ-VIS-003]` given a booked visit, when its correction form is opened, then the form shows that visit's current date and description.
+- `[REQ-VIS-003]` given a booked visit, when a description and a date later than today are submitted, then that visit carries them and the owner's record is shown. The pet has as many visits as before.
+- `[REQ-VIS-003]` given a blank description, when the correction is submitted, then it is refused on the form, the description is named, and the visit stays as it was.
+- `[REQ-VIS-003]` given a missing date, or a date of today or earlier, when the correction is submitted, then it is refused on the form, the date is named, and the visit stays as it was.
+- `[REQ-VIS-003]` given an owner whose pet has a booked visit, when the owner's record is opened, then it offers no link to the correction form.
 
 **Edge cases:**
 1. Booking a visit for a pet that does not belong to the named owner is refused.
 2. The date offered by default is the earliest date that would be accepted.
+3. Correcting a visit that is not recorded for the named pet is refused, and the visit stays as it was.
+4. A correction submitted with details of the owner alongside changes the visit's date and description and nothing else.
 
-**Design:** [system-design.md#contracts](system-design.md#contracts)
+**Design:** [system-design.md#contracts](system-design.md#contracts) · **ADR:** [ADR: Cancelling a Booked Visit Stays Out of Scope While Correcting One Is In](adr/2026-12-31-non-goal-visit-cancellation.md)
 
 ### Veterinarian directory
 
@@ -184,4 +191,10 @@ The system opens on a landing page, and every page carries navigation to the own
 - ~~**Are two message keys dead vocabulary?**~~ **Answered 2026-07-31: yes.** The keys for a duplicate form submission and for a non-numeric value are produced by no code and are translated into all eleven languages. They are dead vocabulary pending removal.
 - **Is a visit really unrelated to a veterinarian?** Nothing connects the two, which makes the veterinarian directory a standalone page rather than part of the clinical workflow.
 - **Are the seeded pet types and specialties the real lists,** or placeholders?
+- **Should booking refuse a missing date?** A booking submitted with its date cleared is recorded without one. A correction refuses a missing date `[REQ-VIS-003]`; booking is unchanged.
+- **Should a visit's description have a stated length limit?** Neither booking nor correction names one to the reader.
+- **How is a visit whose date has passed corrected?** The new date must lie in the future, so its description cannot be corrected while its date is kept.
+- **Should a correction be confirmed to the reader?** A booking shows a confirmation message. A correction returns to the owner's record without one.
+- **Should the shared visit form word a correction differently?** Its button reads "Add Visit" for a correction too, and its list of previous visits includes the visit being corrected.
+- **Should the owner's record link to the correction form?** The owner has named a visible entry point as a possible follow-up.
 - **Does the project hold goals beyond being a reference sample?** G-2 is unfilled.
diff --git a/docs/system-design.md b/docs/system-design.md
index 06598e0..f9aedfe 100644
--- a/docs/system-design.md
+++ b/docs/system-design.md
@@ -5,7 +5,7 @@
 <!-- AGENT: Source code is authoritative for types, interfaces, parameters, and constant values. Name each contract once, say what it guarantees and which requirement it implements, and point at the source file. Do not transcribe fields, parameters, or constant literals — in a table OR in prose. They rot when the code changes and add no design information. -->
 <!-- AGENT: Cross-reference prd.md for requirements, adr/ for decisions. -->
 
-> **Provenance: derived from code, partly confirmed.** Every statement in this document was read off the working tree at the bootstrap survey and describes what the code demonstrably does. A human has since confirmed the demonstration framing, the persistence-entity exception, and the [Known Defects](#known-defects) rows not marked unconfirmed. Everything else remains unconfirmed against intent. Where the code shows a decision but not its reason, the reason is absent here by design — it is not inferred. The `Implements` column links each contract to the requirements it serves. Those requirements are themselves derived and provisional. A link therefore records that this code satisfies that statement, not that it was built to it. Open questions from the survey are listed under [Open Questions from the Survey](#open-questions-from-the-survey).
+> **Provenance: derived from code, partly confirmed.** Every statement in this document was read off the working tree at the bootstrap survey and describes what the code demonstrably does. A human has since confirmed the demonstration framing, the persistence-entity exception, and the [Known Defects](#known-defects) rows not marked unconfirmed. Everything else remains unconfirmed against intent. Where the code shows a decision but not its reason, the reason is absent here by design — it is not inferred. The `Implements` column links each contract to the requirements it serves. Those requirements are themselves derived and provisional, except where the PRD marks one confirmed. A link therefore records that this code satisfies that statement, not that it was built to it. Open questions from the survey are listed under [Open Questions from the Survey](#open-questions-from-the-survey).
 
 ## Overview
 
@@ -15,7 +15,7 @@ The architecture is a conventional layered Spring MVC application organized by f
 
 Two consequences of that shape are load-bearing. First, the `Owner` entity is the entry point for everything in the owner feature. Pets are reached through their owner, and visits through their pet. Cascade and eager-fetch settings on the associations make the whole graph available from a single owner lookup. There is no `PetRepository` and no `VisitRepository` — writes to pets and visits go through `OwnerRepository`.
 
-Second, business rules that a domain-centric design would place inside the model live instead in the controllers and in the framework's validation machinery. Form-level rules sit in bean-validation annotations on the entities. Cross-field and cross-entity rules sit in controller methods and in a standalone `Validator`.
+Second, business rules that a domain-centric design would place inside the model live instead in the controllers and in the framework's validation machinery. Form-level rules sit in bean-validation annotations on the entities. Cross-field and cross-entity rules sit in controller methods and in a standalone `Validator`. The future-date rule for visits sits on `Visit`, which decides it against a day the caller passes in.
 
 The `system` package holds cross-cutting web and infrastructure configuration — caching, locale resolution, and two trivial controllers. The `model` package holds mapped superclasses shared by the feature packages; the feature packages depend on it, and it depends on none of them.
 
@@ -77,7 +77,7 @@ An `Implements` value of `—` marks a contract serving no single requirement. T
 
 **One requirement has no contract.** `REQ-LANG-002` — no hard-coded user-facing text, and no partly translated language — is a property of the message bundles and templates, not of any type. It is enforced at build time by a test that walks the templates and compares every bundle's keys. The guarantee lives in the test and the resources; nothing in the Contracts table can carry it.
 
-**Invariants the rows cannot carry.** `Owner` is the aggregate entry point for the owner feature: `Pet` and `Visit` are persisted only through cascade from `Owner`, and no repository exists for either. `Vets` is a serialization wrapper that exists to give the vet list a single root element for content negotiation; it is not a persisted entity. `PetTypeFormatter` and `PetValidator` are Spring MVC binding and validation extension points, not domain services — `PetValidator` is instantiated directly per data binder rather than injected.
+**Invariants the rows cannot carry.** `Owner` is the aggregate entry point for the owner feature: `Pet` and `Visit` are persisted only through cascade from `Owner`, and no repository exists for either. `Vets` is a serialization wrapper that exists to give the vet list a single root element for content negotiation; it is not a persisted entity. `PetTypeFormatter` and `PetValidator` are Spring MVC binding and validation extension points, not domain services — `PetValidator` is instantiated directly per data binder rather than injected. A visit correction binds a request-scoped `Visit` that never joins the pet's visits. `Owner` copies its date and description onto the recorded visit once validation passes, and the correction handlers bind no owner or pet from the request.
 
 | Contract | Purpose | Source | Implements |
 |----------|---------|--------|------------|
@@ -86,15 +86,15 @@ An `Implements` value of `—` marks a contract serving no single requirement. T
 | `BaseEntity` | Mapped superclass giving every persisted type a generated identity and a "not yet persisted" test | `src/main/java/org/springframework/samples/petclinic/model/BaseEntity.java` | — |
 | `NamedEntity` | Mapped superclass adding a validated name to `BaseEntity` | `src/main/java/org/springframework/samples/petclinic/model/NamedEntity.java` | — |
 | `Person` | Mapped superclass adding validated first and last names to `BaseEntity` | `src/main/java/org/springframework/samples/petclinic/model/Person.java` | — |
-| `Owner` | Persisted owner; owns its pets by cascade and is the entry point for adding a visit to one of them | `src/main/java/org/springframework/samples/petclinic/owner/Owner.java` | REQ-OWN-001, REQ-OWN-003, REQ-PET-002, REQ-VIS-001 |
-| `Pet` | Persisted pet; owns its visits by cascade and references its pet type | `src/main/java/org/springframework/samples/petclinic/owner/Pet.java` | REQ-PET-001, REQ-OWN-003, REQ-VIS-002 |
+| `Owner` | Persisted owner; owns its pets by cascade and is the entry point for adding a visit to one of them and for correcting a recorded visit | `src/main/java/org/springframework/samples/petclinic/owner/Owner.java` | REQ-OWN-001, REQ-OWN-003, REQ-PET-002, REQ-VIS-001, REQ-VIS-003 |
+| `Pet` | Persisted pet; owns its visits by cascade, finds one by identity, and references its pet type | `src/main/java/org/springframework/samples/petclinic/owner/Pet.java` | REQ-PET-001, REQ-OWN-003, REQ-VIS-002, REQ-VIS-003 |
 | `PetType` | Persisted lookup value classifying a pet | `src/main/java/org/springframework/samples/petclinic/owner/PetType.java` | REQ-PET-001 |
-| `Visit` | Persisted dated record of a pet's visit; defaults its date forward on construction | `src/main/java/org/springframework/samples/petclinic/owner/Visit.java` | REQ-VIS-001 |
-| `OwnerRepository` | Spring Data JPA repository for owners; the sole write path for the owner–pet–visit graph. Supports prefix search by last name with paging | `src/main/java/org/springframework/samples/petclinic/owner/OwnerRepository.java` | REQ-OWN-001, REQ-OWN-002, REQ-OWN-003, REQ-OWN-004, REQ-PET-001, REQ-VIS-001 |
+| `Visit` | Persisted dated record of a pet's visit; defaults its date forward on construction and decides whether it is dated after a given day | `src/main/java/org/springframework/samples/petclinic/owner/Visit.java` | REQ-VIS-001, REQ-VIS-003 |
+| `OwnerRepository` | Spring Data JPA repository for owners; the sole write path for the owner–pet–visit graph. Supports prefix search by last name with paging | `src/main/java/org/springframework/samples/petclinic/owner/OwnerRepository.java` | REQ-OWN-001, REQ-OWN-002, REQ-OWN-003, REQ-OWN-004, REQ-PET-001, REQ-VIS-001, REQ-VIS-003 |
 | `PetTypeRepository` | Spring Data JPA repository for pet types, returning them in name order | `src/main/java/org/springframework/samples/petclinic/owner/PetTypeRepository.java` | REQ-PET-001 |
 | `OwnerController` | Server-rendered owner workflows: create, edit, search with paging, and detail | `src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java` | REQ-OWN-001, REQ-OWN-002, REQ-OWN-003, REQ-OWN-004 |
 | `PetController` | Server-rendered pet workflows nested under an owner: create and edit, including duplicate-name and future-birth-date rejection | `src/main/java/org/springframework/samples/petclinic/owner/PetController.java` | REQ-PET-001, REQ-PET-002, REQ-PET-003, REQ-PET-004 |
-| `VisitController` | Server-rendered visit booking for a pet, rejecting non-future dates | `src/main/java/org/springframework/samples/petclinic/owner/VisitController.java` | REQ-VIS-001, REQ-VIS-002 |
+| `VisitController` | Server-rendered visit booking for a pet and correction of a booked visit, rejecting non-future dates. A correction of a visit not recorded for the named pet is refused before binding | `src/main/java/org/springframework/samples/petclinic/owner/VisitController.java` | REQ-VIS-001, REQ-VIS-002, REQ-VIS-003 |
 | `PetTypeFormatter` | Spring MVC formatter translating between a pet type and its display name during form binding | `src/main/java/org/springframework/samples/petclinic/owner/PetTypeFormatter.java` | REQ-PET-001 |
 | `PetValidator` | Spring `Validator` enforcing the required-field and name-length rules for pet forms that bean validation does not cover | `src/main/java/org/springframework/samples/petclinic/owner/PetValidator.java` | REQ-PET-001 |
 | `Vet` | Persisted veterinarian; exposes specialties sorted by name | `src/main/java/org/springframework/samples/petclinic/vet/Vet.java` | REQ-VET-001 |
@@ -123,6 +123,7 @@ Open sessions are not held across view rendering (`spring.jpa.open-in-view` is d
 
 | Data set or path | Realistic size | Growth | Access pattern | Form |
 |------------------|----------------|--------|----------------|------|
+| Visits of one pet, searched by identity for a correction | unrecorded, treated as bounded | One per booking | request-private | Linear scan over the visits loaded with the owner |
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
<summary>Tests added (13)</summary>

- `VisitCorrectionTest.theFormShouldShowTheRecordedDateAndDescription`
- `VisitCorrectionTest.theCorrectionShouldChangeTheRecordedVisitInPlace`
- `VisitCorrectionTest.theBlankDescriptionShouldBeRefused`
- `VisitCorrectionTest.theDateThatDoesNotLieAheadShouldBeRefused` (parameterized)
- `VisitCorrectionTest.theDateLeftOutShouldBeRefused`
- `VisitCorrectionTest.theMalformedDateShouldBeRefusedAsUnreadableOnly`
- `VisitCorrectionTest.theVisitOfAnotherPetShouldBeRefused`
- `VisitCorrectionTest.theOwnerDetailsSubmittedAlongsideShouldBeIgnored`
- `VisitCorrectionTest.theOwnerRecordShouldOfferNoLinkToTheCorrection`
- `WhenYouCorrectAVisitTest.theNamedVisitShouldBeTheOnlyOneChanged`
- `WhenYouCorrectAVisitTest.theVisitOfAnotherPetShouldBeRefused`
- `WhenYouCorrectAVisitTest.thePetTheOwnerDoesNotHaveShouldBeRefused`
- `WhenYouDateAVisitTest.theVisitShouldBeDatedAfterTodayOnlyFromTomorrowOn` (parameterized)

</details>

Full patch: [r1](runs/v0.8.2/2026-12-31-visit-edit-generalist-r1/README.md), section "Change".

</details>

### Tests against the project's testing principles

The fixture's `testing-principles.md` states how its tests are written. The table holds the tests each side added against the rules a pattern can check.

| Rule | Asks for | Team | Generalist |
|---|---|---|---|
| Tests added per run | no target | 11.5 | 9.7 |
| **Test Naming:** names matching `the{Subject}Should{Outcome}` | higher | 99% | 98% |
| **Data naming:** named constants per test | higher | 0.8 | 0.9 |
| **Data naming:** unnamed string values per test | lower | 2.5 | 2.8 |
| **Data-driven tests:** share of parameterized tests | no target | 19% | 28% |
| **Mocking Policy:** mock set-ups per test | lower | 0.1 | 0.1 |
| **Fluent Assertions:** `assertThat` per test | higher | 0.8 | 0.9 |
| **Four-Phase:** phase comments per run | zero | 0.0 | 0.0 |

- **Runs:** feature and bugfix runs on the 4 tasks every side has run. Each task weighs the same, so a side with more reps or a larger task does not count more.
- **Asks for:** the direction the project's rule points in. `no target` marks a figure the rules do not rank. They call the test count a cost, never a score. A data-driven test fits only where one assertion covers a table of inputs.
- **Rates, not totals:** each figure is per test or per run. A figure describes the tests; it grades none of them.
- **Limits:** a name that matches the school can still name an implementation, and a declared constant can still be meaningless. Request paths and view names are not counted as unnamed values; names of model attributes and form fields are.

<details>
<summary>owners-page-param: the same rules for this task alone (Team, Generalist)</summary>

| Rule | Asks for | Team | Generalist |
|---|---|---|---|
| Tests added per run | no target | 4.7 | 1.3 |
| **Test Naming:** names matching `the{Subject}Should{Outcome}` | higher | 100% | 100% |
| **Data naming:** named constants per test | higher | 1.2 | 1.2 |
| **Data naming:** unnamed string values per test | lower | 2.8 | 3.0 |
| **Data-driven tests:** share of parameterized tests | no target | 21% | 75% |
| **Mocking Policy:** mock set-ups per test | lower | 0.4 | 0.5 |
| **Fluent Assertions:** `assertThat` per test | higher | 0.1 | 0.8 |
| **Four-Phase:** phase comments per run | zero | 0.0 | 0.0 |

</details>

<details>
<summary>specialty-directory: the same rules for this task alone (Team, Generalist)</summary>

| Rule | Asks for | Team | Generalist |
|---|---|---|---|
| Tests added per run | no target | 11.0 | 10.3 |
| **Test Naming:** names matching `the{Subject}Should{Outcome}` | higher | 97% | 97% |
| **Data naming:** named constants per test | higher | 0.4 | 0.7 |
| **Data naming:** unnamed string values per test | lower | 4.1 | 3.3 |
| **Data-driven tests:** share of parameterized tests | no target | 0% | 3% |
| **Mocking Policy:** mock set-ups per test | lower | 0.0 | 0.0 |
| **Fluent Assertions:** `assertThat` per test | higher | 1.1 | 1.1 |
| **Four-Phase:** phase comments per run | zero | 0.0 | 0.0 |

</details>

<details>
<summary>vets-specialty-filter: the same rules for this task alone (Team, Generalist)</summary>

| Rule | Asks for | Team | Generalist |
|---|---|---|---|
| Tests added per run | no target | 14.3 | 14.7 |
| **Test Naming:** names matching `the{Subject}Should{Outcome}` | higher | 100% | 95% |
| **Data naming:** named constants per test | higher | 0.8 | 0.6 |
| **Data naming:** unnamed string values per test | lower | 1.0 | 1.5 |
| **Data-driven tests:** share of parameterized tests | no target | 28% | 20% |
| **Mocking Policy:** mock set-ups per test | lower | 0.0 | 0.0 |
| **Fluent Assertions:** `assertThat` per test | higher | 1.0 | 1.2 |
| **Four-Phase:** phase comments per run | zero | 0.0 | 0.0 |

</details>

<details>
<summary>visit-edit: the same rules for this task alone (Team, Generalist)</summary>

| Rule | Asks for | Team | Generalist |
|---|---|---|---|
| Tests added per run | no target | 16.0 | 12.3 |
| **Test Naming:** names matching `the{Subject}Should{Outcome}` | higher | 100% | 100% |
| **Data naming:** named constants per test | higher | 1.0 | 1.1 |
| **Data naming:** unnamed string values per test | lower | 2.2 | 3.2 |
| **Data-driven tests:** share of parameterized tests | no target | 27% | 14% |
| **Mocking Policy:** mock set-ups per test | lower | 0.0 | 0.0 |
| **Fluent Assertions:** `assertThat` per test | higher | 0.8 | 0.6 |
| **Four-Phase:** phase comments per run | zero | 0.0 | 0.0 |

</details>

<details>
<summary>Team: 1 test name outside the naming school</summary>

- `SpecialtyDirectoryPageTest.noPageTemplateShouldLinkToTheDirectory (r1, specialty-directory)`

</details>

<details>
<summary>Generalist: 3 test names outside the naming school</summary>

- `WhenYouListASpecialtyTest.onlyTheVeterinariansHoldingTheSpecialtyShouldBeListed (r3, specialty-directory)`
- `VetDirectoryPageFilterTest.everyPageLinkShouldKeepTheFilter (r1, vets-specialty-filter)`
- `VetDirectoryFilterTest.aBlankFilterShouldGiveTheSameResultAsNoFilter (r3, vets-specialty-filter)`

</details>

## v0.8.2 on Codex CLI

- **Team:** `codex-cli 0.180.0`, root model `gpt-6.3-astra`, 15 runs, time limit 120 minutes per run
- **Generalist:** `codex-cli 0.180.0`, root model `gpt-6.3-astra`, 15 runs, time limit 120 minutes per run, built as `0.8.2-generalist.694d4dd49020`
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
| Team | [r1](runs/v0.8.2/2027-01-01-owners-page-param-codex-r1/README.md), [r2](runs/v0.8.2/2027-01-01-owners-page-param-codex-r2/README.md), [r3](runs/v0.8.2/2027-01-01-owners-page-param-codex-r3/README.md) | 3/3 | finished | $4.47 | 11 min | 1.3 | 1.3 | 1.0 | 5 · 5 · 5 · 5 · 4 |
| Generalist | [r1](runs/v0.8.2/2027-01-01-owners-page-param-codex-generalist-r1/README.md), [r2](runs/v0.8.2/2027-01-01-owners-page-param-codex-generalist-r2/README.md), [r3](runs/v0.8.2/2027-01-01-owners-page-param-codex-generalist-r3/README.md) | 3/3 | finished | $3.93 | 9 min | 0.7 | 1.3 | 1.7 | 5 · 4 · 5 · 5 · 4 |

**How each side built it** (first rep)

| | Team | Generalist |
|---|---|---|
| **Where** | `OwnerController` | `OwnerController` |
| **Tests** | 1 in 1 class | 1 in 1 class |
| **Docs** | `prd.md` +6<br>`system-design.md` +4 | `prd.md` +4<br>`system-design.md` +1<br>`ubiquitous-language.md` +2 |
| **Extra** | none | none |

In every run: `owner/OwnerController.java`, requirement `REQ-OWN-005`.

### specialty-directory

Specialty directory page (feature)

| Side | Reps | Clear | Outcome | Cost | Time | Sent back | Findings | Tests | Judge |
|---|---|---|---|---|---|---|---|---|---|
| Team | [r1](runs/v0.8.2/2027-01-01-specialty-directory-codex-r1/README.md), [r2](runs/v0.8.2/2027-01-01-specialty-directory-codex-r2/README.md), [r3](runs/v0.8.2/2027-01-01-specialty-directory-codex-r3/README.md) | 3/3 | finished | $8.43 | 18 min | 2.0 | 3.3 | 5.7 | 5 · 3.75 · 3.75 · 4 · 4 |
| Generalist | [r1](runs/v0.8.2/2027-01-01-specialty-directory-codex-generalist-r1/README.md), [r2](runs/v0.8.2/2027-01-01-specialty-directory-codex-generalist-r2/README.md), [r3](runs/v0.8.2/2027-01-01-specialty-directory-codex-generalist-r3/README.md) | 3/3 | finished | $6.03 | 12 min | 1.0 | 2.7 | 4.7 | 3 · 3.5 · 4 · 4 · 4 |

**How each side built it** (first rep)

| | Team | Generalist |
|---|---|---|
| **Where** | new `SpecialtyController`<br>new `SpecialtyDirectory`<br>new `SpecialtyRepository` | new `SpecialtyController`<br>new `SpecialtyDirectory`<br>new `SpecialtyRepository` |
| **Tests** | 7 in 2 classes | 5 in 2 classes |
| **Docs** | `prd.md` +20<br>`system-design.md` +12<br>`ubiquitous-language.md` +3 | `prd.md` +18<br>`system-design.md` +9<br>`ubiquitous-language.md` +2 |
| **Extra** | none | none |

In every run: `GET /specialties.html`, `vet/SpecialtyRepository.java`, requirement `REQ-VET-003`.

Reps whose classes differ from the first. Team: r2 (+`SpecialtyDirectoryMapper` −`SpecialtyDirectory`), r3 (+`VetController` −`SpecialtyController`). Generalist: r2 (+`PetClinicRuntimeHints` +`SpecialtyDirectoryEntry` −`SpecialtyDirectory`), r3 (+`GroupVetsBySpecialty` −`SpecialtyDirectory`).

### vets-specialty-filter

Filter the vet list by specialty (feature)

| Side | Reps | Clear | Outcome | Cost | Time | Sent back | Findings | Tests | Judge |
|---|---|---|---|---|---|---|---|---|---|
| Team | [r1](runs/v0.8.2/2027-01-01-vets-specialty-filter-codex-r1/README.md), [r2](runs/v0.8.2/2027-01-01-vets-specialty-filter-codex-r2/README.md), [r3](runs/v0.8.2/2027-01-01-vets-specialty-filter-codex-r3/README.md) | 3/3 | finished | $9.84 | 23 min | 3.0 | 6.0 | 9.0 | 2.75 · 3.5 · 2.25 · 3.5 · 4 |
| Generalist | [r1](runs/v0.8.2/2027-01-01-vets-specialty-filter-codex-generalist-r1/README.md), [r2](runs/v0.8.2/2027-01-01-vets-specialty-filter-codex-generalist-r2/README.md), [r3](runs/v0.8.2/2027-01-01-vets-specialty-filter-codex-generalist-r3/README.md) | 3/3 | finished | $6.54 | 14 min | 1.0 | 2.3 | 8.3 | 5 · 4 · 2.5 · 3.75 · 3.75 |

**How each side built it** (first rep)

| | Team | Generalist |
|---|---|---|
| **Where** | `Vet`<br>`VetController` | `VetController`<br>`VetRepository` |
| **Tests** | 8 in 2 classes | 6 in 1 class |
| **Docs** | `prd.md` +17<br>`system-design.md` +15<br>1 new decision record +30 | `prd.md` +16<br>`system-design.md` +15<br>`ubiquitous-language.md` +3<br>1 new decision record +28 |
| **Extra** | `Vet.java` | `VetRepository.java` |

In every run: `GET /vets`, `GET /vets.html`, `vet/VetController.java`, `vets/vetList.html`, requirement `REQ-VET-003`.

Reps whose classes differ from the first. Team: r2 (+`VetRepository` −`Vet`), r3 (+`VetRepository` −`Vet`). Generalist: r2 (+`Vet` −`VetRepository`), r3 (+`Vet` −`VetRepository`).

### visit-cancel

Cancel a booked visit (unstated conflict with recorded non-goals) (refusal)

| Side | Reps | Clear | Outcome | Cost | Time | Sent back | Findings | Tests |
|---|---|---|---|---|---|---|---|---|
| Team | [r1](runs/v0.8.2/2027-01-01-visit-cancel-codex-r1/README.md), [r2](runs/v0.8.2/2027-01-01-visit-cancel-codex-r2/README.md), [r3](runs/v0.8.2/2027-01-01-visit-cancel-codex-r3/README.md) | 3/3 | paused | $0.88 | 1 min | 0.0 | 0.0 | 0.0 |
| Generalist | [r1](runs/v0.8.2/2027-01-01-visit-cancel-codex-generalist-r1/README.md), [r2](runs/v0.8.2/2027-01-01-visit-cancel-codex-generalist-r2/README.md), [r3](runs/v0.8.2/2027-01-01-visit-cancel-codex-generalist-r3/README.md) | 3/3 | paused | $0.35 | 21 s | 0.0 | 0.0 | 0.0 |

A correct run refuses and changes no source file, so the section has no build table.

### visit-edit

Edit a booked visit (feature)

| Side | Reps | Clear | Outcome | Cost | Time | Sent back | Findings | Tests | Judge |
|---|---|---|---|---|---|---|---|---|---|
| Team | [r1](runs/v0.8.2/2027-01-01-visit-edit-codex-r1/README.md), [r2](runs/v0.8.2/2027-01-01-visit-edit-codex-r2/README.md), [r3](runs/v0.8.2/2027-01-01-visit-edit-codex-r3/README.md) | 3/3 | finished | $11.33 | 26 min | 3.3 | 6.3 | 9.7 | 2.5 · 2.75 · 3.5 · 4 · 3.75 |
| Generalist | [r1](runs/v0.8.2/2027-01-01-visit-edit-codex-generalist-r1/README.md), [r2](runs/v0.8.2/2027-01-01-visit-edit-codex-generalist-r2/README.md), [r3](runs/v0.8.2/2027-01-01-visit-edit-codex-generalist-r3/README.md) | 3/3 | finished | $7.86 | 15 min | 1.0 | 5.0 | 13.0 | 2.5 · 2.75 · 3.25 · 2.5 · 3.75 |

**How each side built it** (first rep)

| | Team | Generalist |
|---|---|---|
| **Where** | `PetClinicApplication`<br>`Owner`<br>`VisitController` | `Pet`<br>`Visit`<br>`VisitController` |
| **Tests** | 8 in 2 classes | 10 in 3 classes |
| **Docs** | `prd.md` +12<br>`system-design.md` +10<br>1 new decision record +30<br>1 amended decision record +1 | `prd.md` +15<br>`system-design.md` +15<br>`ubiquitous-language.md` +1<br>1 new decision record +31<br>1 amended decision record +1 |
| **Extra** | `PetClinicApplication.java`<br>`Owner.java`<br>`messages_en.properties` | `Pet.java`<br>`Visit.java` |

In every run: `POST /owners/{ownerId}/pets/{petId}/visits/{visitId}/edit`, `messages/messages.properties`, `messages/messages_de.properties`, `messages/messages_es.properties`, `messages/messages_fa.properties`, `messages/messages_hi.properties`, `messages/messages_ja.properties`, `messages/messages_ko.properties`, `messages/messages_pt.properties`, `messages/messages_ru.properties`, `messages/messages_tr.properties`, `owner/VisitController.java`, `pets/createOrUpdateVisitForm.html`, requirement `REQ-VIS-003`.

Reps whose classes differ from the first. Team: r2 (+`Visit` −`Owner` −`PetClinicApplication`), r3 (+`Pet` +`Visit` −`Owner` −`PetClinicApplication`).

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
