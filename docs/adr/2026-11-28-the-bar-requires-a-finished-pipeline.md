# The Bar Requires a Finished Pipeline

**Status:** Accepted

## Context

The [eval bench](2026-07-15-the-eval-bench.md) cleared an implementing run on three facts: the run completed, the hidden oracle passed, and the suite stayed green. The runner also records `result.pipeline.incomplete`, its completion rule: `built but never reviewed`, or `review cycle unconverged` with the reviewers' names. The bar ignored it.

Of 452 tagged runs, 19 carry the label and 18 of those cleared. The rule over the committed ledgers names 19 more among the 125 results that predate the field, so the record holds 38 unfinished runs, of which 37 cleared. The three order conditions below name two more, both cleared: 40 in all, 39 cleared. Each lowered its cell's cost per pass with a run whose pipeline never finished. One v0.5.1 rep, `vets-specialty-filter` r4, read on 2026-11-28, stopped while its implementer was still owed a return. Its ledger holds twelve records and neither a build nor a review. It cost $4.04, the least of six, and counted as a pass.

A bench that credits an unfinished run rewards any change that ends a pipeline early. The harness holds quality as an invariant, so its bench cannot price a saving that way.

## Options Considered

1. **Add the condition as a bar version, applied forward.** Chosen.
2. **Re-read the whole series under the stricter bar.** Rejected: 39 recorded verdicts and their cost cells would move, and every note and published figure that cites them.
3. **Keep the label advisory.** Rejected: the headline metric keeps rewarding an unfinished pipeline.
4. **Bump the `result.json` schema.** Rejected: the schema names the record's shape, and the bar version names how it is read.
5. **Leave an unfinished run out of cost per pass.** Rejected: its spend bought no pass, which is how the bench already treats a failed rep.

## Decision

**An implementing run clears bar 2 only when the bar-1 conditions hold and its pipeline finished.**

- **The run records its bar.** The runner stamps `bar` into `result.json`. A folder without the stamp reads under bar 1. No recorded result is rewritten.
- **Finished means the completion rule names nothing.** A build that was never reviewed, a review cycle that did not converge, and a run with no pipeline record each withhold the pass. So do a reviewer the latest plan names and who never reported, a build or an implementer start after the last review, and a router whose last decision still names a dispatch.
- **An unfinished run is a below-bar rep.** Its spend stays in the cost-per-pass numerator and it adds no pass.
- **The condition only withholds.** It reads the run's ledger, which agents write. Bar 2 clears no run bar 1 refuses, so a forged approval buys at most the bar-1 reading. Status, oracle and suite stay machine-verified.
- **The refusal bar is unchanged.**
- **The views name the bar.** The trend's legend dates the two bars, and a delta between rows of different bars is marked. A section lists, per version, the bar-1 runs whose record names an unfinished pipeline.
- **A missing fact withholds.** A bar-2 folder without its completion fact, or with a malformed stamp, does not clear.
- **A sweep is accepted on its total and on finished pipelines.** Each task runs three reps. The total stays at most 12% above the baseline, and no facet median drops a full point. `summarize.py --noise` recomputes the figure when the pin or the task set changes. A task outside its chance range flags the sweep. The rule is [`evals/README.md` § Accepting a sweep](../../evals/README.md#accepting-a-sweep).

## Consequences

**Positive**

- Cost per pass prices a finished pipeline. A version that stops early shows a lower bar and a higher cost per pass.
- The 40 earlier runs are named in a derived section, and none is rewritten.
- A later saving is judged on a bench that reads reliability.

**Negative**

- A delta across the bar boundary carries the bar change beside the version change.
- The bar reads an agent-authored source for one condition.
- A row can hold reps of both bars. v0.5.1 holds 21 bar-1 reps, and a rep added later reads under bar 2.
- The checkpoint ladder does not show the condition.
- A run whose ledger could not be collected loses its pass, though the rep was paid for.
- The trend figure's panel title still names a machine-verified bar.
- No run has been read under bar 2 yet.
- Bar 2's order conditions were written against the routers of recorded versions.
- Why the v0.5.1 rep ended early is not fixed here; [the root is held while a dispatch is owed](2026-11-28-the-root-is-held-while-a-dispatch-is-owed.md) takes it up. Its implementer returned no record, and the main session ended without asking the router for the continuation the router would have named.

## Implementation

- `evals/run_eval.py` — the stamp and the completion rule.
- `evals/summarize.py` — `bar_version`, `Run.cleared`, the marks, the derived Bar versions section.
- `evals/progress.py` — the same reading for a running sweep.
- `evals/README.md` — § Bar versions.
