# The Judge Rates Named Defects

**Status:** Accepted

## Context

The blind judge gave each change four grades from 1 to 5, and its rubric described three of the five steps. Of 468 judged feature runs, 399 carried a 4 for maintainability. A grade that rarely moves shows no drift. Three judge models had graded the series, so grades of different versions did not compare either.

The writing of the documents had no grade at all, although the documentation standards hold every document to one.

## Options Considered

1. **Keep the rubric, regrade with one model.** Comparable grades on a scale that stays at 4.
2. **Describe all five steps per facet.** The judge still forms one overall impression per facet, and nobody can check it against a line of code.
3. **Ask for named defects, and derive the grade from the answers.** Chosen. One study of checklist questions, on text summaries, reports agreement between judge models of 0.48 against 0.09 for direct grades (Krippendorff's alpha, [CheckEval](https://arxiv.org/html/2403.18771v2)).

## Decision

**The judge answers four questions per facet. Each names one defect, takes a rating from 0 to 3, and quotes its evidence. The bench derives the score.**

- **Score.** 5 minus the highest rating, minus a quarter for each further point, never below 1. A mean would dilute one severe defect among clean answers.
- **Inventory first.** Before it rates, the judge lists every new condition with the test that proves it, and every document statement the change made false.
- **Five facets.** `doc_writing` joins: clear, concise, exact, and at the right level. `doc_fit` keeps to whether the documents are true.
- **The same questions for every version.** The testing brief no longer reaches the judge. The architecture principles stay as the yardstick for the code and are never graded themselves, because the project owns them.
- **One series.** All 468 feature runs were judged again with `claude-opus-5-6` under rubric v2, three readings each. The replaced verdicts stay in each `result.json` under `earlier_quality_judges`, and no comparison mixes the two.

The tier stands: the grades are advisory and never enter the bar.

## Trial

The rubric was tried before the series was judged with it.

- **Defects planted on purpose.** Twelve changes were made worse in code, in tests or by a dropped document, and four in the writing. Each lost at least half a point on the facet it targeted, and 14 of the 16 lost a full point or more. Two neutral edits show the noise: one facet fell by 0.6 and one rose by a full point. Three of the 16 losses are no larger than that.
- **Rubric tuned on part of them.** Seven of the twelve and 24 runs served to tune the rubric. Twelve runs were held back and read under its last two drafts only.
- **A second judge model.** Agreement with `claude-opus-5-5`, as quadratic weighted kappa (1 is perfect, 0 is chance). The trial took the median of two readings:

| Facet | 24 tuning runs | 12 held-back runs |
|---|---|---|
| `design_fit` | 0.72 | 0.72 |
| `test_quality` | 0.74 | 0.04 |
| `maintainability` | 0.64 | 0.77 |
| `doc_fit` | 0.49 | 0.55 |
| `doc_writing` | 0.36 | 0.56 |

`test_quality` shows no agreement on the held-back runs: `claude-opus-5-6` graded 11 of the 12 lower. Its mean over the 12 lies 1.1 points below. Five of its findings were checked in the patches, and all five were correct. What it overlooks was not measured.

## Consequences

**Positive**

- Each score names its defects and quotes the code, on the run page.
- The grades use the scale. The means per version run from 2.5 to 4.6.
- Versions v0.1.1 to v0.8.0, and the three tools, read on one judge.

**Negative**

- **One reading is not reliable.** On Claude Code runs, three readings of a facet lay within a quarter point in 75% of cases, and a point or more apart in 18%. A mean over a version's runs carries weight; a single score does not.
- **The size of a `test_quality` step depends on the judge.** Both judge models saw better tests in v0.8.0 than in v0.7.1. The older model puts the level of earlier runs higher, so the step is smaller on its scale.
- **The yardstick moved with the project.** The judge reads the architecture brief of each run's own base commit. The series holds six texts of it.
- **The judge also wrote v0.8.0.** A bias toward its own code is not excluded.
- **No person graded a sample.** The scores show drift over several versions; they do not state how good a change is in a reviewer's eyes.
- **The grader table reads lower.** Median judge quality is 3.5 for `skim` and 3.3 for `scrutinize`, where the replaced scores gave 4.2 for both.
- **A change of model or rubric costs a full regrade.** This one cost $258.

## Implementation

- `evals/judge/rubric-v2.md`; `evals/judge_verdict.py` (the score); `evals/run_eval.py` (`_judge_prompt`, `verdict_record`, `record_verdict`); `evals/summarize.py` (the findings on the run page).
- `evals/README.md` § Tier C hardening.

## References

- [2026-07-15-the-eval-bench](2026-07-15-the-eval-bench.md) — the tiers, and why the judge stays out of the bar
- [2026-06-13-documentation-standards](2026-06-13-documentation-standards.md) — the rules the writing questions follow
- [LLM Evaluators Recognize and Favor Their Own Generations](https://arxiv.org/abs/2404.13076v1) — the bias named above
