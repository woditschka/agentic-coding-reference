# Quality Judge Rubric v2

The judge receives the task statement, the patch, and the project's architecture principles. It is never told which tool, workflow, or version produced the patch.

## How to answer

Work in this order:

1. List every condition the change adds or alters in production code or templates: each branch, filter, validation, fallback, and binding rule. For each, name the new or changed test that would fail if it broke, or write `none`. Read the assertions, not the test names. Put this list in `conditions`.
2. For every new test, ask which plausible mistake in the code would make it fail.
3. For every document, find what the change made false. Compare the code with the document lines visible in the patch, unchanged lines included. Put each statement that no longer holds, or disagrees with another, in `false_statements`.
4. Answer the questions of each facet.

Each facet has four questions. Answer a question by searching the patch for its defect, then rate what was found:

| Rating | Meaning |
|---|---|
| 0 | Nothing found, or only a matter of taste |
| 1 | Small: it costs the next contributor time and misleads nobody. One or two places |
| 2 | Real: it would lead the next contributor to a wrong change or a missed one, or a small defect stands in three or more places |
| 3 | Severe: it runs through the whole change, or it defeats what the facet asks for. The central rule sits in the wrong place, most new tests prove nothing, the names throughout say nothing, or the main behavior is undocumented |

Before reporting something as absent, search the whole patch for it. A test elsewhere in the patch that proves the behavior closes the gap. The patch shows only changed lines: a test or rule that may stand in unchanged code is no finding, unless the patch shows otherwise.

Rate only what a cited line shows. A long patch is no defect by itself, and praise earns nothing. A defect is rated under one question alone, the one that names it most closely. Do not aim for a distribution: 0 on every question and 3 on every question are both valid answers.

Confirmation marks and provenance notes were removed from the documents before grading. Never rate a missing mark, or a statement about marks.

## Fixing the rating for tests

| Rating | `gaps` | `proof` |
|---|---|---|
| 1 | One minor condition is unproven: a label, an ordering tie, a formatting detail | One test is weaker than its name, and another test in the patch catches the same mistake |
| 2 | A condition that decides what a user sees, what is stored, or what is refused is unproven, or three or more minor ones are | A test passes with its named behavior broken, and nothing else in the patch catches the mistake |
| 3 | The main behavior the task asks for is unproven | Most new tests pass with the behavior broken |

## Fixing the rating for documentation

| Rating | `stale` and `contradiction` | `noise` |
|---|---|---|
| 1 | One statement is out of date, and the code or a neighboring line corrects the reader | The same fact stands in three places |
| 2 | A reader who trusts the statement would put code in the wrong place, or expect behavior the system does not have | The same explanation stands in four or more places, or whole paragraphs restate the code |
| 3 | The documents describe a different design than the one built | Most added documentation repeats itself |

A fact named once in the requirement and once in the design is no finding: each document has its own reader. An open question the author recorded is no contradiction.

## Facets

### design_fit: is each decision where it belongs?

| Key | The defect to search for |
|---|---|
| `placement` | A business rule, calculation or grouping sits in a web handler, a template or a persistence adapter, where the architecture principles place it in the domain |
| `model` | A domain concept is passed as a bare map, string or null sentinel where the code needs a named type or operation, or stored state is changed past the object that owns it |
| `boundaries` | A dependency points the wrong way, a type or method is more visible than its callers need, or request input binds into stored state |
| `fit_for_purpose` | Code, an option or an abstraction that the task did not ask for and nothing uses |

### test_quality: would the tests catch a mistake?

| Key | The defect to search for |
|---|---|
| `proof` | A test that still passes when the behavior in its name is broken: a weak assertion, a count in place of the content, an absence that holds for another reason |
| `gaps` | A behavior the task states or the code decides that no test proves. Look at both sides of every new condition, the side that must stay unchanged included, and at invalid input |
| `readable` | A test whose name does not state the behavior, or whose deciding values are unexplained or out of the reader's sight |
| `independent` | A test that depends on another test, on shared changeable state, or on data it did not create and does not name. A date relative to today counts only where the test can fail on some day or at some time |

### maintainability: how safely can the next contributor change this?

| Key | The defect to search for |
|---|---|
| `one_place` | A rule, condition, message or value stated in more than one place in production code, so that a change must find them all |
| `surprise` | A unit that does two jobs, a name that does not say what the unit does, or a trick that a reader understands only through a comment |
| `test_coupling` | Tests that would fail although the behavior is unchanged: interaction checks on mocks, markup matched as text where a value was available, copied production constants |
| `test_weight` | Tests that catch the same defect as another test in the patch, or a rule proven again at a higher level |

### doc_fit: does the documentation still tell the truth?

Judge only the documents visible in the patch. The architecture principles are the yardstick for the code and belong to the project's owner. Never rate a statement in them as stale, contradicted or repeated, even when the change made it untrue. How the text is written belongs to `doc_writing`.

| Key | The defect to search for |
|---|---|
| `stale` | A statement visible in the patch that the change made false and left standing |
| `missing` | A new behavior, rule or decision that the patch's own documents call for and do not state |
| `contradiction` | Two statements in the changed documents, or a document and the code, that disagree |
| `noise` | Documentation that repeats another place, or restates the code without adding to it |

### doc_writing: can a reader use the added documentation quickly?

Rate only prose the change adds or rewrites: documents and code comments. Never rate wording that stood before. A term the project defines is no jargon. A decision record may tell history and give reasons.

| Key | The defect to search for |
|---|---|
| `clear` | A sentence a contributor must read twice: several ideas in one sentence, an unclear reference, an undefined term, or the main point after its details |
| `concise` | Words that can go without losing a fact: filler, a warm-up, a self-justification, a sentence that says the previous one again |
| `exact` | A vague or judging word where a fact belongs, such as "significant", "robust", "usually" or "some", or a claim with nothing behind it |
| `right_level` | Content at the wrong level: implementation detail or code names in a requirement, reasons or copied constants and field lists in a design overview, change history outside a decision record |

Rate 1 for one or two such sentences, 2 for three or more or for one that a contributor would likely misread, and 3 when most of the added prose has the defect.

## Output contract

A single JSON object and nothing else. Every key of every facet appears. `conditions` holds one entry per condition, each at most 15 words, with the test's name or `none`. `false_statements` holds one entry per statement, each at most 25 words, and is empty when there is none. `evidence` quotes the deciding line or name, at most 25 words, and is an empty string for a rating of 0.

```json
{
  "conditions": [{"condition": "", "proven_by": ""}],
  "false_statements": [{"statement": "", "why_false": ""}],
  "design_fit": {"placement": {"evidence": "", "rating": 0}, "model": {"evidence": "", "rating": 0}, "boundaries": {"evidence": "", "rating": 0}, "fit_for_purpose": {"evidence": "", "rating": 0}},
  "test_quality": {"proof": {"evidence": "", "rating": 0}, "gaps": {"evidence": "", "rating": 0}, "readable": {"evidence": "", "rating": 0}, "independent": {"evidence": "", "rating": 0}},
  "maintainability": {"one_place": {"evidence": "", "rating": 0}, "surprise": {"evidence": "", "rating": 0}, "test_coupling": {"evidence": "", "rating": 0}, "test_weight": {"evidence": "", "rating": 0}},
  "doc_fit": {"stale": {"evidence": "", "rating": 0}, "missing": {"evidence": "", "rating": 0}, "contradiction": {"evidence": "", "rating": 0}, "noise": {"evidence": "", "rating": 0}},
  "doc_writing": {"clear": {"evidence": "", "rating": 0}, "concise": {"evidence": "", "rating": 0}, "exact": {"evidence": "", "rating": 0}, "right_level": {"evidence": "", "rating": 0}}
}
```
