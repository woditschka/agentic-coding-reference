# What the Development and the Evals Cost

**Nothing was billed at this price.** All of it ran on subscriptions. The figures state what the same tokens cost at the providers' API list prices.

| Part | List price | Share |
|---|---|---|
| [Developing the harness](#developing-the-harness) | **$16,553** | 76% |
| [Evals](#the-evals) | **$5,172** | 24% |
| Together | **$21,725** | 100% |

## Developing the harness

The sessions that developed the harness used **$16,553** at list price from 2026-04 to 2027-01, without the evals. The maintainer records the amounts in [`costs-development.toml`](costs-development.toml).

![List price of developing the harness per month and model, and the sum so far](costs-development.svg)

| Model | List price | Share |
|---|---|---|
| Fable 5 | **$5,983** | 36% |
| Fable 5.1 | **$2,291** | 14% |
| Fable 5.2 | **$4,647** | 28% |
| Opus 4.6 | **$1** | <1% |
| Opus 4.7 | **$442** | 3% |
| Opus 4.8 | **$1,079** | 7% |
| Opus 5 | **$625** | 4% |
| Opus 5.5 | **$394** | 2% |
| Opus 5.6 | **$1,044** | 6% |
| Sonnet 5 | **$7** | <1% |
| Sonnet 5.5 | **$32** | <1% |
| Haiku 4.5 | **$7** | <1% |
| Haiku 5.5 | **$1** | <1% |

## The evals

The 679 recorded runs since 2026-08 used **$5,172** of model usage at list price: $4,873 for the work and $299 for grading it. They ran for 268 hours.

### Over time

![List price of the recorded runs per month and model with their grading, and the sum so far](costs.svg)

| Month | Runs | Run time | Work | Grading | Total | Sum so far |
|---|---|---|---|---|---|---|
| 2026-08 | 243 | 120 h | $2,492 | $99 | **$2,591** | $2,591 |
| 2026-09 | 128 | 44 h | $969 | $54 | **$1,022** | $3,613 |
| 2026-10 | 45 | 12 h | $228 | $20 | **$248** | $3,862 |
| 2026-11 | 41 | 10 h | $195 | $19 | **$214** | $4,076 |
| 2026-12 | 158 | 56 h | $764 | $80 | **$844** | $4,919 |
| 2027-01 | 64 | 26 h | $225 | $27 | **$253** | $5,172 |

### Per model

| Used for | Model | Runs | Run time | List price | Per run |
|---|---|---|---|---|---|
| Claude Code | `claude-opus-4-8` | 60 | 25 h | **$483** | $8.06 |
| Claude Code | `claude-opus-5` | 278 | 132 h | **$2,817** | $10.13 |
| Claude Code | `claude-opus-5-5` | 175 | 43 h | **$856** | $4.89 |
| Claude Code | `claude-opus-5-6` | 46 | 13 h | **$269** | $5.85 |
| Codex CLI | `gpt-6.3-astra` | 60 | 13 h | **$360** | $6.01 |
| Mistral Vibe | `mistral-large-4-0` | 15 | 13 h | **$44** | $2.94 |
| Mistral Vibe | `mistral-5-flash` | 45 | 30 h | **$44** | $0.98 |
| Grading, runs of every tool | `claude-opus-5-6` | 541 | — | **$299** | $0.55 |

- **Used for:** the tool whose runs did the work, or the grading. Claude grades the runs of every tool, so the grading has a row of its own.
- **Model:** the root session's model. A run's other agents can use further models, and the row counts their usage too. In the grading row it is the model that grades.
- **Runs:** the grading row counts the graded runs. They are among the runs of the rows above, not further ones. The refusal task is not graded, and a few other runs have no grading.
- **Run time:** how long the runs took. The grading's time is not recorded.
- **List price:** the rows add up to the sum at the top of this part, apart from rounding.
- **Per run:** the list price divided by the runs. It does not compare the models, because each row holds other tasks, harness versions and shapes. [`TOOLS.md`](TOOLS.md) compares them on the same tasks.

### Per harness version

| Version | Runs | Run time | Work | Grading | Total |
|---|---|---|---|---|---|
| v0.8.2 | 90 | 33 h | $375 | $40 | **$415** |
| v0.8.1 | 1 | 1 h | $11 | $1 | **$12** |
| v0.8.0 | 15 | 4 h | $91 | $10 | **$101** |
| v0.7.1 | 45 | 18 h | $155 | $24 | **$179** |
| v0.6.5 | 46 | 20 h | $232 | $21 | **$252** |
| v0.6.2 | 15 | 4 h | $77 | $7 | **$84** |
| v0.6.0 | 15 | 4 h | $73 | $7 | **$80** |
| v0.5.1 | 21 | 5 h | $103 | $10 | **$113** |
| v0.4.13 | 15 | 4 h | $67 | $7 | **$74** |
| v0.4.12 | 13 | 5 h | $99 | $7 | **$106** |
| v0.4.10 | 15 | 3 h | $61 | $6 | **$67** |
| v0.4.9 | 15 | 3 h | $62 | $6 | **$68** |
| v0.4.8 | 15 | 3 h | $65 | $6 | **$71** |
| v0.4.7 | 20 | 5 h | $103 | $9 | **$111** |
| v0.4.4 | 15 | 5 h | $124 | $7 | **$131** |
| v0.4.3 | 15 | 5 h | $120 | $6 | **$127** |
| v0.4.1 | 15 | 7 h | $139 | $7 | **$146** |
| v0.4.0 | 15 | 6 h | $129 | $7 | **$136** |
| v0.3.10 | 15 | 7 h | $144 | $7 | **$150** |
| v0.3.9 | 15 | 7 h | $146 | $6 | **$152** |
| v0.3.8 | 15 | 8 h | $163 | $7 | **$169** |
| v0.3.5 | 15 | 7 h | $163 | $6 | **$170** |
| v0.3.3 | 15 | 8 h | $152 | $7 | **$159** |
| v0.3.2 | 15 | 8 h | $162 | $6 | **$168** |
| v0.3.1 | 19 | 8 h | $177 | $7 | **$184** |
| v0.3.0 | 19 | 9 h | $201 | $8 | **$209** |
| v0.2.4 | 15 | 7 h | $154 | $5 | **$158** |
| v0.2.3 | 15 | 8 h | $152 | $5 | **$158** |
| v0.2.2 | 15 | 7 h | $153 | $6 | **$160** |
| v0.2.1 | 15 | 8 h | $169 | $6 | **$176** |
| v0.2.0 | 15 | 9 h | $185 | $7 | **$192** |
| v0.1.29 | 15 | 9 h | $183 | $7 | **$190** |
| v0.1.28 | 15 | 8 h | $155 | $5 | **$160** |
| v0.1.22 | 15 | 6 h | $117 | $6 | **$123** |
| v0.1.18 | 15 | 6 h | $106 | $5 | **$111** |
| v0.1.1 | 15 | 5 h | $106 | $5 | **$111** |

### What the sum leaves out

- **Evals of unreleased versions:** these runs are not committed, so neither part of the page counts them.
- **Replaced work:** runs that were deleted, and a grading that a later one replaced.
- **Unrecorded usage:** 1 run without a figure, counted as zero. The sum is therefore a lower bound.
