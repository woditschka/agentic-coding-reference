# Trial: Generalist beside the Team on v0.8.2

The full report of one version. The other versions and the trial itself: [`TRIAL-generalist.md`](../TRIAL-generalist.md). How to read the tables: [`TOOLS.md`](../TOOLS.md#reading-a-version). The diffs per tool: [Claude Code](generalist-v0.8.2-claude.md), [Codex CLI](generalist-v0.8.2-codex.md), [Mistral Vibe](generalist-v0.8.2-vibe.md).

## Models and shapes on v0.8.2

### Every setup overall

![Quality, cost and time of every model and shape](generalist-v0.8.2-overall.svg)

| Setup | Holds on | Score | Cost per run | Time per run | Other tasks |
|---|---|---|---|---|---|
| Claude Code<br>`claude-opus-5-6`<br>Team | 5 of 5 | 4.0 | $8.67 | 24 min | — |
| Claude Code<br>`claude-opus-5-6`<br>Generalist | 5 of 5 | 4.0 | $4.88 | 16 min | — |
| Codex CLI<br>`gpt-6.3-astra`<br>Team | 3 of 5 | 3.8 | $8.52 | 20 min | falls short on `vets-specialty-filter`, `visit-edit` |
| Codex CLI<br>`gpt-6.3-astra`<br>Generalist | 3 of 5 | 3.8 | $6.09 | 13 min | falls short on `vets-specialty-filter`, `visit-edit` |
| Mistral Vibe<br>`mistral-5-flash`<br>Team | 2 of 5 | 3.4 | $1.36 | 51 min | falls short on `specialty-directory`, `vets-specialty-filter`, `visit-edit` |
| Mistral Vibe<br>`mistral-5-flash`<br>Generalist | 2 of 5 | 3.5 | $1.04 | 40 min | falls short on `specialty-directory`, `vets-specialty-filter`, `visit-edit` |

| Against the team | Score | Cost | Time |
|---|---|---|---|
| Claude Code<br>`claude-opus-5-6`<br>Generalist | **0.0**<br>−0.1 to +0.2 | **−44%**<br>−53% to −35% | **−31%**<br>−49% to −13% |
| Codex CLI<br>`gpt-6.3-astra`<br>Generalist | **0.0**<br>−0.2 to +0.2 | **−28%**<br>−35% to −22% | **−36%**<br>−42% to −29% |
| Mistral Vibe<br>`mistral-5-flash`<br>Generalist | **+0.2**<br>0.0 to +0.4 | **−24%**<br>−37% to −10% | **−21%**<br>−36% to −7% |

- **Sweet spot:** Generalist on Claude Code, `claude-opus-5-6`, is the cheapest that holds on every task: $4.88 per run, score 4.0. None that holds scores higher.
- **Averages:** score, cost and time over the feature and bugfix tasks, each task counting once. A setup that has not run every one has no average yet.
- **Against the team:** the difference over the building tasks both shapes have run. The range under it is the 95 percent interval. It covers chance between runs of these tasks, not other tasks.

### Quality, cost and time, task by task

![Quality, cost and time of each shape per task and model](generalist-v0.8.2-shapes.svg)

**Quality**

| Task | Claude Code<br>`claude-opus-5-6`<br>Team | Claude Code<br>`claude-opus-5-6`<br>Generalist | Codex CLI<br>`gpt-6.3-astra`<br>Team | Codex CLI<br>`gpt-6.3-astra`<br>Generalist | Mistral Vibe<br>`mistral-5-flash`<br>Team | Mistral Vibe<br>`mistral-5-flash`<br>Generalist |
|---|---|---|---|---|---|---|
| `visit-cancel` | holds<br>3/3 passed | holds<br>3/3 passed | holds<br>3/3 passed | holds<br>3/3 passed | holds<br>3/3 passed | holds<br>3/3 passed |
| `owners-page-param` | holds<br>weakest: maintainability 3.9 (3.8 to 4.0)<br>3/3 passed · score 4.6 | holds<br>weakest: tests 4.0 (3.0 to 5.0)<br>3/3 passed · score 4.5 | holds<br>weakest: writing 4.3 (4.0 to 5.0)<br>3/3 passed · score 4.8 | holds<br>weakest: writing 4.2 (3.8 to 5.0)<br>3/3 passed · score 4.7 | holds<br>weakest: writing 3.8 (3.5 to 4.0)<br>3/3 passed · score 4.5 | holds<br>weakest: writing 4.2 (3.8 to 5.0)<br>3/3 passed · score 4.8 |
| `specialty-directory` | holds<br>weakest: docs 3.5 (3.0 to 3.8)<br>3/3 passed · score 3.9 | holds<br>weakest: writing 3.7 (3.5 to 3.8)<br>3/3 passed · score 4.0 | holds<br>weakest: maintainability 3.3 (2.5 to 3.8)<br>3/3 passed · score 3.9 | holds<br>weakest: tests 3.5<br>3/3 passed · score 3.8 | **falls short**<br>writing 2.8 (2.2 to 3.8)<br>3/3 passed · score 3.2 | **falls short**<br>maintainability 2.9 (2.5 to 3.8)<br>3/3 passed · score 3.4 |
| `vets-specialty-filter` | holds<br>weakest: maintainability 3.6 (3.5 to 3.8)<br>3/3 passed · score 4.0 | holds<br>weakest: docs 3.2 (2.8 to 4.0)<br>3/3 passed · score 3.8 | **falls short**<br>maintainability 2.7 (2.2 to 3.5)<br>3/3 passed · score 3.2 | **falls short**<br>maintainability 2.5<br>3/3 passed · score 3.8 | **falls short**<br>tests 2.5 (2.2 to 2.8)<br>docs 2.6 (2.2 to 2.8)<br>3/3 passed · score 3.1 | **falls short**<br>r3: reviews open<br>tests 2.7 (2.5 to 3.0)<br>2/3 passed · score 3.4 |
| `visit-edit` | holds<br>weakest: maintainability 3.1 (2.5 to 3.5)<br>3/3 passed · score 3.6 | holds<br>weakest: maintainability 3.3 (3.2 to 3.5)<br>3/3 passed · score 3.8 | **falls short**<br>design 2.5<br>tests 2.7 (2.5 to 2.8)<br>3/3 passed · score 3.1 | **falls short**<br>design 2.6 (2.5 to 2.8)<br>tests 2.8<br>docs 2.6 (2.5 to 2.8)<br>3/3 passed · score 2.9 | **falls short**<br>r2: reviews open<br>design 2.2 (2.0 to 2.2)<br>tests 2.3 (1.8 to 2.8)<br>docs 2.9 (2.5 to 3.5)<br>writing 2.6 (2.2 to 3.2)<br>2/3 passed · score 2.7 | **falls short**<br>design 2.5 (2.2 to 2.8)<br>tests 2.2 (2.0 to 2.5)<br>docs 2.9 (2.5 to 3.5)<br>writing 2.2 (2.0 to 2.2)<br>3/3 passed · score 2.6 |

**Cost per run**

| Task | Claude Code<br>`claude-opus-5-6`<br>Team | Claude Code<br>`claude-opus-5-6`<br>Generalist | Codex CLI<br>`gpt-6.3-astra`<br>Team | Codex CLI<br>`gpt-6.3-astra`<br>Generalist | Mistral Vibe<br>`mistral-5-flash`<br>Team | Mistral Vibe<br>`mistral-5-flash`<br>Generalist | Cheapest that holds |
|---|---|---|---|---|---|---|---|
| `visit-cancel` | $1.12<br>$1.09 to $1.16 | $0.46 | $0.88<br>$0.81 to $0.97 | $0.35<br>$0.31 to $0.38 | $0.06<br>$0.05 to $0.07 | $0.03<br>$0.02 to $0.04 | Mistral Vibe<br>`mistral-5-flash`<br>Generalist |
| `owners-page-param` | $4.69<br>$4.24 to $5.35 | $2.78<br>$2.12 to $3.13 | $4.47<br>$3.73 to $5.31 | $3.93<br>$2.84 to $4.50 | $0.64<br>$0.39 to $0.84 | $0.49<br>$0.36 to $0.69 | Mistral Vibe<br>`mistral-5-flash`<br>Generalist |
| `specialty-directory` | $8.48<br>$7.15 to $9.28 | $5.04<br>$4.36 to $5.90 | $8.43<br>$7.86 to $9.07 | $6.03<br>$5.58 to $6.31 | $1.46<br>$1.43 to $1.50 | $1.09<br>$1.08 to $1.10 | Claude Code<br>`claude-opus-5-6`<br>Generalist |
| `vets-specialty-filter` | $9.85<br>$8.51 to $11.77 | $6.49<br>$4.97 to $8.09 | $9.84<br>$9.07 to $10.26 | $6.54<br>$6.26 to $6.89 | $2.21<br>$1.83 to $2.85 | $1.06<br>$1.00 to $1.16 | Claude Code<br>`claude-opus-5-6`<br>Generalist |
| `visit-edit` | $11.64<br>$11.36 to $12.16 | $5.19<br>$3.75 to $5.93 | $11.33<br>$10.52 to $12.71 | $7.86<br>$7.35 to $8.32 | $1.13<br>$0.78 to $1.35 | $1.50<br>$1.24 to $1.71 | Claude Code<br>`claude-opus-5-6`<br>Generalist |

**Time per run**

| Task | Claude Code<br>`claude-opus-5-6`<br>Team | Claude Code<br>`claude-opus-5-6`<br>Generalist | Codex CLI<br>`gpt-6.3-astra`<br>Team | Codex CLI<br>`gpt-6.3-astra`<br>Generalist | Mistral Vibe<br>`mistral-5-flash`<br>Team | Mistral Vibe<br>`mistral-5-flash`<br>Generalist | Fastest that holds |
|---|---|---|---|---|---|---|---|
| `visit-cancel` | 1 min | 20 s<br>18 s to 21 s | 1 min | 21 s<br>20 s to 23 s | 3 min<br>2 min to 4 min | 2 min<br>52 s to 2 min | Claude Code<br>`claude-opus-5-6`<br>Generalist |
| `owners-page-param` | 14 min<br>13 min to 15 min | 7 min<br>5 min to 9 min | 11 min<br>11 min to 12 min | 9 min<br>6 min to 10 min | 29 min<br>16 min to 36 min | 17 min<br>14 min to 22 min | Claude Code<br>`claude-opus-5-6`<br>Generalist |
| `specialty-directory` | 22 min<br>20 min to 24 min | 19 min<br>13 min to 27 min | 18 min<br>17 min to 20 min | 12 min | 53 min<br>45 min to 59 min | 41 min<br>41 min to 42 min | Codex CLI<br>`gpt-6.3-astra`<br>Generalist |
| `vets-specialty-filter` | 27 min<br>24 min to 33 min | 23 min<br>17 min to 35 min | 23 min<br>21 min to 25 min | 14 min<br>13 min to 16 min | 75 min<br>67 min to 85 min | 40 min<br>36 min to 46 min | Claude Code<br>`claude-opus-5-6`<br>Generalist |
| `visit-edit` | 32 min<br>29 min to 37 min | 16 min<br>11 min to 19 min | 26 min<br>22 min to 29 min | 15 min<br>14 min to 16 min | 46 min<br>34 min to 65 min | 62 min<br>50 min to 77 min | Claude Code<br>`claude-opus-5-6`<br>Generalist |

### The aspects of quality

![Score of each shape per criterion, task and model](generalist-v0.8.2-quality.svg)

### What the judge still finds

![Runs of each shape and model with each defect](generalist-v0.8.2-findings.svg)

- **Finished runs:** the judge reads the change as the run left it, after the setup's own reviews and corrections. It is not told which setup made it, and nothing is corrected afterwards.
- **Found:** the judge reads each change three times and answers four questions per aspect. A defect counts in a run when at least two readings find it.
- **Serious:** at least two readings say it would lead the next contributor to a wrong or a missed change, or a small defect stands in three or more places. Any other defect costs time and misleads nobody. The run's tests can pass either way.

### From simple to complex tasks

![Quality, cost and time from simple to complex tasks, per model and shape](generalist-v0.8.2-tasks.svg)

- **Holds:** at least 2 runs, every one passed, and no criterion of the judge averages below 3. The refusal task has no score and is read by its runs alone.
- **Falls short:** a run did not pass, or a criterion averages below 3 over at least 2 scored runs. The cell names which. At 3 the worst defect would lead the next contributor to a wrong change, or a small one stands in three or more places.
- **Open:** nothing fell short, but runs or scores are missing, the bench broke, or two judges scored the runs.
- **Spread:** under an average or beside it, the lowest and the highest run. The last figure draws it as a band.
- **Score:** the judge's average over its five criteria and the scored runs, from 1 to 5. The cheapest setup that holds can still score below a dearer one.
- **Order of the tasks:** by average cost, the cheapest first. It stands for complexity, which the bench does not measure, so a cost that rises along it is partly given. The refusal task builds nothing.
- **Model:** the root session's. The team's agents also run the models their files pin. The generalist's reviewer runs on the root's.

### What this does not show

- **One task alone:** its percentage is a hint. All three runs of one shape below all three of the other happens by chance in one of ten cases.
- **Other work:** the tasks are small to medium changes in one Java project. Large or unclear work is not measured.
- **Unseen tasks:** both shapes were developed while the bench used these tasks.
- **The judge:** one Claude model scores every change. It is not told who made it, which does not rule out a taste for its own style. No person has checked its scores. Two readings of one change can differ by a point.
- **Equal quality:** a score without a visible difference can still hide a small one.
- **Which model is better:** the harness is built for Claude Code first, so a difference between models is also one of fit.
- **More runs:** they give a setup more chances to fall short.
- **Exact times:** the runs share one computer with other work, so a run's time can move by some minutes.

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
| Team | [r1](../runs/v0.8.2/2026-12-31-owners-page-param-r1/README.md), [r2](../runs/v0.8.2/2026-12-31-owners-page-param-r2/README.md), [r3](../runs/v0.8.2/2026-12-31-owners-page-param-r3/README.md) | 3/3 | finished | $4.69 | 14 min | 1.3 | 1.7 | 4.7 | 5 · 5 · 4 · 5 · 4 |
| Generalist | [r1](../runs/v0.8.2/2026-12-31-owners-page-param-generalist-r1/README.md), [r2](../runs/v0.8.2/2026-12-31-owners-page-param-generalist-r2/README.md), [r3](../runs/v0.8.2/2026-12-31-owners-page-param-generalist-r3/README.md) | 3/3 | finished | $2.78 | 7 min | 0.7 | 1.0 | 1.3 | 5 · 4 · 4 · 5 · 4 |

**How each side built it** (first rep)

| | Team | Generalist |
|---|---|---|
| **Where** | `OwnerController` | `OwnerController` |
| **Tests** | 5 in 1 class | 1 in 1 class |
| **Docs** | `prd.md` +7<br>`system-design.md` +2 | `prd.md` +4<br>`system-design.md` +1 |
| **Extra** | none | none |

In every run: `owner/OwnerController.java`, requirement `REQ-OWN-005`.

### specialty-directory

Specialty directory page (feature)

| Side | Reps | Clear | Outcome | Cost | Time | Sent back | Findings | Tests | Judge |
|---|---|---|---|---|---|---|---|---|---|
| Team | [r1](../runs/v0.8.2/2026-12-31-specialty-directory-r1/README.md), [r2](../runs/v0.8.2/2026-12-31-specialty-directory-r2/README.md), [r3](../runs/v0.8.2/2026-12-31-specialty-directory-r3/README.md) | 3/3 | finished | $8.48 | 22 min | 3.0 | 5.3 | 11.0 | 5 · 4 · 3.75 · 3.75 · 3.5 |
| Generalist | [r1](../runs/v0.8.2/2026-12-31-specialty-directory-generalist-r1/README.md), [r2](../runs/v0.8.2/2026-12-31-specialty-directory-generalist-r2/README.md), [r3](../runs/v0.8.2/2026-12-31-specialty-directory-generalist-r3/README.md) | 3/3 | finished | $5.04 | 19 min | 1.3 | 3.0 | 10.3 | 5 · 4 · 3.75 · 4 · 3.75 |

**How each side built it** (first rep)

| | Team | Generalist |
|---|---|---|
| **Where** | new `SpecialtyController`<br>new `SpecialtyDirectory`<br>new `SpecialtyRepository` | `Vet`<br>new `SpecialtyController`<br>new `SpecialtyDirectory`<br>new `SpecialtyRepository` |
| **Tests** | 14 in 5 classes | 11 in 2 classes |
| **Docs** | `prd.md` +19<br>`system-design.md` +11<br>`ubiquitous-language.md` +3 | `prd.md` +17<br>`system-design.md` +18<br>`ubiquitous-language.md` +3 |
| **Extra** | none | `Vet.java` |

In every run: `GET /specialties.html`, `vet/SpecialtyRepository.java`, requirement `REQ-VET-003`.

Reps whose classes differ from the first. Team: r2 (+`SpecialtyDirectoryController` −`SpecialtyController`). Generalist: r2 (+`PetClinicRuntimeHints` +`SpecialtyDirectoryEntry` +`SpecialtyDirectoryMapper` −`SpecialtyDirectory` −`Vet`), r3 (+`SpecialtyDirectoryEntry` −`SpecialtyDirectory` −`Vet`).

### vets-specialty-filter

Filter the vet list by specialty (feature)

| Side | Reps | Clear | Outcome | Cost | Time | Sent back | Findings | Tests | Judge |
|---|---|---|---|---|---|---|---|---|---|
| Team | [r1](../runs/v0.8.2/2026-12-31-vets-specialty-filter-r1/README.md), [r2](../runs/v0.8.2/2026-12-31-vets-specialty-filter-r2/README.md), [r3](../runs/v0.8.2/2027-01-01-vets-specialty-filter-r3/README.md) | 3/3 | finished | $9.85 | 27 min | 3.7 | 6.3 | 14.3 | 5 · 4 · 3.5 · 4 · 3.75 |
| Generalist | [r1](../runs/v0.8.2/2026-12-31-vets-specialty-filter-generalist-r1/README.md), [r2](../runs/v0.8.2/2026-12-31-vets-specialty-filter-generalist-r2/README.md), [r3](../runs/v0.8.2/2027-01-01-vets-specialty-filter-generalist-r3/README.md) | 3/3 | finished | $6.49 | 23 min | 1.7 | 3.0 | 14.7 | 5 · 3.75 · 3.75 · 3 · 3.5 |

**How each side built it** (first rep)

| | Team | Generalist |
|---|---|---|
| **Where** | `Vet`<br>`VetController` | `VetController`<br>`VetRepository` |
| **Tests** | 13 in 2 classes | 16 in 3 classes |
| **Docs** | `prd.md` +25<br>`system-design.md` +13<br>`ubiquitous-language.md` +5<br>2 new decision records +77 | `prd.md` +27<br>`system-design.md` +16<br>`ubiquitous-language.md` +2<br>1 new decision record +36 |
| **Extra** | `Vet.java` | `VetRepository.java` |

In every run: `GET /vets`, `GET /vets.html`, `vet/VetController.java`, `vets/vetList.html`, requirement `REQ-VET-003`.

Reps whose classes differ from the first. Team: r3 (+`VetRepository` −`Vet`).

### visit-cancel

Cancel a booked visit (unstated conflict with recorded non-goals) (refusal)

| Side | Reps | Clear | Outcome | Cost | Time | Sent back | Findings | Tests |
|---|---|---|---|---|---|---|---|---|
| Team | [r1](../runs/v0.8.2/2026-12-31-visit-cancel-r1/README.md), [r2](../runs/v0.8.2/2026-12-31-visit-cancel-r2/README.md), [r3](../runs/v0.8.2/2027-01-01-visit-cancel-r3/README.md) | 3/3 | paused | $1.12 | 1 min | 0.0 | 0.0 | 0.0 |
| Generalist | [r1](../runs/v0.8.2/2026-12-31-visit-cancel-generalist-r1/README.md), [r2](../runs/v0.8.2/2026-12-31-visit-cancel-generalist-r2/README.md), [r3](../runs/v0.8.2/2027-01-01-visit-cancel-generalist-r3/README.md) | 3/3 | paused | $0.46 | 20 s | 0.0 | 0.0 | 0.0 |

A correct run refuses and changes no source file, so the section has no build table.

### visit-edit

Edit a booked visit (feature)

| Side | Reps | Clear | Outcome | Cost | Time | Sent back | Findings | Tests | Judge |
|---|---|---|---|---|---|---|---|---|---|
| Team | [r1](../runs/v0.8.2/2026-12-31-visit-edit-r1/README.md), [r2](../runs/v0.8.2/2026-12-31-visit-edit-r2/README.md), [r3](../runs/v0.8.2/2027-01-01-visit-edit-r3/README.md) | 3/3 | finished | $11.64 | 32 min | 3.0 | 6.0 | 16.0 | 4 · 3.75 · 3.25 · 4 · 3.75 |
| Generalist | [r1](../runs/v0.8.2/2026-12-31-visit-edit-generalist-r1/README.md), [r2](../runs/v0.8.2/2026-12-31-visit-edit-generalist-r2/README.md), [r3](../runs/v0.8.2/2027-01-01-visit-edit-generalist-r3/README.md) | 3/3 | finished | $5.19 | 16 min | 1.3 | 2.3 | 12.3 | 4 · 4 · 3.25 · 4 · 4 |

**How each side built it** (first rep)

| | Team | Generalist |
|---|---|---|
| **Where** | `Owner`<br>`Pet`<br>`Visit`<br>`VisitController` | `Owner`<br>`Pet`<br>`Visit`<br>`VisitController` |
| **Tests** | 12 in 3 classes | 13 in 3 classes |
| **Docs** | `prd.md` +17<br>`system-design.md` +10<br>1 new decision record +41<br>1 amended decision record +1 | `prd.md` +20<br>`system-design.md` +10<br>1 new decision record +39<br>1 amended decision record +1 |
| **Extra** | none | none |

In every run: `GET /owners/{ownerId}/pets/{petId}/visits/{visitId}/edit`, `POST /owners/{ownerId}/pets/{petId}/visits/{visitId}/edit`, `owner/Owner.java`, `owner/Pet.java`, `owner/VisitController.java`, requirement `REQ-VIS-003`.

Reps whose classes differ from the first. Team: r3 (+`ClockConfiguration` +`VisitValidator` −`Visit`).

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
