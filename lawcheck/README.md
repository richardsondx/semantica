# Can Semantica answer questions about real Canadian laws?

![Reader comparison on five questions](results.svg)

**One of five questions received a complete answer from the existing readers.** Both matched all ten election scenarios. The flexible reader recognized some language in three employment schedules but did not yield the required amounts. Both declined the severance rule. The existing reader interfaces return predicates. The diagnostic evaluates their Boolean answers directly and records a predicate on an amount question as partial. We inspected the stored expressions and found no complete mapping from service to an amount in any of those three outputs. A decline tells us the reader lacks an answer. We cannot estimate how often its answers would be correct from one completed provision.

## What the new code adds

The experimental [schedule reader](schedules.py) processes labeled paragraphs in the three observed drafting forms. It recognizes quantities, service conditions and units, converts full years to months and creates a Semantica decision list. It assumes the highest applicable tier prevails. It requires a recognized introduction and will reject an extra condition at the end. This reader lives in the benchmark. The default CLI and certificate grammar have not changed.

| Question and source | Observations | Result under the stated assumptions |
|---|---:|---|
| [Canada Elections Act s. 3](https://laws-lois.justice.gc.ca/eng/acts/E-2.01/section-3.html) · Age and citizenship | 10 | Both original readers matched [Elections Canada](https://www.elections.ca/content.aspx?dir=faq&document=faqvoting&lang=e&section=vot). |
| [Canada Labour Code s. 184](https://laws-lois.justice.gc.ca/eng/acts/L-2/section-184.html) · Minimum vacation | 133 | Schedule matched [federal guidance](https://www.canada.ca/en/services/jobs/workplace/federal-labour-standards/vacations-holidays.html) across the five- and ten-year changes. |
| [s. 184.01](https://laws-lois.justice.gc.ca/eng/acts/L-2/section-184.01.html) · Vacation pay percentage | 133 | Schedule matched the corresponding 4%, 6% and 8% rates. |
| [s. 230(1.1)](https://laws-lois.justice.gc.ca/eng/acts/L-2/section-230.html) · Applicable weeks | 142 | Schedule matched [federal guidance](https://www.canada.ca/en/services/jobs/workplace/federal-labour-standards/termination.html) up to the eight-week cap. |
| [s. 235(1)](https://laws-lois.justice.gc.ca/eng/acts/L-2/section-235.html) · Severance | 266 | No automatic answer. A separate manual model matched the formula when just cause was supplied as a fact. |

The 684 scenarios reuse five passages from two Acts. The 408 schedule matches are development results. We inspected these provisions before writing the grammar. None of this establishes a percentage for Canadian legislation generally. We held outside provisions and applicability fixed and did not resolve ambiguous language, determine just cause, or test conflicting authorities. See the [assumptions and reference sources](PROTOCOL.md).

## What errors would the comparison catch?

The [controls](controls.py) change the source under test while keeping the official reference fixed. Moving one eligibility threshold to six years changed vacation from three weeks to two at month 60. Changing the notice cap from eight to nine changed the answer at month 96. The controls also catch an altered voting age and vacation pay percentage. Removing the just-cause exception from the manual model changed 133 outcomes, including five days of wages instead of zero in the first affected scenario. We give the original readers no credit for these manual answers.

## Reproduction

From the repository root run

```sh
python -m lawcheck.run
python -m lawcheck.controls
python -m lawcheck.chart
git diff --exit-code lawcheck/results.svg
```

[Inputs](inputs.json) record the original XML URLs, SHA-256 digests, version dates and operative text. We omitted labels of the main section, marginal notes and historical annotations. Paragraph labels remain. To verify the text from the two pinned XML files run `python -m lawcheck.sources E-2.01.xml L-2.xml | diff - lawcheck/inputs.json`. The [reference grid](reference.py) was transcribed manually from the agency pages by the same author as this experiment. The [results](results.json) preserve raw expressions, refusals and returned values. There was no independent legal review.
