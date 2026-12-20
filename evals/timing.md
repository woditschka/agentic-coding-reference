# The Timing Record

`timing.json` states where a recorded run's time went, per agent role. This page states what the record holds, how each figure is measured, how the request histogram is built and read, and what the figures cannot carry. The bench's method as a whole is in [`README.md`](README.md).

## What the Record Is For

A run's cost record states tokens and dollars. It does not state how long an agent waited for the model, for a build, or for another agent. The timing record answers three questions:

- Where did the elapsed time of a run go, per role?
- How long did single model requests take, and how widely did they spread?
- Did requests or tool calls fail?

## Where the Record Comes From

Each tool keeps its own session records on the machine that ran it. The bench reads them after the session and reduces them to one file of about 12 KB.

| Tool | Session records read | Reader |
|---|---|---|
| Claude Code | the transcripts of the root session and of each agent | `claude_sessions.py` |
| Codex CLI | the thread files of the root thread and of each agent thread | `codex_sessions.py` |
| Mistral Vibe | the session store, and the journals followed while the session runs | `vibe_sessions.py`, `vibe_watch.py` |

The raw records stay local. The run folder holds the reduced figures alone, in the shape [`run-timing.schema.json`](run-timing.schema.json) fixes.

The record is written only when the tokens of the session records equal the run's cost record, and never when it breaks its schema. A run has none in four cases: the session records show no session, its session did not stop, no cost record was read, or the two disagree. A run whose session records have left the machine cannot be given one later.

## What One Role's Entry Holds

Beside the entries, the record names its `schema`, the `tool`, and the `parser`, the reader's version. A run has one entry per agent role. A role is named as the session records name it, so a variant such as `feature-implementer-routine` has its own entry.

| Field | Meaning |
|---|---|
| `agent`, `model` | the role and the model its sessions ran on. `(parent)` is the root session, `(unknown)` a session no role could be named for. `model` is null when the sessions name none or several |
| `sessions` | how many sessions the role ran |
| `started_at`, `ended_at` | the first and the last moment of the role's sessions |
| `requests` | model requests made, failed ones included; the histogram holds the finished ones that could be timed |
| `failed_requests` | requests that failed; null where the tool's records do not state it |
| `seconds` | the five kinds of time below |
| `failed_tool_calls` | failed calls per kind of tool; null where not stated |
| `tokens` | `input`, `cached_input` and `output` as the cost record counts them; `output_recorded` and `reasoning_recorded` are the output and reasoning tokens of the timed requests |
| `quality` | `request_coverage`, the share of output tokens the timed requests carry, from 0 to 1 and null without output; `sources`, what each figure was read from |
| `request_seconds` | the histogram of request durations; null when no request was timed |

### The Five Kinds of Time

| Kind | Time spent |
|---|---|
| `model` | waiting for a model response |
| `build_test` | in the build tool |
| `handoff` | in the handoff engine |
| `other_tools` | in every other tool call |
| `child_wait` | waiting for an agent the role started, or for a message |

Overlapping tool calls of one session count once per kind. Roles run beside one another and a parent waits for its agents, so the kinds of one run add up to more than its elapsed time.

## The Request Histogram

`request_seconds` holds the durations of a role's finished requests as a histogram. A histogram keeps the spread of the durations in a few numbers, where a mean would hide it. The form follows the exponential histogram of OpenTelemetry.

### The Buckets

A bucket is a range of durations. The ranges grow by a fixed factor: **two buckets double the duration**, so each bucket is 1.41 times as wide as the one before. Bucket `n` holds the requests longer than `2^(n/2)` seconds and up to `2^((n+1)/2)` seconds. The bucket number is halved before it becomes the power of two.

| Bucket | Longer than | Up to |
|---:|---:|---:|
| −3 | 0.35 s | 0.5 s |
| −2 | 0.5 s | 0.71 s |
| −1 | 0.71 s | 1 s |
| 0 | 1 s | 1.41 s |
| 1 | 1.41 s | 2 s |
| 2 | 2 s | 2.83 s |
| 3 | 2.83 s | 4 s |
| 4 | 4 s | 5.66 s |
| 5 | 5.66 s | 8 s |
| 6 | 8 s | 11.3 s |
| 7 | 11.3 s | 16 s |
| 8 | 16 s | 22.6 s |
| 9 | 22.6 s | 32 s |
| 10 | 32 s | 45.3 s |
| 11 | 45.3 s | 64 s |
| 12 | 64 s | 90.5 s |
| 13 | 90.5 s | 128 s |
| 14 | 128 s | 181 s |
| 15 | 181 s | 256 s |

Every even bucket starts at a whole power of two: bucket 0 at 1 second, bucket 2 at 2, bucket 4 at 4, bucket 16 at 256. Every odd bucket starts halfway between, at 1.41 times the one before. A bucket includes its upper bound: a request of exactly 2 seconds is in bucket 1.

The record can hold buckets −20 to 39, from about a millisecond to twelve days. A shorter or longer request is counted in the first or the last of them. Of the 18,377 timed requests in the 91 records of v0.6.5 and v0.7.1, every one lies in buckets −3 to 16.

### The Stored Form

The histogram is stored as five parallel columns, one position per bucket that holds a request. A bucket with no request is left out.

```json
"request_seconds": {
  "schema": "agent-team/timing-histogram/v1",
  "base": 2, "scale": 1,
  "count": 47, "sum_seconds": 205.8,
  "index":            [0,  1,   2,   3,   4,    5,   6,    7,    8],
  "requests":         [1,  14,  8,   7,   9,    1,   3,    3,    1],
  "seconds":          [1.4, 23.2, 18.6, 23.8, 43.3, 6.1, 27.2, 43.1, 19.0],
  "output_tokens":    [30, 394, 450, 693, 1531, 254, 1197, 1991, 896],
  "reasoning_tokens": [8,  10,  45,  183, 52,   0,   51,   54,   108]
}
```

This is the `feature-implementer` of the run `v0.7.1/2026-12-19-visit-edit-codex-r3`, on Codex CLI. The second position reads: bucket 1 holds 14 requests of 1.41 to 2 seconds, which took 23.2 seconds together and returned 394 output tokens, 10 of them reasoning. `base` and `scale` state the bucket rule: base 2, and `2^scale` buckets per doubling. `count` and `sum_seconds` are the totals over all buckets.

## How the Figures Are Calculated

Each calculation below names its rule, a worked value from the example above, and what the rule gets wrong.

### Seconds per Kind

Every model request and tool call of a session is an interval with a start and an end. The seconds of a tool kind are the time its intervals cover, an overlap counted once. The model seconds are the sum of the request durations. A role's figure is the sum over its sessions. Two tool calls of one session from 0 to 10 and from 5 to 20 seconds count 20 seconds, not 25.

- **Shortcoming: the kinds do not add up to the elapsed time.** Two sessions of one role that run beside one another both count. A parent's `child_wait` covers the same minutes as its agent's `model` time.
- **Shortcoming: time between intervals is in no kind.** The tool's own work between a response and the next request is not measured.

### The Bucket of a Request

A request of `d` seconds goes into bucket `ceil(2 × log2(d)) − 1`. A request of 3 seconds gives `ceil(3.17) − 1 = 3`, the bucket from 2.83 to 4 seconds. The bucket then adds the request to its count, its seconds, and its output and reasoning tokens.

- **Shortcoming: the single durations are gone.** Inside a bucket only the count and the sum remain, so every figure below is exact to one bucket at best.
- **Shortcoming: rounding.** Each bucket's seconds are stored to 0.1 second, so the buckets can differ from `sum_seconds` by 0.05 second each.

### Mean, and Tokens per Second

A bucket's mean duration is its seconds divided by its requests: 23.2 ÷ 14 = 1.66 seconds in bucket 1. Its output rate is its tokens divided by its seconds: 394 ÷ 23.2 = 17 tokens per second. The same division over `sum_seconds` gives the role's figures.

- **Shortcoming: the duration holds the wait before the first token.** The rate is therefore below the model's generation speed, and furthest below it for short requests.
- **Shortcoming: a rate compares within one tool alone.** Each provider counts tokens in its own units.

### Median and 90%

A percentile is read by counting through the buckets to the request at that share. Inside the bucket it lands in, the requests are taken as spread evenly on the doubling scale.

The median of the 47 requests is at position 23.5. Buckets 0 to 2 hold 23 requests, so it lies in bucket 3, which holds 7. The position is 0.5 ÷ 7 = 7% into the bucket: 2.83 × 1.41^0.07 = 2.9 seconds. The 90% value is at position 42.3, in bucket 6: 8 × 1.41^0.77 = 10.4 seconds.

- **Shortcoming: an estimate, not a measurement.** The true value lies in the same bucket, so the estimate is at most 41% above it or 29% below it. That bound covers the bucket width alone, not the limits listed at the end of this page.
- **Shortcoming: the even spread is an assumption.** With one or two requests in the bucket, the estimate says little more than the bucket's bounds.
- **Shortcoming: few requests.** With 16 requests, the median role, the 90% value rests on the two longest.
- **Shortcoming: percentiles do not combine.** The median of two roles is not the mean of their medians. The percentile of both is read after their histograms are added bucket by bucket.

### Timed Share

`quality.request_coverage` is the output tokens of the timed requests divided by the role's output tokens in the cost record. It states how much of the role the histogram stands for. In the example, 7,436 of 7,436 output tokens are timed: 100%.

- **Shortcoming: it weighs by tokens, not by requests.** A missing request with few output tokens barely moves it. A share of 100% shows that the tokens are covered, not that every request is.

### Reasoning Share

The reasoning tokens of the timed requests divided by their output tokens: 511 ÷ 7,436 = 7% in the example.

- **Shortcoming: it follows what each tool reports.** Codex CLI states reasoning for 476 of 2,292 responses of the v0.7.1 runs. Its low share says nothing about the model.

### The Marks

The run page draws one mark per bucket from −3 to 15. A mark has eight heights. Its height is the bucket's requests divided by the fullest bucket's, rounded to the nearest height. In the example the fullest bucket holds 14 requests, so a bucket with one request draws the lowest mark.

- **Shortcoming: the lowest mark is wide.** It stands for any bucket from one request up to 7% of the fullest.
- **Shortcoming: no row shows its count.** Two rows of the same form can hold 10 and 200 requests; the requests column states which.
- **Shortcoming: the ends are open.** The first mark also holds every shorter request, and the last every longer one.

## Reading the Run Page

The run page renders the record as **Where the time went**, one row per role.

| Column | Shows |
|---|---|
| agent, sessions, requests | the role, its sessions and its model requests |
| model, build and test, handoff, other tools, waiting | the five kinds of time |
| output tokens | the role's output tokens, as the cost record counts them |
| timed | the share of the role's output tokens its timed requests carry |
| reasoning | the share of the timed output tokens the model spent reasoning |
| median, 90% | the duration half, and nine in ten, of the timed requests stay at or below |
| histogram | the timed requests by duration, one mark per bucket |
| failed requests, failed tool calls | the counts, or a dash where the tool's records state none |

The histogram column draws buckets −3 to 15, 19 marks from 0.35 to 256 seconds, and its header states that span. Below the span the header holds a scale of two lines: `··1······10····100·` over `··│······│······│··`. Each vertical line points at the mark whose bucket holds the number of seconds above it, under the middle of the number or the digit left of it: 0.71 to 1 second, 8 to 11.3, and 90.5 to 128. The first mark also holds every shorter request, and the last every longer one. A mark's height is its bucket's share of the role's fullest bucket, so two rows compare in form alone, not in count. A dot is a bucket with no request.

```
···▅▆█▃▁·▁▁········
```

This is the root session of the same run, with 61 requests. The tallest mark is bucket 2, from 2 to 2.83 seconds, with 23 of them. The two marks at the right are one request each, between 8 and 16 seconds.

Two thresholds keep a thin sample from looking like a finding. Below 80% timed, the page states no reasoning share, median, 90% or histogram. Below 10 timed requests, it states no median and no 90%.

## What the Figures Cannot Carry

- **Client side.** Every duration is measured on the machine that ran the tool, so `model` holds network time. It shows how a provider behaved for this bench on that day, not the provider's serving time.
- **A request differs per tool.** Claude Code records each request and its response. Codex CLI records one usage line per response, and the request starts at the latest input before it. Vibe's `model` is a session's span less its tool calls, and its request count is the larger of its turns and its journal requests.
- **Waiting differs per tool.** On Claude Code `child_wait` is the whole call that runs an agent. On Codex CLI and Vibe it is the wait call.
- **Reasoning tokens.** The count is what each tool's records state. Codex CLI states it per response, and its models reasoned in 476 of 2,292 responses of the v0.7.1 runs, so its reasoning share is low.
- **Tokens are each provider's units.** A token count, and tokens per second, compare within one tool alone.
- **Coverage.** Vibe removes older journal files while a session runs. `run_vibe.py` follows the journals during the session and keeps each finished request; `quality.sources.requests` is then `journal-watch`. A record with `journal` holds the requests the journal still had after the session, and states no failed requests.
- **Few requests.** A role makes 3 to 201 requests a run, 16 at the median.
- **Failures.** `failed_requests` and `failed_tool_calls` are null where the tool's records do not state them, as on Codex CLI, never zero.
- **Build time in the background.** On Vibe a wait for a background build, or a read of it, counts as `build_test`. The build is taken as ended when a read reports its end or a wait returns early. On Codex CLI every poll of a running command counts as `build_test` once the thread has started a build.
- **Vibe agent names.** A start call that never settled names no session. Its session takes the agent of a named session with the same agent definition, else the one agent whose task opens the same way.

## Commands and Checks

```bash
python3 evals/record_timing.py --version v0.7.1   # write timing.json for runs whose session records are local
python3 evals/record_timing.py --check            # hold every timing record to its schema and cost record
```

The three runners write the record at the end of a run. `record_timing.py` writes it for a recorded run whose session records are still on the machine. `summarize.py --check`, which the battery runs, fails on a record that does not parse, breaks its schema, or states other tokens than `agent-costs.json`. `quality.sources` names what each figure was read from, and `parser` the reader's version.
