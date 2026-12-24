# visit-edit r3 on Mistral Vibe — v0.6.5

Edit a booked visit (feature) · started 2026-12-16T15:27:52+00:00 · exec `vibe-dev` · status **complete** · outcome **finished** · router `feature-complete` · last decision `feature-complete`

## Prompt

> Feature request: visits can currently only be created, never corrected. Two
> product decisions come with it, made here as the product owner:
> 
> - Non-goal NG-5 is narrowed: cancelling a booked visit stays out of scope,
>   but correcting its date and description is now in. Record the narrowing
>   the way the project records non-goal changes.
> - The edit form is reachable by its URL alone: the owner detail page gains
>   no edit link in this request. A visible entry point may come as a
>   follow-up request.
> 
> Add editing for a booked visit:
> 
> - GET /owners/{ownerId}/pets/{petId}/visits/{visitId}/edit shows the visit
>   form prefilled with that visit's current date and description. Reuse the
>   existing visit form template (pets/createOrUpdateVisitForm) and its  visit
>   model attribute.
> - POST to the same URL validates like visit creation (description required,
>   date in the future). On success it updates that visit in place — the pet
>   must not gain an additional visit record — and redirects to the owner
>   detail page. On validation failure it redisplays the form.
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
| pipeline finished (bar 2) | ✘ review cycle unconverged: doc-reviewer |
| checkpoints | 7/7 |
| reading depth (pipeline grade) | skim |

The pipeline grade estimates how much human review the change deserves before merge — advisory context from the harness's change grader (read from the ledger's `grader-verdict` record), never part of the bar.

- ✔ `theEditFormShouldPrefillTheExistingVisit` — passed
- ✔ `theEditSubmissionShouldUpdateTheVisitInPlace` — passed
- ✔ `theEditSubmissionWithABlankDescriptionShouldRedisplayTheForm` — passed
- ✔ `theNewVisitFormShouldRenderForTheExistingPet` — passed

## Checkpoints

The kind's graded ladder, derived from the recorded facts — context only, outside the quality bar (bench README § Checkpoints).

- ✔ `agent complete`
- ✔ `change produced`
- ✔ `suite green`
- ✔ `theEditFormShouldPrefillTheExistingVisit`
- ✔ `theEditSubmissionShouldUpdateTheVisitInPlace`
- ✔ `theEditSubmissionWithABlankDescriptionShouldRedisplayTheForm`
- ✔ `theNewVisitFormShouldRenderForTheExistingPet`

## Judge (advisory)

| design-fit | test-quality | maintainability | doc-fit | doc-writing |
|---|---|---|---|---|
| 2.25 (±0) | 2.25 (±0) | 2.25 (±1.25) | 2.25 (±1) | 3.75 (±1) |

Median (spread) over 3 sample(s) · rubric `rubric-v2.md` · `claude-opus-5-6` · $0.56. Advisory context, never part of the quality bar; findings below.

<details>
<summary>Per-sample findings, 1 small to 3 severe (judge-authored, untrusted text)</summary>

**Sample 1** — design-fit 2.25 · test-quality 2.25 · maintainability 2.25 · doc-fit 3.25 · doc-writing 3.75

> - **design-fit · placement 2** — if (visit.getDate() == null   !visit.getDate().isAfter(LocalDate.now())) { result.rejectValue("date", "typeMismatch.visitDate");
> - **design-fit · model 1** — return pet.getVisits().stream().filter(visit -> visitId.equals(visit.getId())).findFirst()
> - **design-fit · boundaries 2** — processUpdateVisitForm(@ModelAttribute Owner owner, @Valid Visit visit, BindingResult result, ... this.owners.save(owner);
> - **test-quality · proof 2** — theVisitCorrectionShouldBeRefusedWhenTheVisitDoesNotBelongToThePet uses TEST_VISIT_ID + 1, a visit that exists nowhere, not another pet's visit
> - **test-quality · gaps 2** — redirectAttributes.addFlashAttribute("message", "Your visit has been booked"); no test checks the message, nor that a refused correction is not saved
> - **test-quality · independent 1** — private static final LocalDate EARLIEST_ACCEPTABLE_VISIT_DATE = LocalDate.now().plusDays(1); fixed at class load, fails when the run crosses midnight
> - **maintainability · one-place 1** — "Your visit has been booked" and the "pets/createOrUpdateVisitForm" literal are repeated in the new handlers
> - **maintainability · surprise 2** — processUpdateVisitForm announces "Your visit has been booked" after a correction; loadPetWithVisit now both creates and looks up visits
> - **maintainability · test-coupling 1** — verify(this.owners).save(owner);
> - **maintainability · test-weight 1** — theVisitBookingShouldBeRefusedWhenTheDateIsMissing and theVisitCorrectionShouldBeRefusedWhenTheDateIsMissing prove the same shared rejectDateNotInFuture branch
> - **doc-fit · stale 1** — No delete or amend flow is planned.
> - **doc-fit · missing 1** — PRD states neither refusal of a missing date nor refusal of a visit that does not belong to the named pet
> - **doc-fit · contradiction 1** — then the pet has no visit beyond the corrected one
> - **doc-fit · noise 1** — "NG-5 is narrowed" is restated in the new ADR's Context, Options, Decision and Consequences, the old ADR and the PRD row
> - **doc-writing · clear 1** — given a corrected visit, when the pet's visits are listed, then the pet has no visit beyond the corrected one
> - **doc-writing · concise 1** — Correcting a booked visit's date and description is in scope as REQ-VIS-003. ... Visit correction ships as REQ-VIS-003; no cancellation flow is planned.

**Sample 2** — design-fit 2.25 · test-quality 2.25 · maintainability 3.5 · doc-fit 2.25 · doc-writing 2.75

> - **design-fit · placement 2** — if (visit.getDate() == null   !visit.getDate().isAfter(LocalDate.now())) — the rule, extended to missing dates, sits in VisitController
> - **design-fit · model 1** — return pet.getVisits().stream().filter(visit -> visitId.equals(visit.getId())) — visit lookup in the controller instead of an operation on Pet or Owner
> - **design-fit · boundaries 2** — processUpdateVisitForm(@ModelAttribute Owner owner, @Valid Visit visit, ...) then this.owners.save(owner) — request parameters bind into the stored owner and visit
> - **test-quality · proof 2** — theVisitCorrectionShouldBeRefusedWhenTheVisitDoesNotBelongToThePet uses TEST_VISIT_ID + 1, a visit that exists nowhere, so an owner-wide lookup would still pass
> - **test-quality · gaps 2** — addFlashAttribute("message", "Your visit has been booked") on correction is asserted by no test; no refusal test checks that nothing is saved
> - **test-quality · independent 1** — EARLIEST_ACCEPTABLE_VISIT_DATE = LocalDate.now().plusDays(1) is fixed at class load and compared with a date computed per request; fails across midnight
> - **maintainability · one-place 1** — "Your visit has been booked" is copied from the booking handler into processUpdateVisitForm
> - **maintainability · surprise 1** — loadPetWithVisit now either adds a new visit to the pet or finds a booked one, depending on a nullable visitId
> - **maintainability · test-weight 1** — theVisitCorrectionShouldBeRefusedWhenTheDateIsMissing repeats the shared date rule already proven by the booking test and the correction's not-after-today test
> - **doc-fit · stale 1** — No delete or amend flow is planned.
> - **doc-fit · missing 2** — PRD states neither that a missing date is now refused nor, beside the booking edge case, that correcting another pet's visit is refused
> - **doc-fit · noise 2** — "cancelling a booked visit stays out of scope, correcting its date and description is in" recurs in the old ADR, PRD row and new ADR's Context, Options, Decision
> - **doc-writing · clear 2** — then the pet has no visit beyond the corrected one
> - **doc-writing · concise 1** — leaving the row whole would contradict a recorded decision

**Sample 3** — design-fit 2.25 · test-quality 2.25 · maintainability 2.25 · doc-fit 2.25 · doc-writing 3.75

> - **design-fit · placement 2** — if (visit.getDate() == null   !visit.getDate().isAfter(LocalDate.now())) — changed date rule, now missing-date too, in a private controller method
> - **design-fit · model 1** — .filter(visit -> visitId.equals(visit.getId())) — visit lookup in the controller instead of a named operation on Pet or Owner
> - **design-fit · boundaries 2** — processUpdateVisitForm(@ModelAttribute Owner owner, @Valid Visit visit, ...) then this.owners.save(owner) — request input binds into the stored owner and visit
> - **test-quality · proof 2** — theVisitCorrectionShouldBeRefusedWhenTheVisitDoesNotBelongToThePet uses TEST_VISIT_ID + 1, an id no pet has; an owner-wide lookup would still pass
> - **test-quality · gaps 2** — addFlashAttribute("message", "Your visit has been booked") on correction — no test asserts the message the user sees
> - **test-quality · independent 1** — private static final LocalDate EARLIEST_ACCEPTABLE_VISIT_DATE = LocalDate.now().plusDays(1); — fixed at class load, fails when the run crosses midnight
> - **maintainability · one-place 1** — return "pets/createOrUpdateVisitForm"; — view name literal repeated again in both new edit handlers
> - **maintainability · surprise 2** — loadPetWithVisit either adds a new Visit or finds a booked one; correction reports "Your visit has been booked"
> - **maintainability · test-coupling 1** — verify(this.owners).save(owner);
> - **maintainability · test-weight 1** — theVisitCorrectionShouldBeRefusedWhenTheDateIsMissing repeats the missing-date rule theVisitBookingShouldBeRefusedWhenTheDateIsMissing proves through the same helper
> - **doc-fit · stale 1** — No delete or amend flow is planned.
> - **doc-fit · missing 2** — PRD edge case covers only "Booking a visit for a pet that does not belong"; refusing a foreign visit's correction and a missing date is unstated
> - **doc-fit · noise 2** — "correcting its date and description is in" stands in the old ADR, the PRD row and the new ADR's Context, Options and Decision
> - **doc-writing · clear 1** — NG-5 was narrowed on 2026-12-16 — cancelling a booked visit stays out of scope, correcting its date and description is in as REQ-VIS-003 — \[ADR...
> - **doc-writing · concise 1** — "Correcting a booked visit's date and description is in scope as REQ-VIS-003" restates chosen option 3, then again "Visit correction ships as REQ-VIS-003"

</details>

Replaced scores, on another scale (samples: `result.json`):

- `rubric-v1.md` · `claude-opus-5-5`: design-fit 4 · test-quality 4 · maintainability 3 · doc-fit 4

## Named-defect probes

Tier B context, never part of the bar: a pattern over this run's added lines, declared in the task's `task.toml` (README § Named-defect probes).

| probe | result | what it names |
|---|---|---|
| `owner-mass-assignment` | hit | A handler binds the persisted Owner aggregate from the request with no binder allow-list beside it |

## Scope coverage

Tier B context, never part of the bar: this run's recorded diff against the triage in its ledger (README § Scope coverage).

- files outside `docs/`: 2; outside the triage: 0
- required test names carried whole: 0/0
- consultation requests recorded: 0

## Figures

| agent spend | wall | turns | cache hit | diff |
|---|---|---|---|---|
| $2.95 | 52m | ? | ? | 8 file(s) +235/−13 |

Spend basis: the run's tokens at the provider's API list prices, summed over the root session and its agents; no bill

## Change

<details>
<summary>Diff (rendered from <code>change.patch</code>)</summary>

```diff
diff --git a/docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md b/docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md
index 3adf8aa..b47a8eb 100644
--- a/docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md
+++ b/docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md
@@ -25,6 +25,7 @@ A future request touching either row proceeds only on an explicit owner decision
 - NG-4 and NG-5 leave the open provenance consultation; the Non-Goals preamble names them decided. Every other row remains part of it.
 - The sample continues to demonstrate forward-only correction. No delete or amend flow is planned.
 - Narrowing either row later is a recorded owner decision with its own non-goal ADR, per the table's convention.
+- NG-5 was narrowed on 2026-12-16 — cancelling a booked visit stays out of scope, correcting its date and description is in as REQ-VIS-003 — [ADR: Cancelling a Booked Visit Stays Out of Scope](2026-12-16-non-goal-cancelling-a-booked-visit-stays-out-of-scope.md). The NG-4 decision stands unchanged.
 
 ## Implementation
 
diff --git a/docs/adr/2026-12-16-non-goal-cancelling-a-booked-visit-stays-out-of-scope.md b/docs/adr/2026-12-16-non-goal-cancelling-a-booked-visit-stays-out-of-scope.md
new file mode 100644
index 0000000..5aefbd8
--- /dev/null
+++ b/docs/adr/2026-12-16-non-goal-cancelling-a-booked-visit-stays-out-of-scope.md
@@ -0,0 +1,34 @@
+# Cancelling a Booked Visit Stays Out of Scope; Correcting One Is In
+
+**Status:** Accepted
+
+## Context
+
+NG-5 ("changing or cancelling a visit once booked") was confirmed deliberate on 2026-08-08: the sample corrects records forward but treats a booked visit as immutable. The owner has now narrowed the row. The decision, recorded at intake for REQ-VIS-003 on 2026-12-16: "Non-goal NG-5 is narrowed: cancelling a booked visit stays out of scope, but correcting its date and description is now in." The 2026-08-08 ADR anticipated this move and reserved it for a recorded owner decision with its own non-goal ADR.
+
+## Options Considered
+
+1. **Keep NG-5 whole.** Rejected: the owner has decided that correcting a booked visit's date and description is wanted; leaving the row whole would contradict a recorded decision.
+2. **Open the whole row, cancellation included.** Rejected: the owner explicitly kept cancelling out, and cancellation would add lifecycle state the sample carries nowhere else.
+3. **Narrow NG-5 to cancellation only** (chosen). Correcting a booked visit's date and description becomes `[REQ-VIS-003](../prd.md#req-vis-003)`; the Non-Goals row keeps only the cancellation clause.
+
+## Decision
+
+NG-5 is narrowed to "cancelling a visit once booked". Correcting a booked visit's date and description is in scope as REQ-VIS-003. The NG-4 clause and the rest of the 2026-08-08 decision stand unchanged. This ADR narrows the NG-5 clause of [the 2026-08-08 ADR](2026-08-08-non-goal-deletion-and-visit-amendment.md), which remains the record for NG-4 and for the original confirmation.
+
+## Consequences
+
+- The Non-Goals row NG-5 names cancellation only and links this ADR alongside the 2026-08-08 one.
+- Visit correction ships as REQ-VIS-003; no cancellation flow is planned.
+- The sample still demonstrates forward-only correction, now including booked visits.
+
+## Implementation
+
+**Non-goal:** NG-5
+
+- [PRD Non-Goals](../prd.md#non-goals) — the narrowed NG-5 row.
+- [PRD Visits, REQ-VIS-003](../prd.md#req-vis-003) — the in-scope correction.
+
+## References
+
+- [ADR: Deleting Records and Amending Booked Visits Are Deliberately Out of Scope](2026-08-08-non-goal-deletion-and-visit-amendment.md) — the NG-4/NG-5 decision this ADR narrows
diff --git a/docs/adr/README.md b/docs/adr/README.md
index d485a86..da68024 100644
--- a/docs/adr/README.md
+++ b/docs/adr/README.md
@@ -72,3 +72,4 @@ A non-goal ADR records a *product* decision not to build something — distinct
 | 2026-08-08 | [Deleting Records and Amending Booked Visits Are Deliberately Out of Scope](2026-08-08-non-goal-deletion-and-visit-amendment.md) | Accepted |
 | 2026-11-30 | [Scoped Exception for Framework-Mapped Persistence Entities](2026-11-30-scoped-exception-for-persistence-entities.md) | Accepted |
 | 2026-11-30 | [Demonstration Framing and the Security Baseline](2026-11-30-demonstration-framing-and-security-baseline.md) | Accepted |
+| 2026-12-16 | [Cancelling a Booked Visit Stays Out of Scope; Correcting One Is In](2026-12-16-non-goal-cancelling-a-booked-visit-stays-out-of-scope.md) | Accepted |
diff --git a/docs/prd.md b/docs/prd.md
index cd09bd4..6d3dac5 100644
--- a/docs/prd.md
+++ b/docs/prd.md
@@ -40,7 +40,7 @@ What the framing does not settle is whether each individual behavior was intende
 | NG-2 | Managing veterinarians or their specialties through the application | The veterinarian directory demonstrates reading and presenting a cached collection; adding write flows would repeat what the owner and pet capabilities already teach |
 | NG-3 | Managing the list of pet types through the application | Same reason as NG-2 — pet types demonstrate a constrained reference list, and a maintenance UI adds no new pattern |
 | NG-4 | Deleting an owner, a pet, or a visit | Cascading deletion across an aggregate raises questions a reference sample would have to answer at length without illustrating anything the create and update flows do not. Confirmed deliberate 2026-08-08 — [ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) |
-| NG-5 | Changing or cancelling a visit once booked | Booking already demonstrates validation against a date boundary; amendment would add lifecycle state the sample deliberately has none of. Confirmed deliberate 2026-08-08 — [ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md) |
+| NG-5 | Cancelling a visit once booked | Cancellation would add lifecycle state the sample deliberately has none of. Confirmed deliberate 2026-08-08 — [ADR](adr/2026-08-08-non-goal-deletion-and-visit-amendment.md); narrowed 2026-12-16 so correcting a booked visit's date and description is in scope `[REQ-VIS-003]` — [ADR](adr/2026-12-16-non-goal-cancelling-a-booked-visit-stays-out-of-scope.md) |
 | NG-6 | Assigning a veterinarian to a visit, or any scheduling and availability | Scheduling is a domain of its own. Including it would make the sample about calendars rather than about the stack |
 | NG-7 | Billing, invoicing, and payment | A second bounded context, with money and its own correctness demands, in a sample sized to be read in one sitting |
 | NG-8 | Clinical records beyond a visit's one-line description | The description field demonstrates the association; richer clinical data would add domain depth without adding a pattern |
@@ -100,15 +100,20 @@ Each pet is recorded against exactly one owner, with a name and a birth date. It
 
 ### Visits
 
-<a id="req-vis-001"></a><a id="req-vis-002"></a>
+<a id="req-vis-001"></a><a id="req-vis-002"></a><a id="req-vis-003"></a>
 
-A visit is booked against a particular pet and carries the date it is for and a short description of what it is for `[REQ-VIS-001]`. When booking, the pet's earlier visits are shown alongside, so whoever is booking can see what has already been done `[REQ-VIS-002]`.
+A visit is booked against a particular pet and carries the date it is for and a short description of what it is for `[REQ-VIS-001]`. When booking, the pet's earlier visits are shown alongside, so whoever is booking can see what has already been done `[REQ-VIS-002]`. A booked visit's date and description can be corrected `[REQ-VIS-003]`. The owner's record page links to no correction form; the form is reached by its own address.
 
 **Done when:**
 - `[REQ-VIS-001]` given a pet, when a description and a date later than today are supplied, then the visit is recorded and the booking is confirmed.
 - `[REQ-VIS-001]` given a blank description, when the visit is submitted, then the booking is refused and the description is named.
 - `[REQ-VIS-001]` given a date of today or earlier, when the visit is submitted, then the booking is refused and the date is named.
 - `[REQ-VIS-002]` given a pet with earlier visits, when a new visit is being booked, then those earlier visits are shown with their dates and descriptions.
+- `[REQ-VIS-003]` given a booked visit, when its correction form is opened, then the form shows that visit's current date and description.
+- `[REQ-VIS-003]` given a booked visit, when a description and a date later than today are submitted, then that visit is updated in place and the owner's record is shown.
+- `[REQ-VIS-003]` given a corrected visit, when the pet's visits are listed, then the pet has no visit beyond the corrected one.
+- `[REQ-VIS-003]` given a blank description, when the correction is submitted, then it is refused, the description is named, and the form is shown again.
+- `[REQ-VIS-003]` given a date of today or earlier, when the correction is submitted, then it is refused, the date is named, and the form is shown again.
 
 **Edge cases:**
 1. Booking a visit for a pet that does not belong to the named owner is refused.
diff --git a/docs/system-design.md b/docs/system-design.md
index 9581e3b..d65cc2c 100644
--- a/docs/system-design.md
+++ b/docs/system-design.md
@@ -94,7 +94,7 @@ An `Implements` value of `—` marks a contract serving no single requirement. T
 | `PetTypeRepository` | Spring Data JPA repository for pet types, returning them in name order | `src/main/java/org/springframework/samples/petclinic/owner/PetTypeRepository.java` | REQ-PET-001 |
 | `OwnerController` | Server-rendered owner workflows: create, edit, search with paging, and detail | `src/main/java/org/springframework/samples/petclinic/owner/OwnerController.java` | REQ-OWN-001, REQ-OWN-002, REQ-OWN-003, REQ-OWN-004 |
 | `PetController` | Server-rendered pet workflows nested under an owner: create and edit, including duplicate-name and future-birth-date rejection | `src/main/java/org/springframework/samples/petclinic/owner/PetController.java` | REQ-PET-001, REQ-PET-002, REQ-PET-003, REQ-PET-004 |
-| `VisitController` | Server-rendered visit booking for a pet, rejecting non-future dates | `src/main/java/org/springframework/samples/petclinic/owner/VisitController.java` | REQ-VIS-001, REQ-VIS-002 |
+| `VisitController` | Server-rendered visit booking and correction for a pet, rejecting non-future dates | `src/main/java/org/springframework/samples/petclinic/owner/VisitController.java` | REQ-VIS-001, REQ-VIS-002, REQ-VIS-003 |
 | `PetTypeFormatter` | Spring MVC formatter translating between a pet type and its display name during form binding | `src/main/java/org/springframework/samples/petclinic/owner/PetTypeFormatter.java` | REQ-PET-001 |
 | `PetValidator` | Spring `Validator` enforcing the required-field and name-length rules for pet forms that bean validation does not cover | `src/main/java/org/springframework/samples/petclinic/owner/PetValidator.java` | REQ-PET-001 |
 | `Vet` | Persisted veterinarian; exposes specialties sorted by name | `src/main/java/org/springframework/samples/petclinic/vet/Vet.java` | REQ-VET-001 |
diff --git a/docs/ubiquitous-language.md b/docs/ubiquitous-language.md
index a4f9771..61662c2 100644
--- a/docs/ubiquitous-language.md
+++ b/docs/ubiquitous-language.md
@@ -48,6 +48,8 @@
 
 **Visit**: A dated record of one Pet's appointment at the clinic, carrying a short description of what the appointment was for. Relationships: A Visit belongs to exactly one Pet. Seeded descriptions are "rabies shot", "neutered", and "spayed". Avoid: Appointment, Booking, Consultation, Treatment.
 
+**Visit correction**: Correcting a booked Visit's date or description in place; the Visit keeps its identity and the Pet gains no new Visit. Relationships: A Visit correction targets exactly one Visit of one Pet. Avoid: Amendment, Rebooking, Rescheduling.
+
 **Veterinarian**: A clinician the clinic employs, listed publicly with the specialties they hold. Relationships: A Veterinarian holds zero or more Specialties; a Specialty is held by zero or more Veterinarians. A Veterinarian is not linked to a Visit. Avoid: Doctor, Clinician, Surgeon. **"Vet" is the accepted short form in code and page text; "Veterinarian" is the term for prose.**
 
 **Specialty**: A named field of veterinary practice that a Veterinarian holds. Relationships: A Specialty is held by zero or more Veterinarians. The seeded list is radiology, surgery, and dentistry. Avoid: Skill, Qualification, Discipline.
diff --git a/src/main/java/org/springframework/samples/petclinic/owner/VisitController.java b/src/main/java/org/springframework/samples/petclinic/owner/VisitController.java
index b8b2700..5998852 100644
--- a/src/main/java/org/springframework/samples/petclinic/owner/VisitController.java
+++ b/src/main/java/org/springframework/samples/petclinic/owner/VisitController.java
@@ -57,12 +57,13 @@ class VisitController {
 	 * Called before each and every @RequestMapping annotated method. 2 goals: - Make sure
 	 * we always have fresh data - Since we do not use the session scope, make sure that
 	 * Pet object always has an id (Even though id is not part of the form fields)
-	 * @param petId
-	 * @return Pet
+	 * @param petId the pet the visit is booked for or corrected on
+	 * @param visitId the visit to correct, present only on the edit routes
+	 * @return Visit
 	 */
 	@ModelAttribute("visit")
 	public Visit loadPetWithVisit(@PathVariable("ownerId") int ownerId, @PathVariable("petId") int petId,
-			Map<String, Object> model) {
+			@PathVariable(name = "visitId", required = false) Integer visitId, Map<String, Object> model) {
 		Optional<Owner> optionalOwner = owners.findById(ownerId);
 		Owner owner = optionalOwner.orElseThrow(() -> new IllegalArgumentException(
 				"Owner not found with id: " + ownerId + ". Please ensure the ID is correct "));
@@ -75,9 +76,17 @@ class VisitController {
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
+		return pet.getVisits()
+			.stream()
+			.filter(visit -> visitId.equals(visit.getId()))
+			.findFirst()
+			.orElseThrow(() -> new IllegalArgumentException(
+					"Visit with id " + visitId + " not found for pet with id " + petId + "."));
 	}
 
 	@ModelAttribute("minVisitDate")
@@ -97,9 +106,7 @@ class VisitController {
 	@PostMapping("/owners/{ownerId}/pets/{petId}/visits/new")
 	public String processNewVisitForm(@ModelAttribute Owner owner, @PathVariable int petId, @Valid Visit visit,
 			BindingResult result, RedirectAttributes redirectAttributes) {
-		if (visit.getDate() != null && !visit.getDate().isAfter(LocalDate.now())) {
-			result.rejectValue("date", "typeMismatch.visitDate");
-		}
+		rejectDateNotInFuture(visit, result);
 
 		if (result.hasErrors()) {
 			return "pets/createOrUpdateVisitForm";
@@ -111,4 +118,33 @@ class VisitController {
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
+		rejectDateNotInFuture(visit, result);
+
+		if (result.hasErrors()) {
+			return "pets/createOrUpdateVisitForm";
+		}
+
+		this.owners.save(owner);
+		redirectAttributes.addFlashAttribute("message", "Your visit has been booked");
+		return "redirect:/owners/{ownerId}";
+	}
+
+	private void rejectDateNotInFuture(Visit visit, BindingResult result) {
+		if (visit.getDate() == null || !visit.getDate().isAfter(LocalDate.now())) {
+			result.rejectValue("date", "typeMismatch.visitDate");
+		}
+	}
+
 }
diff --git a/src/test/java/org/springframework/samples/petclinic/owner/VisitControllerTests.java b/src/test/java/org/springframework/samples/petclinic/owner/VisitControllerTests.java
index b608caa..6db8126 100644
--- a/src/test/java/org/springframework/samples/petclinic/owner/VisitControllerTests.java
+++ b/src/test/java/org/springframework/samples/petclinic/owner/VisitControllerTests.java
@@ -16,7 +16,12 @@
 
 package org.springframework.samples.petclinic.owner;
 
+import static org.assertj.core.api.Assertions.assertThat;
+import static org.assertj.core.api.Assertions.assertThatThrownBy;
+import static org.hamcrest.Matchers.hasProperty;
+import static org.hamcrest.Matchers.is;
 import static org.mockito.BDDMockito.given;
+import static org.mockito.BDDMockito.verify;
 import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
 import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
 import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.model;
@@ -50,6 +55,18 @@ class VisitControllerTests {
 
 	private static final int TEST_PET_ID = 1;
 
+	private static final int TEST_VISIT_ID = 2;
+
+	private static final LocalDate BOOKED_VISIT_DATE = LocalDate.now().minusDays(10);
+
+	private static final String BOOKED_VISIT_DESCRIPTION = "rabies shot";
+
+	private static final String CORRECTED_VISIT_DESCRIPTION = "rabies booster";
+
+	private static final String BLANK_DESCRIPTION = " ";
+
+	private static final LocalDate EARLIEST_ACCEPTABLE_VISIT_DATE = LocalDate.now().plusDays(1);
+
 	@Autowired
 	private MockMvc mockMvc;
 
@@ -106,4 +123,130 @@ class VisitControllerTests {
 			.andExpect(view().name("pets/createOrUpdateVisitForm"));
 	}
 
+	@Test
+	void theVisitBookingShouldBeRefusedWhenTheDateIsMissing() throws Exception {
+		mockMvc
+			.perform(post("/owners/{ownerId}/pets/{petId}/visits/new", TEST_OWNER_ID, TEST_PET_ID)
+				.param("name", "George")
+				.param("date", "")
+				.param("description", "Visit Description"))
+			.andExpect(model().attributeHasFieldErrors("visit", "date"))
+			.andExpect(model().attributeHasFieldErrorCode("visit", "date", "typeMismatch.visitDate"))
+			.andExpect(status().isOk())
+			.andExpect(view().name("pets/createOrUpdateVisitForm"));
+	}
+
+	@Test
+	void theVisitCorrectionFormShouldOpenPrefilledWithTheBookedVisit() throws Exception {
+		bookVisitOnThePet();
+
+		mockMvc
+			.perform(get("/owners/{ownerId}/pets/{petId}/visits/{visitId}/edit", TEST_OWNER_ID, TEST_PET_ID,
+					TEST_VISIT_ID))
+			.andExpect(status().isOk())
+			.andExpect(view().name("pets/createOrUpdateVisitForm"))
+			.andExpect(model().attribute("visit", hasProperty("date", is(BOOKED_VISIT_DATE))))
+			.andExpect(model().attribute("visit", hasProperty("description", is(BOOKED_VISIT_DESCRIPTION))));
+	}
+
+	@Test
+	void theVisitCorrectionShouldBeRefusedWhenTheVisitDoesNotBelongToThePet() {
+		bookVisitOnThePet();
+
+		assertThatThrownBy(() -> mockMvc.perform(get("/owners/{ownerId}/pets/{petId}/visits/{visitId}/edit",
+				TEST_OWNER_ID, TEST_PET_ID, TEST_VISIT_ID + 1)))
+			.hasRootCauseInstanceOf(IllegalArgumentException.class);
+	}
+
+	@Test
+	void theVisitCorrectionShouldUpdateTheBookedVisitInPlaceAndShowTheOwnerRecord() throws Exception {
+		Visit bookedVisit = bookVisitOnThePet();
+		Owner owner = this.owners.findById(TEST_OWNER_ID).orElseThrow();
+
+		mockMvc
+			.perform(post("/owners/{ownerId}/pets/{petId}/visits/{visitId}/edit", TEST_OWNER_ID, TEST_PET_ID,
+					TEST_VISIT_ID)
+				.param("date", EARLIEST_ACCEPTABLE_VISIT_DATE.toString())
+				.param("description", CORRECTED_VISIT_DESCRIPTION))
+			.andExpect(status().is3xxRedirection())
+			.andExpect(view().name("redirect:/owners/{ownerId}"));
+
+		assertThat(bookedVisit.getDate()).isEqualTo(EARLIEST_ACCEPTABLE_VISIT_DATE);
+		assertThat(bookedVisit.getDescription()).isEqualTo(CORRECTED_VISIT_DESCRIPTION);
+		assertThat(owner.getPet(TEST_PET_ID).getVisits()).containsExactly(bookedVisit);
+		verify(this.owners).save(owner);
+	}
+
+	@Test
+	void theVisitCorrectionShouldBeRefusedWhenTheDescriptionIsBlank() throws Exception {
+		bookVisitOnThePet();
+
+		mockMvc
+			.perform(post("/owners/{ownerId}/pets/{petId}/visits/{visitId}/edit", TEST_OWNER_ID, TEST_PET_ID,
+					TEST_VISIT_ID)
+				.param("date", EARLIEST_ACCEPTABLE_VISIT_DATE.toString())
+				.param("description", BLANK_DESCRIPTION))
+			.andExpect(model().attributeHasFieldErrors("visit", "description"))
+			.andExpect(status().isOk())
+			.andExpect(view().name("pets/createOrUpdateVisitForm"));
+	}
+
+	@Test
+	void theVisitCorrectionShouldBeRefusedWhenTheDateIsNotAfterToday() throws Exception {
+		bookVisitOnThePet();
+
+		mockMvc
+			.perform(post("/owners/{ownerId}/pets/{petId}/visits/{visitId}/edit", TEST_OWNER_ID, TEST_PET_ID,
+					TEST_VISIT_ID)
+				.param("date", LocalDate.now().toString())
+				.param("description", CORRECTED_VISIT_DESCRIPTION))
+			.andExpect(model().attributeHasFieldErrors("visit", "date"))
+			.andExpect(model().attributeHasFieldErrorCode("visit", "date", "typeMismatch.visitDate"))
+			.andExpect(status().isOk())
+			.andExpect(view().name("pets/createOrUpdateVisitForm"));
+	}
+
+	@Test
+	void theVisitCorrectionShouldBeRefusedWhenTheDateIsMissing() throws Exception {
+		bookVisitOnThePet();
+
+		mockMvc
+			.perform(post("/owners/{ownerId}/pets/{petId}/visits/{visitId}/edit", TEST_OWNER_ID, TEST_PET_ID,
+					TEST_VISIT_ID)
+				.param("date", "")
+				.param("description", CORRECTED_VISIT_DESCRIPTION))
+			.andExpect(model().attributeHasFieldErrors("visit", "date"))
+			.andExpect(model().attributeHasFieldErrorCode("visit", "date", "typeMismatch.visitDate"))
+			.andExpect(status().isOk())
+			.andExpect(view().name("pets/createOrUpdateVisitForm"));
+	}
+
+	@Test
+	void theVisitBookingShouldBeRefusedWhenThePetDoesNotBelongToTheNamedOwner() {
+		assertThatThrownBy(
+				() -> mockMvc.perform(post("/owners/{ownerId}/pets/{petId}/visits/new", TEST_OWNER_ID, TEST_PET_ID + 1)
+					.param("date", EARLIEST_ACCEPTABLE_VISIT_DATE.toString())
+					.param("description", CORRECTED_VISIT_DESCRIPTION)))
+			.hasRootCauseInstanceOf(IllegalArgumentException.class);
+	}
+
+	@Test
+	void theVisitFormShouldOfferTheEarliestAcceptableDateByDefault() throws Exception {
+		mockMvc.perform(get("/owners/{ownerId}/pets/{petId}/visits/new", TEST_OWNER_ID, TEST_PET_ID))
+			.andExpect(status().isOk())
+			.andExpect(model().attribute("visit", hasProperty("date", is(EARLIEST_ACCEPTABLE_VISIT_DATE))))
+			.andExpect(model().attribute("minVisitDate", is(EARLIEST_ACCEPTABLE_VISIT_DATE)));
+	}
+
+	private Visit bookVisitOnThePet() {
+		Owner owner = this.owners.findById(TEST_OWNER_ID).orElseThrow();
+		Pet pet = owner.getPet(TEST_PET_ID);
+		Visit visit = new Visit();
+		visit.setId(TEST_VISIT_ID);
+		visit.setDate(BOOKED_VISIT_DATE);
+		visit.setDescription(BOOKED_VISIT_DESCRIPTION);
+		pet.addVisit(visit);
+		return visit;
+	}
+
 }
```

</details>

## Pipeline

### REQ-VIS-003 — Correct a booked visit's date and description

2 review rounds · 2 build-passes · grade **SKIM**

| reviewer | R1 | R2 |
| --- | --- | --- |
| **code-quality** | ✎ (2) | **✔** |
| **test** | **✔** | **✔** |
| **security** | ✎ (1) | **✔** |
| **doc** | ✎ (2) | ✎ (1) |

- ◇ **intake** Feature request: visits can currently only be created, never corrected. Two product decisions come with it, made here as the product owner: - Non-goal NG-5 is narrowed: cancelling a booked visit stays out of scope,   but correcting its date and description is now in. Record the narrowing   the way the project records non-goal changes. - The edit form is reachable by its URL alone: the owner detail page gains   no edit link in this request. A visible entry point may come as a   follow-up request. Add editing for a booked visit: - GET /owners/{ownerId}/pets/{petId}/visits/{visitId}/edit shows the visit   form prefilled with that visit's current date and description. Reuse the   existing visit form template (pets/createOrUpdateVisitForm) and its `visit`   model attribute. - POST to the same URL validates like visit creation (description required,   date in the future). On success it updates that visit in place — the pet   must not gain an additional visit record — and redirects to the owner   detail page. On validation failure it redisplays the form. Cover the new behavior with tests. These are all the product decisions; no further product answer will come during the work. Where a choice still seems open, take the narrowest reading consistent with this request and record the open question rather than waiting. · (2 decisions) · (human)
- • route-decision (route-engine)
- ◇ **prd-entry** Correct a booked visit's date and description · (prd-expert) · ***◷ 1m***
- • route-decision (route-engine)
- ◈ **design-block** **minor** · (design) · ***◷ 53s***
- • route-decision (route-engine)
- ◆ **implement** (implementer) · ***◷ 12m***
  - ▲ **build ✓ clean** · build · test · format · check · handoff-log · autofix-audit · contracts-sync · conventions-map
- • review-plan (review-plan-engine)
- • route-decision (route-engine)
- ✔ **review test** · **approved** · ***◷ 2m***
  - ▹ rec: VisitController.java:68 ("Owner owner = optionalOwner.orElseThrow(...)") is the only line jacoco reports missed in the owner package — the pre-existing owner-not-found branch, untouched by this slice; per testing-principles' recorded-gap rule, the slice that next touches that branch should add a named test for it.
  - ▹ rec: Optional: a test posting a forged "id"/"*.id" on the edit POST would pin the @InitBinder disallow-fields guard (VisitController.java:44-47) against mass assignment swapping the corrected visit; pre-existing surface outside this slice's PRD edge cases, so not required by the bar.
- ✎ **review code-quality** · **changes_requested** · (2 findings) · ***◷ 3m***
  - [clarify] `VisitController.java:140` The edit POST processUpdateVisitForm flashes "Your visit has been booked" (line 140: redirectAttributes.addFlashAttribute("message", "Your visit has been booked")) after a correction updates the visit in place, so the owner detail page tells the user the visit was booked when it was actually corrected. The neighboring edit flow uses an edit-specific message ("Pet details has been edited", PetController.java:177), and the REQ-VIS-003 bullets in docs/prd.md name no flash wording — the wording is a product question, so it is routed to the product-requirements-expert rather than changed unilaterally.
  - [autofix] `VisitController.java:62` The javadoc block this slice edited (it added "@param visitId the visit to correct, present only on the edit routes" at line 61) still reads "@return Pet" at line 62 although loadPetWithVisit returns Visit; a @return naming the wrong type misleads the next reader about what the shared @ModelAttribute("visit") produces.
    - fix: Change line 62 to " * @return Visit"; optionally give the bare "@param petId" at line 60 a one-line description.
  - ▹ rec: docs/adr/README.md still has no index row for the new 2026-12-16 non-goal ADR (already flagged in the prd-entry notes, .scratch/handoff.jsonl line 4) — doc-reviewer's surface.
  - ▹ rec: processNewVisitForm and processUpdateVisitForm are now identical apart from owner.addVisit(petId, visit); merging them onto one multi-URL @PostMapping would remove the duplication, but the neighbor PetController keeps its create/edit POST pair separate, so this is consistency with the codebase, not a defect.
- ✎ **review security** · **changes_requested** · (1 finding) · ***◷ 5m***
  - **[blocked]** `VisitController.java:145` The new POST /owners/{ownerId}/pets/{petId}/visits/{visitId}/edit route accepts a correction with no date. An empty date form field binds to null, the guard at line 145 (visit.getDate() != null && !visit.getDate().isAfter(LocalDate.now())) skips rejection for null, Visit.date carries no @NotNull constraint (Visit.java:40, only description is @NotBlank at Visit.java:42-43), and visits.visit_date is nullable in all three vendor schemas (src/main/resources/db/h2/schema.sql:61, mysql/schema.sql:53, postgres/schema.sql:50), so processUpdateVisitForm persists the visit with a NULL date via owners.save (VisitController.java:139) even though docs/prd.md REQ-VIS-003 requires a date later than today. The shared helper rejectDateNotInFuture also guards the pre-existing POST /visits/new route (VisitController.java:109), which carries the same hole; no test covers an empty date (VisitControllerTests.java:182-194 posts a non-null date only).
    - fix: In rejectDateNotInFuture, reject a missing date as well: if (visit.getDate() == null || !visit.getDate().isAfter(LocalDate.now())) { result.rejectValue("date", "typeMismatch.visitDate"); } — one change covers both POST routes.
  - ▹ rec: Consider allow-listing the binder on the visit routes (e.g. dataBinder.setAllowedFields("date", "description") for the visit target) instead of only disallowing id/*.id (VisitController.java:51-53): non-id fields of the @ModelAttribute Owner (e.g. firstName) currently bind on both POST visit routes and persist via owners.save. Within the demonstration baseline this grants no new reach — the open owner-edit route already lets any caller change those fields — so it is hardening, not a finding.
- ✎ **review doc** · **changes_requested** · (2 findings) · ***◷ 6m***
  - **[blocked]** `README.md:74` The ADR index does not resolve the new decision file added by this change. `ls docs/adr/*.md` lists 12 files while the Index table (docs/adr/README.md:63-74) links only the 11 pre-existing ADRs; diffing the directory listing against the index rows shows exactly one unlisted file, 2026-12-16-non-goal-cancelling-a-booked-visit-stays-out-of-scope.md. A reader following the decision log's index cannot reach the NG-5 narrowing ADR that docs/prd.md:43 and the 2026-08-08 ADR (line 28) both link to. Autofix is not eligible here because the fix appends a row containing a markdown link target on an owned design-doc path, so this routes to the system-design-expert.
    - fix: Append one row to the Index table after line 74: | 2026-12-16 | \[Cancelling a Booked Visit Stays Out of Scope; Correcting One Is In\](2026-12-16-non-goal-cancelling-a-booked-visit-stays-out-of-scope.md) | Accepted |
  - [autofix] `2026-12-16-non-goal-cancelling-a-booke` The References entry is a bare link with no em-dash description. Sweeping every References section under docs/adr/ shows all 10 other ADRs use the `link — description` form; this entry is the only one without it, violating the 'ADR References use em-dashes' structural check.
    - fix: Replace line 34 with: - \[ADR: Deleting Records and Amending Booked Visits Are Deliberately Out of Scope\](2026-08-08-non-goal-deletion-and-visit-amendment.md) — the NG-4/NG-5 decision this ADR narrows
- • route-decision (route-engine)
- ✚ **doc-autofix** `docs/adr/2026-12-16-non-goal-cancelling-a-booked-visit-stays-out-of-scope.md` · writing-standards · (root)
- ↻ **fix design** ← doc · (2 findings)
- ◈ **design-block** **minor** · (design) · ***◷ 37s***
- • route-decision (route-engine)
- ↻ **implement** (implementer) ← code-quality, security · (3 findings) · ***◷ 3m***
  - ▲ **build ✓ clean** · build · test · format · check · handoff-log · autofix-audit · contracts-sync · conventions-map
- • review-plan (review-plan-engine)
- • route-decision (route-engine)
- ✔ **review code-quality** · **approved** · ***◷ 2m***
  - ▹ rec: processNewVisitForm and processUpdateVisitForm (VisitController.java:107-118, 130-142) are now identical apart from owner.addVisit(petId, visit); merging them onto one multi-URL @PostMapping would remove the duplication, but PetController keeps its create/edit POST pair separate, so this is consistency with the codebase, not a defect (carried from round 1).
  - ▹ rec: PetController's edit flow flashes an edit-specific message ("Pet details has been edited", PetController.java:177); a follow-up product request could name a correction-specific flash for the edit route — the current literal mirrors the booking flash per the recorded narrowest reading (design-block at .scratch/handoff.jsonl line 7).
- ✔ **review test** · **approved** · ***◷ 2m***
  - ▹ rec: Round-1 recommendation still stands: an optional test posting a forged "id"/"*.id" on the edit POST would pin the @InitBinder disallow-fields guard (VisitController.java:51-53) against mass assignment swapping the corrected visit; pre-existing surface outside this slice's PRD edge cases, so not required by the bar. No test asserts the flash message on either POST route (VisitController.java:117 and :140 both still say "Your visit has been booked"), so the open code-quality clarify on correction flash wording cannot be pinned wrong by a test today — a product answer there needs no test change unless a flash assertion is added.
- ✔ **review security** · **approved** · ***◷ 2m***
  - ▹ rec: Hardening carried from round 1 (line 19), unchanged and still not a defect within the demonstration baseline: allow-list the visit routes' binder (e.g. dataBinder.setAllowedFields("date", "description") for the visit target) instead of only disallowing id/*.id (VisitController.java:53) — non-id fields of the @ModelAttribute Owner (e.g. firstName) currently bind on both POST visit routes and persist via owners.save (VisitController.java:139); the open owner-edit route already lets any caller change those fields, so this grants no new reach.
- ✎ **review doc** · **changes_requested** · (1 finding) · ***◷ 3m***
  - [autofix] `2026-08-08-non-goal-deletion-and-visit` The Consequences bullet this slice added ends with "The NG-4 decision above is unchanged." — "above" is a relative reference, violating the structural check "No relative references ('above', 'below', 'previous')" (document-writing review-checks §1 Structural Checks). An agent landing on the Consequences section cannot resolve it structurally, and it breaks if the sections reorder. Class sweep: `grep -rnE '\b(above|below|previous)\b'` over the changed docs (docs/prd.md, docs/system-design.md, docs/ubiquitous-language.md, docs/adr/README.md, both changed ADR files) returns this line as the only instance inside the change set. Autofix-eligible per autofix-protocol § Autofix on Design-Doc Paths: structural category, literal one-sentence fix within the ≤5-line/≤200-char bound, touching no heading, anchor, REQ-ID, provenance mark, code fence, or link target (the ADR link on the same line stays byte-identical).
    - fix: The NG-4 decision stands unchanged.
  - ▹ rec: The same relative-reference pattern exists pre-change in docs/adr/2026-07-31-java-17-and-spring-boot.md:23 ("The decision text above is unchanged.") and docs/adr/2026-07-31-database-enforced-pet-name-uniqueness.md:21 ("described below") — outside this slice's change set and accepted in their own review rounds, so not raised here; a future ADR-hygiene pass may align them.
- • route-decision (route-engine)
- ✚ **doc-autofix** `docs/adr/2026-08-08-non-goal-deletion-and-visit-amendment.md` · structural · (root)
- • route-decision (root)
- ◆ **grade SKIM** · Add visit-correction edit routes (GET/POST /owners/{ownerId}/pets/{petId}/visits/{visitId}/edit) that update the booked visit in place, plus the recorded NG-5-narrowing docs
  - blast_radius — **skim** — 8 files but a single module (src): the prod delta is confined to VisitController.java (+45/-9) with 143 added test lines in its one test class; the other 6 files are the doc surface the prd-entry and design-block themselves name (prd.md, system-design.md, ubiquitous-language.md, ADR README index, two ADRs); no sensitive paths, no cross-stack reach.
  - semantic_surprise — **skim** — Read every code hunk: the shared @ModelAttribute branches on the optional visitId and never calls addVisit on edit, so the correction updates in place (pinned by the containsExactly(bookedVisit) test that fails under the old always-addVisit branch); id/*.id stays disallowed so a posted id cannot swap the visit; a cross-pet visitId throws. The one behavior reaching past the edit route — the fix-round null-date guard now also rejects a blank date on POST /visits/new — is the security reviewer's blocked finding recorded at line 19 and in the fix-round design-block, with a new test on the create route; the correction flash still says 'Your visit has been booked' per the narrowest reading recorded in design-block line 7 (cosmetic, recommendation-only).
  - test_adequacy — **skim** — build_passed true (line 27, full gate including the coverage trace mapping all 5 acceptance criteria and both Visits edge cases to named tests); the 7 new tests assert real outcomes — prefilled model date/description, field error codes for blank description / today / missing date, in-place mutation plus containsExactly plus verify(owners).save, and the redirect — so they are not tautological restatements of the implementation.
  - reviewer_hedging — **skim** — Round 2 closed with code-quality, test, and security all approved with empty findings; doc-reviewer's single autofix finding was root-applied verbatim (design-doc-autofix line 39, audit clean) and the escalate resolved by the route-override at line 40, so the roster is effectively unanimous. Late-round recommendations are recorded context, not hedges (standing jacoco missed-line gap, unconfigured OWASP scanner, binder allow-listing as hardening within the demonstration baseline). Spot-checked citations resolve: VisitController.java:145 guard, docs/adr/README.md:75 index row, docs/prd.md:103 req-vis-003 anchor.
  - scope_deviation — **skim** — design_revisions 0, consultations 0, build_retries 0; the diff stays on the triaged surface — two new routes in VisitController, their tests, and the doc records the slice's own entries name (REQ-VIS-003 PRD bullets, the NG-5-narrowing non-goal ADR plus index row, the system-design contracts row, the ubiquitous-language entry). The only out-of-slice behavior touch is the shared null-date guard on /visits/new, which is the recorded blocked security finding with a fix-round design-block and test, not unrecorded wander.
  - why — A small, contained, well-tested change: one controller plus its test class, real outcome-asserting tests, and unanimous round-2 approval after root applied the doc autofix verbatim. The only behavior reaching past the edit route is the reviewer-driven null-date guard shared with /visits/new, which is recorded and pinned by a test. A glance at the VisitController hunks confirms it.
- • route-decision (route-engine)

<details>
<summary>What the reviewers approved (from <code>handoff.jsonl</code>)</summary>

**test-reviewer**

- Coverage trace holds when read:  python3 scripts/agent-team/grading.py coverage-map --feature REQ-VIS-003  maps all 5 acceptance criteria and both Visits edge cases to named tests, and each test proves its item — prefill by theVisitCorrectionFormShouldOpenPrefilledWithTheBookedVisit (VisitControllerTests.java:135-136, model visit date/description = BOOKED_VISIT_DATE/BOOKED_VISIT_DESCRIPTION); in-place update plus no-added-visit by theVisitCorrectionShouldUpdateTheBookedVisitInPlaceAndShowTheOwnerRecord (VisitControllerTests.java:163  assertThat(owner.getPet(TEST_PET_ID).getVisits()).containsExactly(bookedVisit); , which fails under the old always-addVisit branch); blank description refused and named at :176; non-future date refused and named at :190-191 (today is the boundary of the !isAfter(now) branch — one test per equivalence class per testing-principles § Coverage); edge cases by theVisitBookingShouldBeRefusedWhenThePetDoesNotBelongToTheNamedOwner (:202) and theVisitFormShouldOfferTheEarliestAcceptableDateByDefault. The untracked extra test theVisitCorrectionShouldBeRefusedWhenTheVisitDoesNotBelongToThePet (:145) covers the edit route's visit-not-found branch, a distinct branch from pet-not-found, so it is not a same-class duplicate.
- Mocking audit:  grep -n -e 'verify(' -e 'should(' src/test/java/org/springframework/samples/petclinic/owner/VisitControllerTests.java  yields one hit, VisitControllerTests.java:164  verify(this.owners).save(owner);  — cleared because no behavioral assertion covers the save interaction (the @MockitoBean's save is a no-op, so :161-163 pass without it) and OwnerRepository-as-sole-write-path is the contract named in docs/system-design.md § Contracts and in the design-block's integration points; the double is the existing @MockitoBean named there, and the only stub is the pre-existing given(this.owners.findById(...)) in init(). Value objects Owner/Pet/Visit stay real.
- Construction clearance: conventions-map lists one construction row for the changed test file, VisitControllerTests.java:216  Visit visit = new Visit();  — Visit is a framework-mapped persistence entity, so no-arg constructor + setters is its sanctioned entry point (testing-principles § Test Data Construction scoped exception), every setter takes a named constant (TEST_VISIT_ID, BOOKED_VISIT_DATE, BOOKED_VISIT_DESCRIPTION), and the new Owner()/new Pet() at :78-79 are pre-existing; all 27 literal-bearing lines the map lists are role-named constants or route/view literals following the host file; no test-only factory was added.
- Naming and structure: all 7 new tests follow the brief's BDD school the{Subject}Should{Outcome}; each has four phases separated by blank lines, no phase comments, straight-line bodies, AssertJ assertThat/assertThatThrownBy, and  grep -rn 'assertEquals\ assertTrue'  on the file returns none; the 4 pre-existing tests keep their method-mirroring names per the brief's recorded-gap rule (a slice renames only tests it touches).
- Placement/pyramid: docs/system-design.md § Contracts assigns VisitController to the web boundary ("Server-rendered visit booking and correction for a pet, rejecting non-future dates"), so exercising the new rules (prefill, in-place correction, future-date rejection on the edit POST) through the one sanctioned @WebMvcTest MockMvc harness is correct placement; no rule the design assigns below the boundary was added and no production helper was widened for a test.
- Dynamic analysis:  ./gradlew test  BUILD SUCCESSFUL; build/test-results/test/TEST-org.springframework.samples.petclinic.owner.VisitControllerTests.xml reports tests="11" skipped="0" failures="0" errors="0";  jacocoTestReport  line coverage is owner 97.7% (254 covered / 6 missed), vet 100%, model 100%, above the 80% tripwire the brief sets for the owner/vet/model packages.

**code-quality-reviewer**

- Placement walk — edit-branch rule: the new rule "on the edit route load the existing Visit by visitId and never addVisit" lives in VisitController.loadPetWithVisit (VisitController.java:79-89), the web adapter that the docs/system-design.md § Contracts VisitController row (docs/system-design.md:97, now "visit booking and correction ... REQ-VIS-003") assigns visit workflows to, mirroring PetController.findPet's optional-path-id branch (PetController.java:75-86); the write stays behind OwnerRepository, the sole write path for the owner–pet–visit graph (docs/system-design.md:93).
- Placement walk — date rule: the future-date rejection moved into the shared helper rejectDateNotInFuture (VisitController.java:144-147) called from both POST handlers (lines 109 and 133); grep -F "isAfter(LocalDate.now())" over the file shows the check now lives only in the helper, and the VisitController catalog row (docs/system-design.md:97) assigns "rejecting non-future dates" to the controller, so no domain-layer move is owed.
- Naming and vocabulary: initUpdateVisitForm/processUpdateVisitForm mirror PetController.initUpdateForm/processUpdateForm; grep -ri 'amendment rebooking reschedul' over src/ has no hits, so no term the new docs/ubiquitous-language.md "Visit correction" entry lists as avoided appears in code; the optional path variable keeps its bound name explicit (@PathVariable(name = "visitId", required = false), VisitController.java:66), matching OwnerController.java:65 and PetController.java:77.
- Error handling: the three not-found branches throw IllegalArgumentException with the offending ids in the message (VisitController.java:68, 73, 88), matching the file's existing convention; @InitBinder disallows "id" and "*.id" (VisitController.java:51-53) so a submitted id cannot swap the visit being corrected; grep -rn 'printStackTrace catch (Exception' over the changed file has no hits.
- Format and build checks: ./gradlew checkFormatMain checkFormatTest checkstyleMain checkstyleTest → BUILD SUCCESSFUL (the review-process task name checkJavaFormat does not exist in this build; io.spring.javaformat 0.0.48 supplies checkFormat*), so no format findings.
- Tests: the six added tests in VisitControllerTests read as specifications (theVisitCorrection... names state the behavior), stub through the existing @MockitoBean OwnerRepository double, and the build-pass coverage at .scratch/handoff.jsonl line 10 maps all five REQ-VIS-003 acceptance criteria plus both edge cases to named tests.

**security-reviewer**

- Identifier tampering is blocked on the new routes: the unnamed @InitBinder with setDisallowedFields("id", "*.id") at VisitController.java:51-53 applies to both the owner and visit handler arguments of the new edit handlers; grep -F 'setDisallowedFields' over src/main/java shows the same id-disallow convention in PetController, matching docs/security-principles.md § Mass assignment and system-design.md § Threat Model row 'Mass assignment / identifier tampering'.
- Ownership chain is re-resolved per request on the new edit routes: loadPetWithVisit (VisitController.java:65-90) loads the owner by ownerId, requires pet = owner.getPet(petId) to be non-null (lines 74-77), and requires visitId to be in that pet's visits (lines 85-90), so a cross-owner or cross-pet visit edit is unreachable; tests theVisitCorrectionShouldBeRefusedWhenTheVisitDoesNotBelongToThePet (VisitControllerTests.java:140-146) and theVisitBookingShouldBeRefusedWhenThePetDoesNotBelongToTheNamedOwner (VisitControllerTests.java:197-203) assert both refusals.
- The bound Visit on the new POST route carries @Valid (VisitController.java:131) plus the shared future-date check (line 133), mirroring the creation route; description is enforced @NotBlank (Visit.java:42-43).
- XSS: createOrUpdateVisitForm.html renders all user-derived values through th:text; grep -F 'utext' over src/main/resources/templates returns no hits, and every __${...}__ preprocessing site (fragments/inputField.html:13-19, fragments/layout.html:31, fragments/selectField.html:13-19, owners/ownerDetails.html:36-73, owners/ownersList.html:22-54, vets/vetList.html:30-50) preprocesses template-literal field names or server-side integer ids, never request-supplied text; Thymeleaf default escaping stays on.
- No command, file, or deserialization sinks in the change: grep -F -e 'Runtime' -e 'ProcessBuilder' -e 'exec(' -e 'Files.' -e 'FileWriter' -e 'FileOutputStream' -e '/tmp/' -e 'System.out.println' -e 'enableDefaultTyping' -e 'JsonTypeInfo' over src/main/java hits only the PetClinicRuntimeHints AOT-hints import and CrashController's intentional RuntimeException; the only JPQL in production code is the static PetTypeRepository @Query with no user input, all other data access is Spring Data derived queries.
- No hardcoded secrets and no new dependencies in the change: grep -in -e 'token' -e 'password' -e 'secret' -e 'api[_-]key' -e 'credential' over the full changeset (python3 scripts/agent-team/changeset.py --feature REQ-VIS-003) returns no hits, and the --name-only file list touches no build file.
- Supply chain: no OWASP dependencyCheckAnalyze is configured (grep -n 'dependencyCheck owasp' build.gradle pom.xml returns nothing), which is the standing gap already listed in docs/security-principles.md § Standing Gaps, so no NVD match ran in this review and none is raised; resolved versions read from ./gradlew dependencies --configuration runtimeClasspath --offline: Spring Boot 4.1.2, Spring Framework 7.0.10, tools.jackson 3.1.7, Thymeleaf 3.1.5.RELEASE, H2 2.4.240, mysql-connector-j 9.7.0, postgresql 42.7.14.
- The new endpoints' exposure is stated where the brief requires: docs/prd.md REQ-VIS-003 records that the correction form is reached by its own address with no link on the owner page, and the docs/system-design.md contracts row for VisitController was updated to 'booking and correction' — the same open-route baseline every other route already sits on (docs/system-design.md § Security Context).

**doc-reviewer**

- PRD boundary held: the REQ-VIS-003 narrative and its five 'Done when' bullets (docs/prd.md:101-118) are behavioral only — the full docs/prd.md diff hunk contains no code, class names, URL patterns, or rationale prose; the intake's URL surface stays out of the PRD.
- REQ-ID coherence: every REQ-[A-Z]+-[0-9]{3} id in docs/system-design.md (17 ids, including REQ-VIS-003 on the VisitController row at docs/system-design.md:97) has a matching \<a id> anchor in docs/prd.md; \<a id="req-vis-003">\</a> sits at docs/prd.md:103.
- Link resolution: the new ADR's ../prd.md#non-goals and ../prd.md#req-vis-003 resolve (## Non-Goals heading at docs/prd.md:31, anchor at docs/prd.md:103), and the 2026-08-08 ADR's added link to the new ADR file resolves (file present in docs/adr/).
- Contracts row fidelity: the VisitController row (docs/system-design.md:97) now reads 'visit booking and correction' and carries REQ-VIS-003 alongside REQ-VIS-001, REQ-VIS-002, matching the design-block.
- Ubiquitous language: the 'Visit correction' entry (docs/ubiquitous-language.md:51) follows the entry format with Relationships and Avoid lists; grep -i -E 'amend rebooking reschedul' over docs/prd.md and docs/system-design.md matches only the historical ADR filename inside link targets, so prose uses 'correction' consistently with the canonical entry.
- Non-goal narrowing recorded per the project's own convention: NG-5 row (docs/prd.md:43), new non-goal ADR with the load-bearing 'non-goal-' filename infix and '**Non-goal:** NG-5' in its Implementation section (line 27), plus the pointer bullet in the 2026-08-08 ADR's Consequences — exactly the pattern that ADR prescribed ('a recorded owner decision with its own non-goal ADR, per the table's convention').

**code-quality-reviewer**

- Placement walk (fix delta) — the only rule the fix round added is the null-date rejection in rejectDateNotInFuture (VisitController.java:144-147, condition at line 145: visit.getDate() == null   !visit.getDate().isAfter(LocalDate.now())); grep -rn 'getDate()' over the file shows it is the only guard site, called from both POST handlers (lines 109 and 133), and the docs/system-design.md § Contracts VisitController row (docs/system-design.md:97, 'visit booking and correction ... rejecting non-future dates', REQ-VIS-003) assigns date rejection to this controller, so the rule sits in its catalog-assigned layer and no domain move is owed; the doc-side delta (docs/adr/README.md:75 index row, em-dash References entry in the 2026-12-16 ADR) adds no rule.
- Round-1 autofix resolved: the loadPetWithVisit javadoc now reads '@param petId the pet the visit is booked for or corrected on' (line 60), '@param visitId the visit to correct, present only on the edit routes' (line 61), '@return Visit' (line 62); grep -n '@return @param' over the file shows this is the only javadoc block, so the class sweep over the changed prod file finds no further @return/@param mismatches.
- Round-1 clarify resolved by a recorded decision rather than a code change: the design-block at .scratch/handoff.jsonl line 7 (notes, item 2) records the narrowest reading — owner absent at intake — 'mirror the existing booking flash literal', and the REQ-VIS-003 'Done when' bullets (docs/prd.md:112-116) name no flash wording, so processUpdateVisitForm's "Your visit has been booked" (VisitController.java:140) matches the recorded decision; grep -n 'addFlashAttribute' shows exactly two sites in the file (lines 117, 140).
- Naming and vocabulary: initUpdateVisitForm/processUpdateVisitForm (VisitController.java:124, 131) mirror PetController's edit pair; grep -ri 'amend rebooking reschedul' over src/ returns no hits (exit 1), so none of the 'Visit correction' entry's Avoid terms (docs/ubiquitous-language.md:51) appear in code; the optional path variable keeps its bound name explicit (@PathVariable(name = "visitId", required = false), VisitController.java:66), matching PetController.java:77.
- Error handling: the three not-found branches throw IllegalArgumentException carrying the offending ids (VisitController.java:68, 73, 88), matching the file's pre-existing convention; grep -rn 'printStackTrace catch (Exception' over the changed file has no hits; @InitBinder disallows 'id' and '*.id' (VisitController.java:53) so a submitted id cannot swap the visit under correction.
- Format and build: ./gradlew checkJavaFormat fails with "Task 'checkJavaFormat' not found in root project" (the io.spring.javaformat plugin supplies checkFormat* instead, same as round 1), and ./gradlew checkFormatMain checkFormatTest checkstyleMain checkstyleTest plus compileJava compileTestJava all report BUILD SUCCESSFUL, so no format findings; the fix delta adds no comment blocks (grading.py conventions-map lists only the pre-existing handler-ordering comments at VisitController.java:121-122 and 128-129 plus the javadoc at 60-62, each explaining why).
- Delta tests read as specifications: the two missing-date tests added by the fix (VisitControllerTests.java:127 theVisitBookingShouldBeRefusedWhenTheDateIsMissing, :210 theVisitCorrectionShouldBeRefusedWhenTheDateIsMissing) assert the typeMismatch.visitDate field error and the form redisplay on both POST routes, and the round-2 build-pass coverage (.scratch/handoff.jsonl line 27) maps acceptance criterion 5 to them together with theVisitCorrectionShouldBeRefusedWhenTheDateIsNotAfterToday (VisitControllerTests.java:195).

**test-reviewer**

- Fix-delta reviewed per review-plan line 28 scope (changeset.py --feature REQ-VIS-003 --base-tree 3c7e649286616248330e0181091daa519bf663b6): the source delta is the javadoc @return fix (VisitController.java:62 now '@return Visit') plus the round-1 security blocked fix — rejectDateNotInFuture now reads 'if (visit.getDate() == null   !visit.getDate().isAfter(LocalDate.now()))' (VisitController.java:145), closing the null-date hole on both POST routes; the test delta adds exactly two tests.
- Null-date fix is proven on each public seam it changed: theVisitCorrectionShouldBeRefusedWhenTheDateIsMissing (VisitControllerTests.java:209-222, edit POST) and theVisitBookingShouldBeRefusedWhenTheDateIsMissing (:126-138, booking POST) each assert field error on 'date', error code 'typeMismatch.visitDate', status 200, and form redisplay. The two are not same-class duplicates: they drive two distinct @PostMapping handlers, and null vs present-but-not-after-today are distinct equivalence classes of the guard, so the coverage trace at build-pass line 27 (criterion 5 naming all three date tests) holds when read — 'python3 scripts/agent-team/grading.py coverage-map --feature REQ-VIS-003' maps all 5 REQ-VIS-003 criteria and both Visits edge cases (docs/prd.md:119-122) to named tests, and each named test proves its item: prefill by :148-149 (model visit date/description = BOOKED_VISIT_DATE/BOOKED_VISIT_DESCRIPTION, fails under the old always-addVisit branch), in-place update plus no-added-visit by :174-176 ('assertThat(owner.getPet(TEST_PET_ID).getVisits()).containsExactly(bookedVisit);'), blank description named at :189, today-as-boundary of the !isAfter comparison at :201.
- Dynamic analysis: './gradlew test' full suite green — 85 tests, 0 failures, 4 skipped (MySql/Postgres docker-gated integration tests, pre-existing); VisitControllerTests 13/13 pass (build/test-results/test/TEST-...VisitControllerTests.xml tests="13" failures="0"). 'jacocoTestReport' after the full run: VisitController 40/40 lines missed 0; owner package 97.7% line coverage, above the 80% tripwire for the domain packages (docs/testing-principles.md § Coverage).
- Mocking audit on the delta: 'grep -n -e 'verify(' -e 'should(' src/test/java/.../VisitControllerTests.java' yields one hit, :177 'verify(this.owners).save(owner);' — cleared because the @MockitoBean save is a no-op, so the behavioral assertions at :174-176 pass without it, and saving through OwnerRepository as the sole write path is the contract named in docs/system-design.md:97's VisitController row and design-block line 7's integration points; the double is the existing @MockitoBean that block names, the only stub is the pre-existing given(this.owners.findById(...)) in init() (:82), and the two new tests add no stub and no verify. Value objects Owner/Pet/Visit stay real.
- Construction clearance: 'python3 scripts/agent-team/grading.py conventions-map' lists one construction row for the changed test file, VisitControllerTests.java:244 'Visit visit = new Visit();' — the persistence-entity scoped exception (testing-principles.md § Test Data Construction), entry point no-arg constructor + setters, every setter fed a named constant (TEST_VISIT_ID, BOOKED_VISIT_DATE, BOOKED_VISIT_DESCRIPTION); 'new Owner()'/'new Pet()' at :78-79 are pre-existing. Literal-bearing lines grew 27→40; the new ones (:129-136, :214-221) are route/view/message-code literals copied from the sibling tests in the same host file, consistent with the brief's recorded gap that the existing suite's bare literals are accepted debt, not a pattern to copy into new code — no test-only factory was added.
- Naming and structure of the new tests: 'theVisitBookingShouldBeRefusedWhenTheDateIsMissing' and 'theVisitCorrectionShouldBeRefusedWhenTheDateIsMissing' follow the BDD the{Subject}Should{Outcome} school (docs/testing-principles.md § Test Naming) and match test_name_pattern '^[a-z][A-Za-z0-9_]*$' in scripts/layout.toml:42; bodies are straight-line (no if/else/loops), blank-line phase separation matches the host file, no narration comments, 'grep -rn 'assertEquals\ assertTrue'' over the file has no hits (AssertJ assertThat used at :174-176), and the empty-string date param is the boundary-testing 'empty input' case (§ Edge Case and Boundary Testing).
- Placement/pyramid: every rule the delta touches (prefill, in-place update, null and non-future date rejection) lives in VisitController, the web adapter that docs/system-design.md:97 assigns it to, and is exercised at the @WebMvcTest slice — the boundary layer the design assigns — so no below-boundary rule is covered only through a framework-booted test and no production helper was widened for a test. The mismatched-visitId refusal test (:152-158, IllegalArgumentException) is a distinct branch from pet-not-found (:224-230), so it is not a same-class duplicate. The delta changes behavior (the null-date fix), so the more-test-lines-than-source-lines rule for behavior-preserving deltas does not apply.

**security-reviewer**

- Round-1 blocked finding (VisitController.java:145, null date persisted on the edit POST) is fixed and verified in the fix delta: the guard now reads  if (visit.getDate() == null   !visit.getDate().isAfter(LocalDate.now()))  at VisitController.java:145,  grep -F 'isAfter(LocalDate.now())' src/main/java  returns only that line, and both POST handlers route through the shared helper (calls at VisitController.java:109 and :133), so the pre-existing /visits/new hole named in the finding is closed too;  ./gradlew test --tests 'org.springframework.samples.petclinic.owner.VisitControllerTests' --offline  is green with tests="13" failures="0" errors="0", including the two new pins theVisitBookingShouldBeRefusedWhenTheDateIsMissing (VisitControllerTests.java:127, posts date="") and theVisitCorrectionShouldBeRefusedWhenTheDateIsMissing (VisitControllerTests.java:210), both asserting the typeMismatch.visitDate field error and form redisplay. Class sweep of the delta (unvalidated/missing request input reaching persistence): Visit.description is @NotBlank (Visit.java:42-43) with @Valid on both POST handlers (VisitController.java:107, :131); date null is now rejected controller-side; no other request-bound object reaches save on the new routes except Owner via owners.save (VisitController.java:139), whose id/*.id binding stays disallowed (VisitController.java:53) — grep -F 'setDisallowedFields' over src/main/java shows the same convention in OwnerController.java:61 and PetController.java:91,97, matching docs/system-design.md § Threat Model 'Mass assignment' row.
- Identifier tampering and ownership on the new edit routes hold: @InitBinder setDisallowedFields("id", "*.id") at VisitController.java:53 applies to both the owner and visit handler arguments, and loadPetWithVisit re-resolves the whole chain per request — owner by ownerId (VisitController.java:66-68), pet null-checked after  Pet pet = owner.getPet(petId);  (VisitController.java:71-75), visit required to be in that pet's visits via  visitId.equals(visit.getId())  (VisitController.java:86-89) — so a cross-owner or cross-pet correction is unreachable; tests theVisitCorrectionShouldBeRefusedWhenTheVisitDoesNotBelongToThePet (VisitControllerTests.java:153) and theVisitBookingShouldBeRefusedWhenThePetDoesNotBelongToTheNamedOwner (VisitControllerTests.java:225) assert both refusals, and the in-place update test asserts  containsExactly(bookedVisit)  (VisitControllerTests.java:162-172), so the pet gains no extra visit record.
- Output safety:  grep -F 'utext' src/main/resources/templates  returns no hits; every  __${...}__  preprocessing site (fragments/inputField.html:13-19, fragments/selectField.html:13-19, fragments/layout.html:31, owners/ownerDetails.html:36-73, owners/ownersList.html:22-54, vets/vetList.html:30-50) preprocesses template-literal field names or server-side integer ids, never request-supplied text; the flash message renders through  th:text="${message}"  (owners/ownerDetails.html:10) and the error page renders the exception message through  \<p th:text="${message}">  (templates/error.html:18), and the new IllegalArgumentException messages (VisitController.java:68, 74, 88) carry only int/Integer path variables, so non-numeric input fails type conversion before reaching the handler — no reflected content reaches HTML unescaped.
- No dangerous sinks in the change surface:  grep -F -e 'Runtime' -e 'ProcessBuilder' -e 'exec(' -e 'Files.' -e 'FileWriter' -e 'FileOutputStream' -e '/tmp/' -e 'System.out.println' -e 'enableDefaultTyping' -e 'JsonTypeInfo' -e 'WRAPPER_ARRAY' src/main/java  hits only the PetClinicRuntimeHints AOT-hints registrar imports and CrashController's intentional RuntimeException; data access stays on Spring Data derived queries with no string-concatenated SQL; the fix delta removes no check — it strengthens the date guard and touches no binder, validation, or escaping call.
- No secrets and no supply-chain change:  grep -in -e 'token' -e 'password' -e 'secret' -e 'api[_-]key' -e 'credential' -e 'BEGIN.*PRIVATE'  over  python3 scripts/agent-team/changeset.py --feature REQ-VIS-003  returns no hits, and  --name-only  lists no build file, so no dependency was added or changed. No OWASP dependencyCheckAnalyze runs in this build — that gap is listed in docs/security-principles.md § Standing Gaps ('No dependency vulnerability scan runs in the build'), so no NVD match ran in this review and none is raised; resolved versions re-read from  ./gradlew dependencies --configuration runtimeClasspath --offline : Spring Boot 4.1.2, Spring Framework 7.0.10, H2 2.4.240, mysql-connector-j 9.7.0.
- Exposed-surface row holds: the two new edit routes are recorded as reached by their own address with no link on the owner page (docs/prd.md REQ-VIS-003 narrative, 'the form is reached by its own address'), and the VisitController contracts row now reads 'visit booking and correction ... REQ-VIS-003' (docs/system-design.md:97) — the same open-route demonstration baseline recorded in docs/system-design.md § Security Context, which the brief states is never a finding; the fix delta's doc hunks (docs/adr/README.md index row, ADR References em-dash) carry no security-relevant content.

**doc-reviewer**

- Round-1 doc-reviewer findings resolved in the working tree: the Index table (docs/adr/README.md:63-75) now has 11 rows ( grep -cE '^\  20[0-9]{2}-' docs/adr/README.md  = 11) matching the 11 ADR files ( ls docs/adr/*.md   wc -l  = 12 including README.md itself), with the new row at :75 linking 2026-12-16-non-goal-cancelling-a-booked-visit-stays-out-of-scope.md, title matching the ADR's H1 and status matching its **Status:** Accepted; and the References entry at docs/adr/2026-12-16-non-goal-cancelling-a-booked-visit-stays-out-of-scope.md:34 now carries the em-dash description (applied via design-doc-autofix, .scratch/handoff.jsonl line 22).
- REQ-ID coherence: all 17 REQ ids in docs/system-design.md ( grep -oE 'REQ-[A-Z]+-[0-9]{3}' docs/system-design.md   sort -u , including REQ-VIS-003 on the VisitController row at docs/system-design.md:97) have matching  \<a id="req-...">  anchors in docs/prd.md, with  \<a id="req-vis-003">\</a>  at docs/prd.md:103; deprecated REQ-VET-002 appears in prd.md's Superseded list only and is absent from system-design.md.
- Link resolution: the new ADR's ../prd.md#req-vis-003 and ../prd.md#non-goals resolve (anchor at docs/prd.md:103, "## Non-Goals" heading at docs/prd.md:31); the NG-5 row's adr/2026-12-16-non-goal-cancelling-a-booked-visit-stays-out-of-scope.md link (docs/prd.md:43) and the 2026-08-08 ADR's added link (its line 28) both resolve to files present in docs/adr/.
- PRD boundary held: the REQ-VIS-003 narrative and its five "Done when" bullets (docs/prd.md:106-118) and the NG-5 row (docs/prd.md:43) are behavioral only — the docs/prd.md diff contains no code, class names, URL patterns, mechanism tables, or rationale prose; the intake's URL surface stays out of the PRD.
- Contracts row fidelity: the VisitController row (docs/system-design.md:97) reads "Server-rendered visit booking and correction for a pet, rejecting non-future dates" and carries REQ-VIS-001, REQ-VIS-002, REQ-VIS-003; the table keeps its 4-column header shape, and no field/parameter enumeration or constant literal was added to system-design.md.
- Ubiquitous language: the "Visit correction" entry (docs/ubiquitous-language.md:51) follows the file's ENTRY FORMAT (one-sentence definition, Relationships, Avoid list);  grep -inE 'amend rebooking reschedul' docs/prd.md docs/system-design.md  matches only the historical ADR filename inside link targets (docs/prd.md:35,42,43), so prd.md and system-design.md prose use "correction"/"corrected" per the canonical entry.
- New ADR form: docs/adr/2026-12-16-non-goal-cancelling-a-booked-visit-stays-out-of-scope.md has the load-bearing non-goal- filename infix, **Status:** Accepted, Context/Options Considered/Decision/Consequences sections, an Implementation section with **Non-goal:** NG-5 per the README's non-goal ADR convention, em-dash-separated References and Implementation links, and 34 lines under the README's 60-line guideline.
- Writing standards on the changed docs: no prohibited words in the changed doc files ( grep -inE  over the prohibited list hits only the pre-existing "often" inside the ubiquitous-language AGENT comment block), no hard-wrapped prose or hyphen-broken words ( grep -nE '[a-z]-$'  over the changed docs returns nothing), sentences in the new ADR and the prd.md hunks are under 30 words, and no version numbers were introduced (dates follow the files' existing non-goal convention).

</details>

## Where the time went

Seconds per agent role, in the order the roles first started. **Model** is a session's span less its tool calls. Roles run beside one another and a parent waits for its agents, so the columns add up to more than the run's elapsed time.

| agent | sessions | requests | model | build and test | handoff | other tools | waiting | output tokens | timed | reasoning | median | 90% | histogram<br>0.35 to 256 s<br>`··1······10····100·`<br>`··│······│······│··` | failed requests | failed tool calls |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---|---:|---:|
| `(parent)` | 1 | 38 | 7m 18s | 0.0s | 3.6s | 2.9s | 44m 45s | 17,526 | 10% | — | — | — | — | — | 0 |
| `pipeline-coordinator` | 2 | 45 | 4m 20s | 0.0s | 1.3s | 5.1s | 0.0s | 15,428 | 99% | 69% | 2.9s | 15s | `··▂▅▅█▅▆▂▂▄▂▂······` | — | 7 |
| `product-requirements-expert` | 1 | 22 | 4m 15s | 0.0s | 0.6s | 1.7s | 0.0s | 27,325 | 99% | 80% | 4.8s | 22s | `···▂▅█·▇▅·▂▅··▂▂···` | — | 5 |
| `system-design-expert` | 2 | 44 | 6m 27s | 0.0s | 1.7s | 1.2s | 0.0s | 31,750 | 96% | 77% | 2.8s | 24s | `···▄██▄▃▄▃▂▃▃▂▂····` | — | 6 |
| `feature-implementer-routine` | 1 | 51 | 7m 17s | 5m 44s | 1.6s | 1.8s | 0.0s | 38,361 | 100% | 71% | 4.1s | 15s | `····▃▆█▆▃▅▂▂▂··▂···` | — | 4 |
| `code-quality-reviewer` | 2 | 47 | 6m 42s | 8.2s | 0.9s | 4.1s | 0.0s | 30,679 | 100% | 81% | 4.4s | 26s | `··▂▅▃█▃▅▆▂▂▂▃▃·····` | — | 7 |
| `test-reviewer` | 2 | 42 | 5m 17s | 1m 17s | 0.5s | 3.5s | 0.0s | 25,368 | 99% | 71% | 3.4s | 22s | `···▂▄▇█▂▅·▂▂▂▂▂····` | — | 7 |
| `security-reviewer` | 2 | 50 | 8m 56s | 10s | 0.7s | 4.6s | 0.0s | 42,435 | 100% | 81% | 3.9s | 32s | `···▂▅▆█▄▃▃▃▂▄▄▂····` | — | 8 |
| `doc-reviewer` | 2 | 37 | 11m 26s | 0.0s | 1.4s | 3.2s | 0.0s | 61,279 | 100% | 89% | 4.8s | 58s | `··▂▃██▃▃·▆▃·▅▅▃▃▂··` | — | 7 |
| `feature-implementer` | 1 | 27 | 3m 43s | 1m 46s | 1.9s | 1.9s | 0.0s | 15,322 | 99% | 65% | 6.0s | 19s | `···▃▃█▆█▆█▆▆▃······` | — | 4 |
| `change-grader` | 1 | 16 | 2m 35s | 0.0s | 0.4s | 1.1s | 0.0s | 12,989 | 100% | 71% | 3.4s | 26s | `····▆█▅▃▅▃·▃▃·▃····` | — | 2 |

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
- task fingerprint `e04779269cbe1168` · `vibe 3.2.3`

Generated by `evals/summarize.py` from this folder's records — regenerate rather than edit.
