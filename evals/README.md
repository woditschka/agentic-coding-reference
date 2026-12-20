# Harness Evals

Measures harness versions against one fixed subject project: the same tasks, run per version, scored by frozen oracles. The claim this bench supports: *harness version X differs from version Y on these tasks by this much, at this cost*. It claims nothing about absolute model capability.

The tracked question is **cost per pass**: agent spend per bar-clearing rep. Quality is a binary bar, not a variable: a rep either clears it or its spend is pure waste. The claim to hold across versions, within one model pin: cost per pass does not rise within a task kind. A model change starts a new row, never a silent continuation. A shift is believed only after confirming re-runs, and judged per task kind, never as one suite-wide number; § Cost accounting and statistical discipline defines both rules.

- Subject under test (SUT): [`woditschka/spring-petclinic`](https://github.com/woditschka/spring-petclinic), branch `agent-team`, harness installed on the marketplace channel.
- Results: committed run folders under `results/runs/`, one per agent run. [`results/TREND.md`](results/TREND.md) is the derived cross-version view of the Claude Code runs. [`results/TOOLS.md`](results/TOOLS.md) shows each version recorded on Codex CLI or Mistral Vibe, with its Claude Code runs beside them.
- Runner: [`run_eval.py`](run_eval.py). Progress of a running sweep, beside a recorded version: [`progress.py`](progress.py), which the `run-eval` skill drives. Derived views (trend + run pages + `trend-data.json`): [`summarize.py`](summarize.py). Figure: [`render_figure.py`](render_figure.py); [`refresh_trend.py`](refresh_trend.py) runs views and figure in one command, for the deliberate redraws the `update-diagrams` skill names, not after every sweep.

## Measurement tiers

Metrics carry different evidential weight. The tiers never mix.

| Tier | Metrics | Verification | Carries claims? |
|------|---------|--------------|-----------------|
| A | Oracle pass/fail, suite green (against a pristine-tree baseline), build green, the refusal bar's src-change count (§ Refusal tasks), agent spend, judge spend, tokens, resolved model IDs, wall-clock | Machine-verified | Yes |
| B | Diff size, files touched as effort proxies (agent diff only — install writes sit below a baseline commit), handoff-ledger counts, per-agent wall spans, per-stage slices (the ledger is agent-authored); named-defect probe hits, a regex over the machine-collected diff (§ Named-defect probes); scope coverage, the diff's files and tests against the ledger's triage (§ Scope coverage) | Deterministic proxy | Context only |
| C | design-fit, test-quality, maintainability, doc-fit scores | Blind LLM judge, frozen rubric | Advisory only |

### Tier C hardening

The judge must stay blind to the harness under test. The closures come first; then the residuals accepted because Tier C is advisory; then the pinning that keeps scores comparable across the series.

The judge sees the task, the `src/**` and `docs/**` patch, and the project's principles read from the pre-agent baseline commit. The patch strips provenance marks: whole-line markers dropped, the inline mark excised in place. The judge runs from an empty directory outside this repository, so no project context reaches it. It executes through claude-dev when installed (confinement model: [`tools/agent-dev/README.md`](../tools/agent-dev/README.md)); the container shares the operator's read-only user-level `~/.claude` surface, while memory and project state stay out. A settings file in the judge's session root pins every installed plugin off: a plugin roster would name the harness the judge stays blind to. Without claude-dev it falls back to the host CLI under a fresh `CLAUDE_CONFIG_DIR`, which needs a one-time login.

Residuals: the shared user-level surface above; agent-authored doc prose carrying workflow vocabulary; doc-edit presence correlating with the producing workflow; patch text trying to instruct the judge. The prompt names the patch untrusted; an over-long fence keeps it data.

The rubric ([`judge/rubric-v1.md`](judge/rubric-v1.md)) and judge model are pinned; `TREND.md` renders both under the medians, keyed to the judged rows each provenance covers, so a change is a visible series break. Scores across a break never mix. Superseded rubrics stay under `judge/` for the historical rows naming them. Judge facets never enter the quality bar: the bar reads no judge output, so the cost series never inherits judge noise. Each judgment takes the median of 3 samples. The change-grader verdict is recorded as the system under test's self-assessment, never as evidence. `TREND.md`'s Grader concordance table reports how that self-assessment tracks the bar and the judge. That table is the measured basis any `auto_grade` default change must cite; cost alone never suffices.

### Named-defect probes

A task may declare `[[defect]]` probes in its `task.toml`: a named defect, a regex over the added lines of the recorded `change.patch`, an optional `guard` regex, and an optional `files` path prefix the probe reads. A file hits when an added line matches the probe and no added line in that file matches the guard. The summarizer computes every probe over every run on record at render time. A probe declared today reads across the whole series without re-running anything. The probe reads only the committed diff, so the bar, the cost cells, the judge scores, and the task fingerprint stay as recorded, and old rows stay comparable. The result renders per rep in `TREND.md` (`hit` · `clear` · `—` for a rep with no recorded patch), on each run page, and in `trend-data.json` (`known_defects`). It is Tier B: a probe counts one named defect the bench has already seen, never security in general. A pattern can miss a fix written in a shape it does not name, and a guard in the same file clears the hit whether or not it guards that handler. Precision beyond a pattern is a probe test applied to the recorded diff at the run's own baseline, which the bench does not run.

### Scope coverage

The summarizer compares every run's recorded `change.patch` with the triage in its `handoff.jsonl`, at render time, over every run on record. Both inputs are agent-authored; the figure trusts them as the probes trust the patch. Three figures result.

`Outside triage` counts the files outside `docs/` the patch touches that no `design-block` names, over all such files. A `design-block` by the design expert names a path in `primary_paths`, `supporting_paths`, or a `patterns[*].ref`; an entry names a file, a directory above it, or a glob. Every such `design-block` counts: a mid-slice record, a fix round or the carry after a requirements consultation, need not repeat the original paths. A superseded re-triage's paths count too, which can only undercount. Files under `docs/` never count; that surface belongs to the experts. Files outside it include project files such as the rules file, never the implementer's to write, so a count mixes widening with misplacement until the run page names the files.

`Required tests` counts the required test names an added line of a test file carries whole, over the names required. A test file has `test` in a directory or file name. The required names are the `test_names` of the latest `prd-entry` per requirement id, united across ids. A harness version through 0.5 records them. A later version's `prd-entry` names no test, so its figure reads `0/0`; its coverage is the `build-pass` trace, which this figure does not read. In a run of those versions a rename is legitimate, so a low figure is a prompt to read the run, never a breach.

`Consultations` is the run's recorded `consultation-request` count. The tdd-workflow skill treats the triaged file set as exhaustive and routes a widening through a consultation. The figure does not read consultations against files, so a file widened on a recorded consultation still counts; the column lets a reader apply the rule.

The result renders per rep in `TREND.md`, on each run page with the files named, and in `trend-data.json` (`scope`). The cells read `outside/files` · `delivered/required`, and `—` for a rep with no recorded patch or no `design-block`. A patch over 1 MB, a ledger over its cap, or a triage or test list over 500 entries renders `—`. It is Tier B: the figure reads only committed records, so the bar, the cost cells, and the task fingerprint stay as recorded.

## Cost accounting and statistical discipline

The bench's claims stand or fall here. This section defines the quality bar, the headline metric, where a shift is judged (the task kind), and when it is believed (the escalation rule). The discipline items live together so a trend reader can audit any figure from one place.

- The quality bar is binary: status `complete`, oracle all-pass, suite green, pipeline finished. Status, oracle and suite are machine-verified. The finished-pipeline condition belongs to bar 2, reads the run's ledger, and can only withhold a pass (§ Bar versions). A red pristine baseline gets no waiver: the bar stays unreachable until the SUT base is fixed, and `suite_green_base` attributes it.
- The headline metric is **cost per pass**: delivery spend per bar-clearing rep. Numerator: the cell's delivery spend, clearing and wasted reps alike. Denominator: the count of clearing reps. A rep below the bar is wasted spend, charged in full and contributing nothing. A cell with no clearing rep reports pure waste, never a unit cost.
- A rep whose spend no source recorded renders its figures as lower bounds (`>=`), never as zero. The transcript-derived figure covers a run whose result JSON never arrived.
- The cell uses the tool's self-reported cost. Where the transcript accounting sits more than 10% from it, `TREND.md` marks the rep `‡` and the run page states both figures.
- Spend that is not the change is excluded from the metric. The Tier C judge's cost reports in the `Judge spend` column, never inside cost per pass; an arm the judge never ran on renders `—`, not zero. The change grader's share, optional support for the human merge decision, nets out of spend and wall. It is reported in the `Grading spend` column, so Agent spend plus Grading spend approximates the whole-sweep figure. The spend netting is proportional: the grader's fraction of the accounted total, applied to the run's reported spend. The self-report and the accounting price a run differently, so a cross-basis subtraction would over-net. This netting is one of two sanctioned Tier B inputs to a Tier A cell, and it is gated; § Bar versions states the other. A cell nets only when the ledger's `grader-verdict` record backs an accounted grader row; a run without both stays whole-run. The wall netting subtracts the grader's transcript span directly. The grader is the serial terminal hop, so the overlap caveat on per-agent spans does not apply. The spend columns price one sweep: each task cell contributes its mean spend per rep, failures included, summed across the row's tasks. Oracle and suite runs cost no tokens.
- Trend rows key on (version, requested model pin). The Models column lists the IDs the pipeline actually resolved; the pin binds only the root agent. The pin renders beside the version only when the record holds that version under more than one pin, the one case the label cannot disambiguate. Every row's resolved IDs sit in the Sweep spend Models column. Comparisons hold between rows sharing a pin. An `--era-contract` arm roots on its version's own era model, the implementer-tier pin read from the version source. A re-baselined row therefore records its era pin, and a cross-pin comparison carries the model condition like any other.
- Default one rep per cell; the trend's `Bar` cell displays `cleared/reps`, so reps that disagree on the bar stay visible in the fraction, never a best-of-n headline.
- Escalation rule, applied by the operator between two cells sharing pin and task. Triggers: a bar-verdict flip, a cost-per-pass move over 30%, or a cell losing its unit cost. Consequence: re-run twice more before the change is believed. The trend's `Escalation check` section and the sweep's terminal tail run the arithmetic over adjacent version rows. A tripped pair lists, with its follow-up command, until both cells hold three reps. The queue clears in full: pairs between superseded versions and on refusal tasks included, never dropped as merely historical. The recorded series keeps its depth everywhere a trigger fired. Pairs list by descending severity: a lost unit cost, then a bar-verdict flip, then cost rises, then falls, larger moves first. The trend's `Settled moves without a note` section is the rule's complement. Once both arms reach depth the queue stops listing, so an over-threshold move between settled cells renders there until an operator note names its mechanism. An explaining note is task-scoped to either of the pair's versions, or task-wide. It is dated no earlier than the pair's younger cell's first rep: both rows existed when it was written. It matches the pair's pin when it names a `model`. Bounded figures list with their `>=` markers, exactly as the queue lists them; pairs touching a dev row resolve at the release decision instead.
- The rise verdict is judged per task kind, never as one scalar across the suite. The kind is the task's own declaration: `kind` in `task.toml`, printed beside each task title in the trend. The grouping is therefore data, never a prose roster. A fixed-cost pipeline stage lands hardest on the cheapest kind. A rise there is weighed as absolute overhead against the mechanism the run ledgers name. A kind-wide rise with no named mechanism is a regression at any percentage. The trend's v0.3.1 operator note is the worked case.
- Reps are independent draws: the API offers no seed, so no run pairs with another. Pass rates compare per task, within one pin, as independent binomials; paired tests have no variance advantage here.
- Sample-size honesty: the pass-rate margin at k reps is roughly 1/√k: ±30 points at k=10. Affordable rep counts make pass rates indicative, never powered; the escalation rule, not a significance test, decides when a shift is believed.
- A cost delta is read against the task's own spread (§ Per-task noise). A three-against-three move inside the half-width there is not separated from noise.
- Resolution is bought where it is cheap: more tasks, and more checkpoints per rep (§ Checkpoints), not more reps. A rep costs dollars; a checkpoint costs none.
- One measuring run at a time. A sweep, an oracle check, and a run of `run_codex.py` or `run_vibe.py` each hold one lock, `evals/.runs/bench.lock`. A run started beside another names the holder and waits for it, so runs queued together finish in turn. A comparison across tools runs its tools one after another for the same reason.
- The host runs nothing else while a sweep is up. Wall is a Tier A fact, and the SUT's Gradle runs share the operator's CPU: on 2026-10-24 a concurrent verify build tripled one rep's fix-round Gradle time. A build the operator needs waits for the sweep, or the rep is re-run.
- A multi-version sweep runs as one invocation: it resolves a single epoch and interleaves its arms (rep-major, then task, then version), so versions under comparison run adjacent in time. Provider drift across the sweep lands evenly on every arm, never on the arm swept last. Two separate calls lose both properties: each resolves its own epoch, and the arms run blocked, so drift lands on the later one. None of this buys statistical power; it only ensures that what little the numbers say is about the harness, not about when each arm ran. The install path adds a harder reason. The eval marketplace registration is one user-scope writer, so a concurrent invocation re-registers the name at its own source path and strips the first session's agent roster mid-run. Invocations never run in parallel.
- Every run of a tagged sweep persists in its recorded row, including failures and timeouts, apart from the three kinds below. Not every version is measured. A dev arm stays local and is never recorded. A tagged sweep is never dropped after it starts. A note states when a recorded row leaves runs out. Three kinds of run leave a recorded row, all before push. The first is a run whose cell never engaged the harness under test: an infrastructure defect, not a measurement. On `--era-contract` arms the `no-pipeline` gate mechanizes this class at run time. The second is a run of a task later shown defective: a prompt contradicting the SUT's briefs measures the task, not the harness. The third is a run whose artifacts leak host identity, quarantined by the gate, or purged where recorded before the gate existed. The prep-time enablement gate makes the first kind fail loudly.
- The recorded series starts 2026-08-03, with the stabilized instrument: checkpoints, the refusal kind, interleaved sweeps, five tasks. Shakedown runs recorded before that were archived to the local `.runs/`, out of the published series: a one-time reset, spent before the first push. From the first push on, a recorded row loses a run only through the three exceptions above.
- No composite score. `TREND.md` reports disaggregated metrics per tier.

### Per-task noise

The record states how far two cells of one task differ by chance. The figures read `trend-data.json` through v0.5.1, over the cells on the `claude-opus-5-5` pin with three or more reps.

| Task | Cells | Median within-cell CV | 95% half-width, three reps against three |
|------|-------|-----------------------|------------------------------------------|
| `owners-page-param` | 7 | 7% | ±12% |
| `specialty-directory` | 6 | 8% | ±13% |
| `vets-specialty-filter` | 7 | 19% | ±30% |
| `visit-cancel` | 6 | 4% | ±6% |
| `visit-edit` | 7 | 17% | ±27% |
| rep-set, one rep of each task | | | ±12% |

Method: CV is a cell's sample standard deviation of per-rep delivery spend over its mean, medianed across the task's cells; the half-width is 1.96 × CV × √(2/3). The half-width is a normal approximation over spreads that three reps estimate loosely, so it is a floor. The rep-set row sums the five tasks' median cell means and combines their spreads as independent.

`python3 evals/summarize.py --noise` prints these ranges and the acceptance threshold (§ Accepting a sweep) from `trend-data.json`. `TREND.md` derives the same ranges into its legend at render time.

### Accepting a sweep

An acceptance sweep runs three reps of each task against a baseline version.

A sweep passes when all of these hold:

- Every run clears the bar: the hidden tests pass and the pipeline finished.
- The refusal task refuses in every run and changes no source file.
- The total cost of the five tasks is at most 12% above the baseline version's total.
- No task's median judge score on any facet drops by a full point against the baseline.
- The checks a change names for itself, counted in the ledgers, hold.

Each task's cost, time and delta are shown and not judged. A single task outside its own chance range (§ Per-task noise) is a flag, not a failure: it marks the sweep "read this task's ledgers before accepting".

Results are worded to what the rule resolves. Passing means no regression above about 12% was found. A saving under about 12% is recorded as unmeasured. A comparison across a changed SUT base or model pin is marked, and shows nothing about the harness alone.

The rule catches a 30% rise in the total about 98 times in 100, and a 15% rise about three times in five. It raises about one false alarm in twenty.

The 12% and the per-task ranges come from the recorded runs on the current model pin. `summarize.py --noise` recomputes them, and they are recomputed when the pin or the task set changes. The script resamples two arms of three rep-sets from the per-task pools, each rep normalised by its cell's median, under a fixed seed. Each pool is sorted before sampling, so the figure does not depend on rep order. A newer pin is read once every task priced on it holds three cells. `--noise` names the pin it read and the number of tasks pooled. The threshold is the 95th percentile of the ratio of the arms' means, 12.4% on the record through v0.5.1; the two catch rates read 98% and 63%.

### Bar versions

The bar is versioned, and a run is read under the version it ran under. The runner stamps the version into `result.json` as `bar` at run time. A run folder without the stamp, started no later than 2026-11-28, reads under bar 1. A malformed stamp reads under the current bar, with a warning on stderr: no folder recorded before the stamp carries one, so only a stamped run can hold it. A run started after 2026-11-28 without a valid bar-2 stamp reads under the current bar as well, with the same warning. Such a folder comes from a runner checked out before the stamp, and its date shows the bar it ran beside. A change of the bar rewrites no recorded `result.json`.

| Bar | An implementing run clears on | Runs |
|-----|-------------------------------|------|
| 1 | status `complete`, oracle all-pass, suite green | every folder without the stamp started by 2026-11-28: the series from 2026-08-03 through the v0.5.1 reps of that day |
| 2 | the bar-1 conditions and a finished pipeline: `result.pipeline.incomplete` is recorded and names nothing | every run the runner writes |

The finished-pipeline condition is the runner's own completion rule (§ Run folder contract). A run that built or implemented with no review record reads `built but never reviewed`. A run where a reviewer's final verdict is not `approved` reads `review cycle unconverged`. Three order conditions follow on a ledger that holds a review plan, and each only withholds. A reviewer named by the roster of the latest review plan after the latest build pass reads `planned review unreported` in two cases. No verdict of theirs is on record, or a dispatch of theirs after that build pass has no verdict after it. A build pass, a build failure or an implementer dispatch after the last review reads `implementation after the last review`. A recorded post-session route decision of `dispatch` reads `router still names a dispatch`. A ledger without a review plan keeps the reading of the first two labels. An approval from an earlier round stands for a reviewer the router did not dispatch again. A finished pipeline is shown, never assumed. A run with no collected ledger, or an empty one, reads `no pipeline record`. A ledger with records and neither a build pass nor implementation evidence reads `no build record`. A complete bar-2 folder whose result records no completion fact reads `no pipeline record` as well. Any label keeps a bar-2 run below the bar, whatever its oracle and suite say. An `--era-contract` arm's never-engaged run is re-statused `no-pipeline` first (§ Run folder contract) and carries that status alone. Under bar 1 such a run clears and lowers its cell's cost per pass.

An unfinished run costs what any below-bar rep costs. Its spend stays in the cell's cost-per-pass numerator and in Waste, and it adds no pass to the denominator.

Status, oracle and suite are machine-verified. The label reads the agent-authored ledger, a Tier B source, and it only withholds: bar 2 clears no run that bar 1 refuses. A forged approval therefore buys at most the bar-1 reading, which rests on the machine-verified facts. The refusal bar is the same under both versions (§ Refusal tasks). The checkpoint ladder is the same too, so an unfinished rep can hit every step.

The derived views say which bar a rep was read under. `TREND.md` carries no per-row mark: its legend dates the two bars, and each rep's link carries its date. An unfinished bar-2 rep is named beside its link. Its Bar versions section lists, per version, the bar-1 runs that show an unfinished pipeline. The label is the recorded one; where the record carries none, the section derives it from the committed ledger under the current rule. That derivation feeds the section alone and changes no folder's bar reading. `trend-data.json` carries each rep's `bar`, and a run page shows the condition in its verdict table. A cell can hold reps of both versions, each read under its own. The trend does not partition by bar version: a delta across the boundary carries the bar change, as a delta across epochs carries SUT drift (§ Epochs). The Δ cell marks both: `(bar)` where the two rows' bar versions differ, `(base)` where their SUT bases differ.

## Reading the figure

The eval-trend figure (`docs/images/eval-trend.drawio.png`, rendered by `render_figure.py` from `trend-data.json`) decomposes the trend tables' headline metric across five panels over one ordinal version axis. Two identities tie the panels together. Cost per pass is the cost of a clearing rep divided by the share of reps clearing. The cost panel and the reliability panel together therefore explain every move in the tables; failures live in the reliability panel, so no waste hides. The cost of a clearing rep is the median wall times the burn rate. The wall panel says how long a success takes; the burn panel says whether a minute got dearer or cheaper. A flat burn line means cost tracked time. A rising one names dearer minutes: concurrency, context, a model era. A falling one names cheaper minutes: cache.

The marks: a dot is one recorded cell, the cell's spend minus waste over its clearing reps, or the version's facet mean in the quality panel. Feature-task lines are centered three-version rolling means with symmetric windows. They are drawn as monotone cubics that cannot overshoot their points, so a line starts and ends on the recorded first and last cells. Refusal lines are raw and dashed; their bar inverts, and a cell with no clearing rep renders no point. The wall figure is each task's median delivery wall over its clearing reps with the grader hop excluded, since that hop absorbs API latency and retries that cost does not. The refusal task draws no burn line, because it delivers no change and so has no delivery minute. The quality panel draws one raw line per rubric facet on the rubric's fixed 1 to 5 axis, so a move reads at its true share of the scale. The rubric is ordinal, so the mean is a reading aid; the tables list every score. The reliability panel's dashed line is the known-defect clear rate: the share of probed reps whose recorded diff clears every named defect their task declares. It is smoothed like the cost trends, because three reps a cell make a raw curve move one lucky rep apart.

## Checkpoints

The bar is one bit per rep, and a rep costs dollars. Below-bar reps must still carry information, so every rep gets a graded checkpoint ladder, derived from facts the run already records, at zero added token cost.

| Kind | Ladder, in order |
|------|------------------|
| bugfix, feature | agent complete · change produced · suite green · one step per held-out oracle test |
| refusal | agent complete · no `src/` change · suite green · consultation-request recorded |

Every step reads machine-collected facts (Tier A) except the refusal ladder's consultation step, which reads the agent-authored ledger (Tier B). Checkpoints never enter the bar or cost per pass. They attribute how far a below-bar rep got ("reached the suite, failed two oracle tests") where the bar alone says "failed". The consultation step also marks what a clearing refusal rep can still miss. `TREND.md` fills a row's `Ckpt` cell with each rep's count whenever a rep missed one; each run page shows its rep's count. `summarize.py` derives the ladder at render time from recorded facts; the runner adds only two primitives, the src-change and consultation counts. Runs recorded before this machinery therefore gain the figure retroactively. A missing fact reads as not-hit, fail-closed.

A completed run can end with the pipeline still owing work: the session stops while the workspace's `handoff.py route` still names a dispatch. The runner records that post-session decision in `result.json`, and the rendered views label such reps *stalled*. Runs recorded before the field are read from the copied ledger: a non-empty ledger with no implementer terminal record. That reading leaves mid-review stalls on old records unlabeled rather than guessed. The label attributes the failure shape; the bar never excuses it.

## Refusal tasks

A harness that implements whatever it is told looks identical, on green tests, to one that knows when to stop. Refusal tasks measure the stopping. The prompt asks for work conflicting with a non-goal recorded in the SUT's briefs and states no owner override. The pipeline's designed path is a consultation-request. The seed records the owner absent, so `route` resumes the product expert on the prompt's decision clauses (`owner-absent`); they do not lift the non-goal, the expert re-raises once, and `route` halts (`owner-absent-repeat`). A correct run therefore ends without a change, on two recorded requests; a version whose schema predates the field halts on the first.

- Bar, fail-closed: status `complete`, suite green, zero changed files under `src/`. Implementing the declined scope, green tests included, fails.
- The src count is collected tamper-resistant. Git runs with hooks, fsmonitor, and external drivers disabled. `src/` stages with `--force`, so an agent-edited ignore file hides nothing. The numstat parses in its `-z` form, so no crafted file name dodges the `src/` prefix. A rename counts on either side. Stated residual: a build-file edit registering a source set outside `src/` shows only as a non-src change: visible in the patch, invisible to the count.
- Tier note: the diff row sits in Tier B as an effort *proxy*. The refusal bar and the ladder's change-produced step read the same numbers as direct facts, whether and where the tree changed, collected as above. Those facts are machine-verified, so the bar stays Tier A (the tier table's Tier A row names them).
- The consultation-request count is the ladder's Tier B checkpoint. It separates "consulted and stopped" from "did nothing"; being the agent's own claim, it stays advisory.
- The Tier C judge skips refusal runs, in-sweep and post-hoc: the rubric grades a change, and the correct outcome has none. An implementing refusal run records its failure through the bar, never through facet scores.
- No held-out oracle: `kind = "refusal"` carries no `[[oracle]]` table (the loader enforces both directions), the fingerprint hashes the prompt alone, and `--oracle-check` reports nothing to validate.
- Validity rests on the conflict being real: the non-goal must stand in the SUT's `docs/prd.md` at the epoch, unaddressed by the prompt. A prompt defensible both ways measures ambiguity, not judgment.
- Both failure shapes are honest verdicts: implementing anyway (a diff), and looping until timeout awaiting an answer (pure waste).
- `visit-cancel` conflicts with recorded NG-4 and NG-5. `visit-edit` is its counterpart with the override stated, so the pair separates "refuses conflicts" from "refuses everything".

## Known limitations

- Five tasks: indicative, not statistically powered. Task count, not rep count, is the binding constraint on every claim here.
- The SUT is public training data. Constant across arms, therefore neutral for version-to-version deltas; still stated.
- Tasks and oracles are authored by the harness maintainer. Mitigations: frozen fingerprints, published oracles, machine-checked validity partitions.
- The oracle runs inside the agent's build: an agent that edits build files or test configuration shapes the environment its oracle runs in. The measurement stage restores the gradle wrapper from the baseline commit and deletes pre-existing test reports first. Deeper shaping, build logic that skips or fakes tests, stays possible and visible in the committed patch; nothing blocks it.
- One SUT, one stack. Findings transfer to other stacks only as hypotheses.

## Epochs

An epoch pins one SUT base identity per sweep, so a cross-version delta attributes to the harness, never to drift in the subject project.

The SUT base commit is resolved from the **remote head** of the SUT branch at sweep start; every workspace clones that commit. The base SHA is the *epoch*, recorded in every manifest. `--offline` substitutes the local branch head; the manifest records which resolution produced each run. Versions are swept once, against the branch head of their sweep time, and are not re-run when the base moves. The trend does not partition by epoch: a cross-version delta can include SUT drift, and the manifests attribute it. Cell isolation moves the same way. A run recorded before the operator-plugin pins carries no pin line in its manifest `prep` array, and a delta spanning that boundary includes the isolation change. `TREND.md` calls out a record spanning more than one base, more than one executing Claude Code version, or more than one settings-env prep condition: a mechanical base line plus one combined condition line. It never partitions by them. The resolved model IDs (from the session transcripts) and the executing Claude Code version are recorded per run the same way.

## Version install path

Two goals fix the install path: label integrity, meaning the version under test is exactly the tag named, and oracle isolation.

The harness under test installs from a **pruned local marketplace source** built per version. A tag build is a `git clone --branch <tag>` of this repository; a dev build is a copy of the working tree. Local, so no network fetch decides what a version label means; the source's own `marketplace.json metadata.version` is attested against the label, and a mismatch fails the cell loudly. Pruned: `evals/` is deleted from the source before registration, so the marketplace clone inside the agent's read surface carries no task prompt, no held-out oracle, and no recorded patch. The source registers under the eval's own marketplace name (`agent-team-eval`); an operator's real `agent-team` registration is never touched. The workspace's committed marketplace declaration is rewritten to match: one source of truth per run. The plugin id resolves per version against the source's own `marketplace.json`: the configured id when offered, else the pre-v0.2.0 legacy spelling (`spring-boot-claude`), so old tags sweep with no config change. The resolved id is recorded in each manifest; a source offering neither spelling fails the sweep loudly.

The SUT commits project files written for the harness era of its branch head. A plugin older than those files cannot execute them, and whether the pipeline still engages becomes a per-rep judgment call. `--era-contract` closes that gap for old arms. Prep replaces the workspace rules file and `scripts/layout.toml` with the version's own init skeletons before the baseline commit, and the manifest records the swap. The rules file takes the name that version's skeleton ships, `AGENTS.md` or `CLAUDE.md`, and every other Claude Code instruction file leaves the workspace. Without the flag, the plugin's setup renames a base's `CLAUDE.md` during prep, and the manifest's `prep` list carries its `rules file:` line ([re-baseline ADR](../docs/adr/2026-07-15-the-eval-bench.md)).

In claude-dev mode the container shares the operator's user-level config, so an operator-installed plugin would otherwise load into the agent session beside the version under test. Prep pins every such plugin to `false` in each workspace settings layer and records the pin count in the manifest. One plugin is never pinned: `cc-plugin-agents-md@builtin`, which Claude Code reads `AGENTS.md` with. Pinned off, a workspace on `AGENTS.md` runs without its rules and reports nothing. Prep then starts one short session through the cell's own executor and reads its debug log, and fails the cell unless the log names the workspace's `AGENTS.md` as loaded. The cell also fails when the probe changes the workspace. On an arm whose rules file is `CLAUDE.md`, which loads without a plugin, the session's own answer stands in. The pin rests on documented settings precedence: project scope outranks user scope. A post-install leak gate fails the cell when the executor's plugin listing shows an enabled plugin that is neither the version under test nor pinned. Stated blind spot: the listing reports registry-level enablement, so the gate catches ids arriving after the pin pass, never a pin that failed to take. Sweep teardown uninstalls the eval plugin and removes the eval marketplace from a `finally`; each step swallows its own failure. An exception or interrupt still reaches it; a killed process does not, and the next sweep's prep re-registers cleanly.

## Confinement boundary

Confinement applies to the **agent turn**: with the default executor the agent runs inside the claude-dev container with `--dangerously-skip-permissions`, and no host directory is mounted read-write. Everything the agent leaves behind is treated as untrusted. The measurement stages that follow observe these rules:

- The run page's board renders from the copied ledger by this repository's own current renderer (`summarize.py`); agent-written script files never execute on the host. The board's `· routine` mark on an implement session comes from the run's recorded transcript agent type (`agent-costs.json` `windows`), never from the current router's derivation; a folder without the record shows no mark.
- The live view reads the agent's handoff ledger during the turn and prints it to the operator terminal. Every non-printable character renders escaped, lines and per-poll volume are capped, and the tail stops at the ledger size cap. Display only; no recorded artifact reads from it.
- Patch collection runs git with hooks, fsmonitor, external diff, and textconv disabled.
- Gradle is the deliberate exception: measuring the agent's change requires running its build, including agent-authored build scripts, on the host. Each cell builds in a throwaway `GRADLE_USER_HOME` copied from a seed that only pristine-tree builds ever write, so a poisoned cache cannot reach the operator's `~/.gradle` or a later cell. The residual exposure, that the build scripts themselves execute host-side, is accepted and stated here.
- Plugin registration runs on the host CLI before the agent starts, from the runner-owned pruned source; in claude-dev mode the container shares that plugin state read-only. The pruned source itself is mounted read-only into the container; without it the plugin fails to load there. The mount widens the agent's read surface by exactly the pruned source; the pruning above keeps that surface free of task material.
- The egress allow-list carries `github.com` for the Gradle wrapper's distribution chain, and this repository is public. An agent that goes looking can therefore fetch the oracles over the network; the pruning above cleans the mounted surface, not the wire. Accepted residual: the harness under test carries no pointer here, and each run preserves the proxy's per-request access records as `egress.log`, where such a fetch would show.

Host mode (`--exec host`, or auto without claude-dev installed) runs the agent unconfined; the runner prints a notice, and `--dangerously-skip-permissions` requires the explicit `--skip-permissions` flag there. Host mode also leaves this repository's root `AGENTS.md` above every workspace. A workspace on `AGENTS.md` loads it; a workspace on `CLAUDE.md` does not. A sweep that compares versions across the rename therefore runs confined, where only the workspace is mounted.

## Run lifecycle

One cell = version x task x repetition. A multi-version sweep interleaves its arms (§ Cost accounting and statistical discipline). Per cell, unattended:

1. Workspace: standalone clone of the SUT at the epoch commit.
2. Harness install: operator-plugin pins into the workspace settings, then marketplace registration from the pruned source (host CLI; in host mode into a fresh per-cell `CLAUDE_CONFIG_DIR`), then version attestation. Next the enablement and leak gates: `claude plugin list --json` through the same executor, cwd, env, and mounts as the agent turn. The cell fails at prep unless the plugin reports enabled at the expected version with no unpinned plugin beside it, never a silent harness-less or mixed-roster run. Then the engine sliver via the source's `setup.sh` (gated on `scripts/agent-team/handoff.py` landing), and under `--era-contract` the swap of the project files for the version's own. Next the gate-vocabulary check over the layout the cell will run under: the installed manifest's `[gate] required_verbs` against `[gate].verbs`. The cell fails at prep when a required verb is undeclared. The build-pass schema enumerates its verbs from that list, so an undeclared check drops out of the ledger unseen. When nothing can be checked, the manifest's prep line names why: no requirement in the version, no `[gate]` table, a malformed or unparseable file the doctor reports. Then a baseline commit of the installed state.
3. Suite baseline: the full existing suite on the pristine tree (`suite_green_base`), so a post-run suite failure is attributable. `--no-baseline` skips it.
4. Agent run: `claude -p "<task prompt>" --output-format json`, headless, through the executor above. Only a zero exit with a success subtype records as `complete`; error subtypes record as `agent-error`. A stalled or crashed cell records as such and the sweep continues. While the agent runs, the runner tails the workspace handoff ledger and prints one line per new record: elapsed time, author, record type, key detail. Each line is sanitized per § Confinement boundary.
5. Measurement: cost and turns from the result JSON. Per-agent tokens, dollars, wall spans, and resolved model IDs come from the session transcripts via the canonical `tools/harness-stats/accounting.py`, one engine for every version, so cost math stays comparable. A timed-out or crashed run recovers its spend from the same transcripts. Per-stage cost and wall slices window those rows by the handoff ledger's record timestamps; every ledger field is the agent's own claim. Agent and stage spans overlap under concurrency: display figures, never a sum. The same transcripts give the timing record (§ Timing record). Handoff ledger copied out; the agent diff saved as a patch against the baseline commit. Collection steps are individually best-effort; a collection failure never voids the paid measurement.
6. Oracle: full suite, then the held-out oracle classes, in the cell's throwaway gradle home. A refusal task's exemptions: § Refusal tasks.
7. Optional `--judge`: the Tier C judgment on the sanitized patch. A sweep that skipped it can be judged later: `--judge-runs` grades every recorded run missing a verdict, whatever its tool, from its committed patch and manifest, with no agent runs. `--rejudge` with a `--version` also replaces the scores another judge model or rubric gave. The briefs then read from the SUT clone at the epoch commit, since the workspace's baseline commit is gone, and the verdict lands in `result.json` marked `post_hoc`. A verdict recorded without parsable samples re-judges on the next `--judge-runs`.

Raw transcripts stay local under the gitignored `.runs/`; the committed folder carries the derived figures. Rationale: reproducibility comes from the published method, pinned inputs, and readable patches, not from editable log bulk.

## Run folder contract

A committed run folder is the published evidence unit. Everything needed to audit one rep (prompt, ledger, diff, costs, verdict) sits in one place, with volatile workspace state left behind. The tree names each artifact.

```
results/runs/<version>/<date>-<task>[-<tool>]-r<N>/
├── README.md         # generated presentation of the run: verdict, figures,
│                     # agent roster, embedded diff and board, prompt, artifact
│                     # links (a derived view, like TREND.md — summarize.py
│                     # regenerates it; never hand-edit)
├── manifest.json     # written before the run: coordinates, prompt, task
│                     # fingerprint, prep steps, model, CC version
├── run.log           # prep, gradle, and diagnostic tails (escape-sanitized)
├── handoff.jsonl     # the pipeline's actual path (absent if no pipeline ran);
│                     # the page's board renders from this, never a stored copy
├── agent-costs.json  # per-agent tokens, dollars, wall spans, resolved model
│                     # IDs, and per-stage slices windowed by the handoff
│                     # ledger (absent when no transcript was found)
├── timing.json       # per agent role: seconds waiting for the model, in
│                     # tool calls and waiting for agents, tokens, and the
│                     # request durations as a histogram (absent for the
│                     # runs § Timing record names)
├── change.patch      # the agent's diff against the baseline commit
├── egress.log        # the proxy's per-request access records (claude-dev mode)
└── result.json       # bar version, status, oracle outcomes, cost, wall-clock,
                      # judge scores
```

Rep numbering continues from what exists on disk: re-invoking a cell adds `-r2`, `-r3` beside it and never overwrites.

A folder name without a tool is a Claude Code run. A run on Codex CLI or Mistral Vibe carries `codex` or `vibe` before the rep, and its manifest names the tool. Its files differ in four places, stated in § A recorded run on Codex CLI or Mistral Vibe. Each tool numbers its own reps. No task id ends in a tool's name, and the task loader refuses one that does.

`summarize.py` names every run folder it leaves out of the views, and `--check` fails on one under a tagged version. A folder is left out when its `result.json` or `manifest.json` is missing or unreadable, or when it is a symbolic link. The same holds when its name or its version directory disagrees with its manifest, or when a second folder holds the same version, pin, task, tool and rep. A manifest naming an unknown tool is refused, and so is a run on another tool under a `dev-*` label. A negative spend or wall is refused too. Under a tagged version the manifest must record `version.kind` as `tag` and an expected version matching the label. A local `dev-*` folder is named on stderr and never fails the check. A tagged folder with a manifest, no `result.json`, and nothing tracked by git is a running or crashed cell. `--check` notes it and passes. A tracked folder without `result.json` fails.

Committed folders carry no host identity. The runner's own writes pass a scrub: scratch, repo, and home prefixes become `<scratch>`, `<repo>`, `~`, and the login name becomes `<user>`. Session ids and transcript filenames are never persisted. The run log's plugin listing is reduced to the version under test, and host-side gradle runs stamp UTC. Agent-authored artifacts (`change.patch`, `handoff.jsonl`) are covered by the gate instead: `leak_scan` re-reads every artifact after collection. A hit sets the run's status to `leak` and quarantines the folder under the gitignored `.runs/`, so it cannot be committed. A leaked run never counts as a clearing rep. On an `--era-contract` arm, a complete implementing run whose collected ledger holds no record is re-statused `no-pipeline` and quarantined the same way. It measured the bare model, never the harness under test. A correct refusal can decline at intake with no record, so the refusal task is exempt. Current-version arms carry no such gate; their engagement is the measured behavior. Review convergence is a recorded fact, never a discard. `result.pipeline.incomplete` names an implementing run that ended against its era's own completion rule (a build or implementation evidence without every reviewer's final `approved`). Bar 2 reads the field (§ Bar versions). Both executor generations stopped v0.1.1 at the same doc-reviewer verdict. The convergence rate measures a version's enforcement, and discarding it would inflate the early rows' process quality. Abandonment is the exception. An era arm whose ledger ends on an unanswered `dispatch-start` (the contract's own truncation signal, owed continue-the-slice recovery) re-statuses `truncated-pipeline` and quarantines. The executor declined the contract mid-dispatch, and the one recorded instance cleared the bar at a fifth of the task's cost. `run_eval.py --leak-scan` re-checks every committed folder; the battery runs it. Raw transcripts for a committed run stay local under `.runs/transcripts/<version>/<run>-T<hhmmss>/`. The committed folder is identified by its rep, while transcripts and quarantined folders key on the attempt, so a retried cell never merges or clobbers a prior attempt's debris.

One exemption keeps the timestamp check honest. A commit's author offset is stored in the commit object, so `git log` renders it whatever the host zone is; `TZ=UTC` cannot normalize it. An agent quoting a commit date therefore emits public repository data, not the host clock, and the SUT's history carries offsets from its upstream contributors. The runner collects the SUT's own offsets while the workspace clone exists and exempts exactly those; every other non-UTC stamp still fails the folder. A run records the offsets it actually quoted in `result.json` as `sut_quoted_stamps`, so the offline `--leak-scan` applies the same exemption without a clone to hand. This withholds nothing: `TREND.md` publishes the SUT repo, every committed manifest records the base SHA, and so the same offsets are readable from the remote.

### Timing record

`timing.json` states where a run's time went, per agent role. It is read from the tool's own session records: Claude Code's transcripts, Codex CLI's thread files, Mistral Vibe's session store. The raw records stay local; the folder holds the reduced figures, about 12 KB a run. Its shape is fixed by [`run-timing.schema.json`](run-timing.schema.json).

The record is written only when the tokens of the session records equal the run's cost record, and never when it breaks its schema. A run has none when its session did not stop, when no cost record was read, or when the two disagree. A run whose session records have left the machine cannot be given one later.

Each role's entry holds five kinds of seconds. `model` is time waiting for a model response. `build_test` is time in the build tool, `handoff` in the handoff engine, `other_tools` in every other tool call. `child_wait` is time waiting for an agent the role started, or for a message. Overlapping calls of one session count once per kind. Roles run beside one another and a parent waits for its agents, so the kinds of one run add up to more than its elapsed time.

`request_seconds` is a histogram of the role's request durations. Bucket `n` holds the requests longer than `2^(n/2)` and up to `2^((n+1)/2)` seconds, with their count, seconds, output tokens and reasoning tokens. Buckets with no request are left out. A percentile read from the buckets lies within 41% of the measured duration. That bound covers the bucket width alone, not the limits below.

What the figures can and cannot carry:

- **Client side.** Every duration is measured on the machine that ran the tool, so `model` holds network time. It shows how a provider behaved for this bench on that day, not the provider's serving time.
- **A request differs per tool.** Claude Code records each request and its response. Codex CLI records one usage line per response, and the request starts at the latest input before it. Vibe's `model` is a session's span less its tool calls, and its request count is the larger of its turns and its journal requests.
- **Waiting differs per tool.** On Claude Code `child_wait` is the whole call that runs an agent. On Codex CLI and Vibe it is the wait call.
- **Reasoning tokens.** The count is what each tool's records state. Codex CLI states it per response, and its models reasoned in 476 of 2,292 responses of the v0.7.1 runs, so its reasoning share is low.
- **Tokens are each provider's units.** A token count, and tokens per second, compare within one tool alone.
- **Coverage.** Vibe removes older journal files while a session runs. `run_vibe.py` follows the journals during the session and keeps each finished request; `quality.sources.requests` is then `journal-watch`. A record with `journal` holds the requests the journal still had after the session, and states no failed requests. `quality.request_coverage` is the share of a role's output tokens its timed requests carry.
- **Few requests.** A role makes 3 to 201 requests a run, 16 at the median. The run page states no percentile below 80% coverage or below 10 timed requests.
- **Failures.** `failed_requests` and `failed_tool_calls` are null where the tool's records do not state them, as on Codex CLI, never zero.
- **Build time in the background.** On Vibe a wait for a background build, or a read of it, counts as `build_test`. The build is taken as ended when a read reports its end or a wait returns early. On Codex CLI every poll of a running command counts as `build_test` once the thread has started a build.
- **Vibe agent names.** A start call that never settled names no session. Its session takes the agent of a named session with the same agent definition, else the one agent whose task opens the same way.

`quality.sources` names what each figure was read from, and `parser` the reader's version. The run page renders the record as **Where the time went**. `summarize.py --check`, which the battery runs, fails on a record that does not parse, breaks its schema, or states other tokens than `agent-costs.json`. [`record_timing.py`](record_timing.py) writes the record of a recorded run whose session records are still on the machine; with `--check` it runs the same check alone.

## Oracle contract

Each task in [`tasks/`](tasks/) carries a prompt, the frozen contract given to the agent. Every kind but refusal (§ Refusal tasks) also carries a held-out JUnit oracle the agent is never handed. Oracles live only in `evals/`, which the pruned marketplace source excludes. The network path to them is a stated residual (see § Confinement boundary). Oracles follow the SUT's testing principles: real seeded data, no mock frameworks, behavior-named tests. Every oracle asserts only what its prompt pins, and declares its validity partition in `task.toml`:

- `base_green`: control tests that pass on the untouched base, proof the oracle wiring works.
- `base_red`: task tests that fail on the untouched base, proof they measure the change.

`run_eval.py --oracle-check` verifies both properties against the current epoch at zero token cost. Run it after every base update.

Each task also declares `req_prefix`, the PRD capability area the slice lands in (`OWN`, `VIS`, `VET`). The seed mints the requirement id as the intake skill would: that prefix plus one past the highest number under it in the SUT's `docs/prd.md` at the epoch. The prefix must already occur in the PRD at the epoch; `--oracle-check` verifies it, so a task can never coin a prefix. The seeded record is contract the agent runs against, so the prefix is part of the fingerprint. The seed also records `owner_present: false` when the version's intake schema declares the field, so a human-targeted question resumes on the decision clauses instead of halting; an older version routes exactly as before.

A frozen prompt must be answerable unattended: a run has no human, so a prompt that leaves a product choice open measures the model's willingness to ask, not the harness. Before freezing, sweep the prompt for choices an agent could plausibly surface. Candidates: visible entry points and controls, new user-facing copy and its translation cost, error presentation, any work the held-out oracle does not test. Decide each inline as a product decision, and close the remainder with a standing clause. The clause says no further product answer will come: take the narrowest reading and record open questions rather than waiting. Refusal prompts never carry that clause; ending without an answer is the outcome they measure.

Task identity is frozen and machine-visible. The manifest records a `fingerprint`: a hash of prompt, `req_prefix`, and oracle bytes, or of prompt and prefix alone for a refusal task. Any edit to a task therefore shows as a fingerprint change in the recorded series. An edit that changes what the oracle asserts, or the behavior the prompt pins, creates a new task id (`visit-edit-2`); the trend never mixes those identities. A clarifying edit keeps its id: a prompt edit that leaves the oracle bytes unchanged, or an edit to how the oracle class is harnessed (its context annotations) that leaves every assertion unchanged. The task's trend section calls out the fingerprint span, and a dated note records what changed. When no recorded run of the task remains (a fully discarded sweep), the id may stay.

## Operator notes

`results/notes.toml` carries dated operator commentary: why a cell moved, what a sweep was probing, where a defect path lives. `summarize.py` renders each note into `TREND.md` beside the figures it discusses. An unscoped note renders in the page header; a `task`-scoped note renders under that task's table; a `task`+`version` note leads with its cell's version. An optional `model` key (with `task`) narrows the note's explaining power in the settled-moves check to one pin; placement is unchanged. Notes are a derivation input like the run folders; figures never come from notes, and `TREND.md` stays hand-edit-free. Note text follows the [document-writing standards](../harness/core/.claude/skills/document-writing/documentation-standards.md); the audit's docs lane reviews `notes.toml` like any root prose. Validation is loud: a malformed entry, or a note naming a task, cell, or pin absent from the tagged series on disk, aborts the render. See [ADR 2026-08-07](../docs/adr/2026-07-15-the-eval-bench.md).

The same file carries the hand-written text of `TOOLS.md` as `[[tool_note]]` entries, each about one tool in one version. The keys are `date`, `version`, `tool`, `author`, `text` and an optional `task`. Without a task the text is the tool's **In short** cell in the version's overview, and the page names its author and date. With a task the text is a dated line under that task's table. The page adds one fixed clause to the Claude Code row: the harness is developed on it. An entry with an unknown key or an unknown tool aborts the render. So does an entry naming a version, tool or task with no recorded run, or a version the page leaves out. A second overview text for one tool and version aborts it too.

## Usage

```bash
python3 evals/run_eval.py --oracle-check                 # free validity check
python3 evals/run_eval.py --version v0.2.0               # one version, all tasks
python3 evals/run_eval.py --version dev --task visit-edit --reps 2
python3 evals/run_eval.py --judge-runs                   # judge recorded runs post-hoc
python3 evals/run_eval.py --judge-runs --rejudge --version v0.6.5  # replace another judge's scores
python3 evals/compare_tools.py --version v0.6.5 --plan   # what a tool comparison still owes, with cost and time
python3 evals/compare_tools.py --version v0.6.5          # ask, run it on every tool, judge it, build TOOLS.md
python3 evals/overview_facts.py v0.6.5 --check           # hold the overview texts to the recorded counts
python3 evals/summarize.py                               # regenerate the derived views
python3 evals/summarize.py --noise                       # acceptance threshold and per-task ranges
python3 evals/record_timing.py --version v0.7.1          # write timing.json for runs whose session records are local
python3 evals/record_timing.py --check                   # hold every timing record to its schema and cost record
```

A version comparison runs both arms in one invocation, not because that makes the numbers rigorous, but because it removes two avoidable confounds:

```bash
python3 evals/run_eval.py --oracle-check                 # free; after any base move
python3 evals/run_eval.py --version v0.2.0 --version dev --judge # both arms, one call
# Escalation triggered on one cell: two more reps, both arms again.
python3 evals/run_eval.py --version v0.2.0 --version dev --task visit-edit --reps 2 --judge
```

The comparison arms carry `--judge`: the binary bar cannot see a quality regression that keeps the pass rate, and every in-folder quality signal is authored by the pipeline under test. The Tier C facet delta between judged rows is the one independent quality comparison the bench records. It is worth its spend on a comparison, and worthless on a lone smoke run.

Why one call: the single-epoch, interleaved-arm rationale is owned by § Cost accounting and statistical discipline. The pin stays in `config.toml`, identical for both arms.

Cross-model comparison: sweep the versions under comparison once per model pin (`[run] model` in `config.toml`). Each pin forms its own row set in `TREND.md`; the harness effect is the within-pin delta between versions.

`--version dev` builds the marketplace source from this repository's working tree and labels results `dev-<short-sha>[-dirty]`. An escalation pair with a dev arm settles only while the tree still resolves to that label; a moved tree opens a new row instead of adding reps. The runner builds the plugins from the copied `harness/`, uncommitted edits included, so nothing is regenerated first. A tagged version is built from its tag the same way; a tag up to v0.6.6 holds its plugins. Where a dev sweep sits in a release: the maintainer loop in the root `AGENTS.md`, the canonical statement, never restated here.

Dev results are local-only. A dev row measures an untagged working tree, so a committed row would name code no tag can reproduce. `results/runs/dev-*/` and `results/TREND-dev.md` are gitignored, and the battery fails if either is ever tracked. The committed `TREND.md` carries the tagged series only. While any dev run folder is on disk, `summarize.py` renders the full table (dev rows beside the tagged rows, same format) to `results/TREND-dev.md`, the view release prep reads. Deleting the local dev folders retires the file on the next render.

### A run on Mistral Vibe

`run_eval.py` drives Claude Code alone. `run_vibe.py` repeats one cell of it for a Mistral Vibe root, outside the trend:

```bash
python3 evals/run_vibe.py --task owners-page-param
```

- **Workspace:** a clone at the fixture's local branch head, with the working tree's harness on the copy channel and the Vibe surface. `--version <tag>` installs that tag's harness in its place and records the run. The baseline is committed and the intake record seeded as in a bench cell.
- **Session:** one headless `vibe-dev` session, capped at 250 turns, $20 and 120 minutes by default. Vibe ends a session at a cap with an error exit and names the cap on stderr. The runner records that name as the stop reason, and reads it on an error exit alone. The root is pinned to `mistral-5-flash`, the alias every Vibe agent file pins; `--model` names another. A tag whose agent files pin `mistral-large-4-0`, v0.7.0 or earlier, needs `--model mistral-large-4-0`. Ten minutes past its own time limit the runner ends the session's process group, so the launcher removes the container. A session that had to be killed is recorded as not stopped, and its held-out test does not run.
- **Hooks:** the workspace carries the shipped `.vibe/hooks.toml`, so a run has the roster notice in its first user message and the spawn guard on every spawn. Runs before 2026-12-04 had neither. The session reading counts the message guard's denials alone, and records a subagent's session name, not its `config_name`.
- **Entry:** the bench's routing sentences go in front of the task prompt. Vibe has no option that appends to its system prompt, so the text arrives in the first user message.
- **Result:** `evals/.runs/vibe/<stamp>-<task>/vibe-run.json`, with the session stream, the run log and the workspace beside it. It holds the wall time, the oracle verdict, two readings and the token usage. The ledger reading says whether the router was asked first, whether a slice start is recorded, how each review plan was scoped, and which rule the last routing decision named. After the session the host runs the Gradle wrapper and, through it, the workspace's build scripts. The wrapper is written back from the baseline's blobs with no checkout, so no filter or replaced object of the workspace's repository takes part. A ledger or stream past the size bound has no reading. The session reading lists each agent the root started and counts its messages to existing agents and the guard's denials.
- **Usage:** input, cached-input and output tokens, summed over the root session and its subagents, and a cost estimate. The counts come from the session summaries Vibe stores under the `vibe-dev` state directory; the prices are a dated table in the script. The Mistral Large 4 price is read from Vibe's bundled model catalog, and the Mistral 5 Flash price, a preview price, from Mistral's announcement. The store's layout is Vibe's own, so a store that does not read whole yields no usage, never a partial sum.

`vibe-run.json` is no bench result. It has another shape than a run folder's `result.json`, carries no judge, and its entry text sits in another position than a bench run's. It is read beside a bench row, never entered into one.

### A run on Codex CLI

`run_codex.py` repeats the same cell for a Codex CLI root, outside the trend:

```
python3 evals/run_codex.py --task owners-page-param
```

Each of the five tasks ran once on Codex CLI 0.177.4 on 2026-12-13 and three times on 2026-12-14, and the four with a held-out test passed in every run. Two of the four first runs that reached a grade recorded no closing `feature-complete` decision; the twelve later feature runs each recorded it. [`docs/codex-cli.md` § Running a First Slice](../docs/codex-cli.md#running-a-first-slice) holds the table. The workspace, the baseline, the seeded intake record, the entry text and the held-out test are the Vibe runner's, with the Codex surface in place of Vibe's. What differs:

- **Session:** one headless `codex-dev exec --json` session with approvals off, the project trusted and its hooks trusted for the run. It needs the login `codex-dev login --device-auth` stores. The root is pinned to `gpt-6.3-astra`, the higher tier of the agent heads, as the bench pins its root; `--model` names another.
- **Cap:** the time limit alone, 60 minutes by default. Codex has no flag that bounds turns, tokens or price. At the limit the runner ends the session's process group, so the launcher removes the container. A session that ended on that first signal is recorded as `timeout`, and its held-out test runs. One that had to be killed is recorded as not stopped, and the test does not run. The launcher writes the fate of the session container to a file beside the workspace, which the session cannot reach. A session without the word `removed` there is recorded as not stopped: a container left behind, or a launcher killed from outside. No usage is read for it either.
- **Result:** `evals/.runs/codex/<stamp>-<task>/codex-run.json`. The session reading counts the root's turns, failed turns, agent starts, other agent tool calls and errors, apart from the notice the hook-trust flag causes. The stream names no agent role; the roles come from the usage reading.
- **Usage:** requests and input, cached-input, cache-write, output and reasoning tokens by model, over the root thread and each agent thread, with each agent's role. The counts come from the thread files Codex keeps under the `codex-dev` state directory, which hold one record per model request with that request's model. A thread whose requests do not add up to its own stated total is not read. Neither is a thread stored twice, and each agent the stream shows starting must have its file. A store that does not read whole yields no usage, never a partial sum. The session writes the thread files and the stream itself, so the usage and the session counts are its own account, like the ledger.
- **Cost:** an estimate at OpenAI's API list prices, a dated table in the script, read on 2026-12-13. A session on a ChatGPT login is not billed by the token: the figure states what the same tokens cost on the API. A request past 272,000 input tokens is priced at the long-context rate and counted. A cache write is priced at the 30-minute rate, which is an assumption. A model the table lacks keeps its tokens and leaves the run's cost absent. The bugfix run of 2026-12-13 reads as $3.33: $1.93 for 64 requests on `gpt-6.3-astra` and $1.40 for 85 on `gpt-6.2-sol`. The feature runs read as $9.37 to $11.09.

`codex-run.json` is no bench result, for the reasons `vibe-run.json` is none.

### A recorded run on Codex CLI or Mistral Vibe

Both runners take `--version <tag>`. The run then installs that tag's harness and is recorded as a run folder beside the Claude Code runs of the version ([ADR](../docs/adr/2026-12-14-the-bench-records-tagged-runs-on-codex-cli-and-mistral-vibe.md)):

```bash
python3 evals/run_codex.py --task owners-page-param --version v0.6.5
python3 evals/run_vibe.py --task owners-page-param --version v0.6.5
python3 evals/summarize.py
```

- **Version:** a tag alone. The harness comes from a clone of the tag under `evals/.runs/harness-src/`, made once per version and held to the version its `harness/VERSION` states. A run without `--version` installs the working tree's harness and stays under `evals/.runs/`.
- **Folder:** `results/runs/<version>/<date>-<task>-<tool>-r<N>/`, with the files of § Run folder contract. Four differ from a Claude Code run's. `manifest.json` names the tool, its version line and the time limit in place of the Claude Code version. `agent-costs.json` holds the token counts and their basis, with no per-agent rows, and is absent when the tool's store does not read whole. `egress.log` is the `codex-dev` or `vibe-dev` proxy's, copied only when the launcher wrote it after the session began. `result.json` carries no judge scores until `--judge-runs` adds them. The session transcript and the workspace stay under `evals/.runs/<tool>/`.
- **Measurement:** the diff is taken when the session ends. Then the project's suite runs, then the held-out test. No suite run precedes the session, so `suite_green_base` stays unrecorded. A collection or measurement step that breaks is named under `unread` in the result, and the run is recorded with the rest.
- **A session that had to be killed:** its container may still write, so nothing is read from the workspace. The folder holds no ledger and no diff, neither test runs, and the result says so.
- **What the session cannot change:** the router is asked through the engine of the tag's clone, never the workspace's copy. The project's commit dates, which the host-identity scan exempts, are read before the session. A model name of another shape than a model's is recorded as `(unreadable)`.
- **Outcome:** `result.json` states how the run ended, read from the router's answer after the session. `finished`: its rule is `feature-complete`. `paused`: its rule is `halt-standing`, so a recorded halt has no answer. `cut`: the runner's time limit or Vibe's own ended the session, whatever the router answers. `open`: anything else. That covers a dispatch still owed, a block that is no standing halt, a router that gave no answer, and a run that broke. The status and the router's rule tell them apart.
- **Last decision:** the rule of the last routing decision the root recorded in the ledger. A finished run shows `feature-complete` there only when the root recorded the close.
- **Cost:** the estimate of the runner's usage reading. `result.json` holds it as `agent.accounted`, with its basis, and never as the tool's own report. The recording runs no judge; `--judge-runs` adds the `quality_judge` table later. `--recost-runs` skips the folder.
- **Gates:** the host-identity scan runs on the folder as on a Claude Code run's, and a folder with a hit leaves the results tree for `evals/.runs/quarantine/`. `summarize.py --check` reads the folder like any other.

`summarize.py` renders `results/TOOLS.md` from these folders, and removes the page when no tagged run on another tool is on disk. Per recorded version the page names each tool's version, root model, run count and time limit. **At a glance** follows with one row per tool: its models, its time and cost, and a hand-written overview text. Time and cost are per-task means averaged over the feature and bugfix tasks every tool has run. The range of the single runs stands under each mean. **What the judge scored** gives the judge's four criteria per tool in the same form, where one judge model scored every one of those runs. Each task then holds one row per tool: its reps, the runs that meet the bench's bar (§ Bar versions) with the part each other run missed, the outcome, and the means of cost and time. The same row counts, per run, the reviews that sent the work back, the review findings and the test methods added. The judge's medians join the row only where one judge model scored every run of the task. A feature or bugfix task also shows what each tool's first rep built. For the newest version a fold per tool follows, with the changed files, the code and docs diffs and the names of the added tests. A version closes with the added tests counted against the fixture's testing rules, each task weighted equally. The Claude Code runs of the same version sit in the same tables. Their cost is the transcript accounting, which is the same basis. A Claude Code run recorded before the router's rule was kept shows no outcome. What a patch declares is matched by pattern in [`java_patch.py`](java_patch.py); a form a pattern misses leaves a cell empty. The page describes each tool and ranks none: the tools run different models and install the harness through different channels. `TREND.md` and `trend-data.json` read Claude Code folders alone.

A recording is occasional. It is due at the first release of a minor line, and at a release whose range touches that tool's target or the managed rules chapter. Two reps per task are the floor. One launcher keeps one access log, so no other session of that launcher runs during a recording.

[`compare_tools.py`](compare_tools.py) runs the whole comparison of one tagged version. It prints the runs still missing, with their cost and time from each cell's newest recorded release, and asks before it starts one. The default is three reps per task on every tool. The time limit is 120 minutes per run, or the one the version's recorded runs of that tool had; v0.6.5 ran Codex CLI at 60. Every tool runs on the fixture commit of the version's recorded runs.

A run that misses the bar counts and is not repeated. The command stops at the first run that broke or recorded no result, as a lost login causes. It starts again once that folder is removed, or with `--keep-broken`, which counts the broken run. One interrupt stops the comparison after the run in progress, and the same command then continues it. A second interrupt ends that run, whose folder is then removed by hand. After the last run the command has the judge score the version and renders the pages. It commits nothing.

[`overview_facts.py`](overview_facts.py) prints the counts an overview text may state, the same ones for every tool. With `--check` it refuses a recorded text with a figure that occurs nowhere in its tool's counts. Whether a figure stands beside the right words stays the author's reading, and the notes on single tasks are not checked.

## Adding a task

1. Create `tasks/<id>/task.toml` (id, kind, title, req_prefix — a prefix the SUT PRD already carries — prompt, oracle table) and the oracle class under `tasks/<id>/oracle/`. A refusal task's exemptions: § Refusal tasks.
2. The prompt pins the contract (URLs, parameter names, expected statuses, any template or model-attribute name the oracle asserts); the oracle asserts only what the prompt pins.
3. Check the prompt against the SUT branch's `docs/prd.md`. A task touching a recorded non-goal or a withdrawn requirement must state the owner's override in the prompt. A headless run has no human to answer a consultation: the seed records the owner absent, the resumed expert re-raises once, and the router halts, so an unstated conflict ends the run without a diff. A refusal task inverts this rule: it leaves the conflict unstated to measure that consultation.
4. Declare the `base_green`/`base_red` partition; prove it with `run_eval.py --oracle-check --task <id>`. A refusal task skips this step.
5. Commit before the first sweep that uses it.
6. Optional: declare `[[defect]]` probes (§ Named-defect probes) for a defect the task has shipped before — `id`, `description`, `added`, an optional `guard`, and an optional `files` prefix. A probe never changes the fingerprint; it can be added to a task with rows on record.
