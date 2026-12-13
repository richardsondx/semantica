# Checking an adjusted time limit

A notice allows 30 days after service, and a court may allow a longer period. If the court allowed 45 days, someone filing on day 31 meets the adjusted limit and misses the default. Without evidence of the court’s decision, Semantica must leave the adjustment open.

This is a numerical version of the [SCLB-025 hypothetical](../benchmark_sclb/scenarios/a.tsv). Its two readings disagree when the original deadline has passed but an extension still covers the filing. The regression test feeds the checker’s counterexample back into both readings. These numbers are illustrative and do not describe the historical case.

Run this example from the checkout. The order and dates are fictional.

```python
from datetime import date
from semantica.deadlines import PeriodDecision, check_period, extract_time_clauses
from semantica.kernel import sha256_text

source = "File within 30 days after service, or within a longer period that the Court allows."
today = date(2026, 6, 1)
order = PeriodDecision(sha256_text(source), "Court", "Example order granting 45 days",
                       date(2026, 1, 1), date(2027, 1, 1), 45)

print(list(extract_time_clauses(source)))
assert check_period(source, today, [], 30).state == "INSUFFICIENT"
assert check_period(source, today, [order], 30).state == "REFUTED"
assert check_period(source, today, [order], 45).state == "VERIFIED"
```

The final verdict concerns only an inclusive numeric bound with the same event, direction and unit. The supplied decision is a premise. Semantica checks the source digest, authority label, date window (start inclusive, end exclusive), uniqueness and direction of the change. The evidence must be nonempty. A reviewer still has to establish authenticity, applicability and the effective period. A documented decision retaining the original limit can use the original number. A missing decision cannot.

The checker compares integer counts from zero through one beyond the largest supplied limit. It does not compute elapsed days from timestamps or certify a legal conclusion. A standard certificate for the original passage continues to return insufficient evidence when a timing dependency remains. This separate API does not upgrade that certificate.

## Inspect the public examples

Run `python -m transfer100.timing`. Each row preserves the original classification and reports local observations with character offsets, comparison, unit, triggering words and possible dependencies. The span is a lexical excerpt. The event may be incomplete or contain unrelated words. Ordinary day counts, sitting-day positions and commencement offsets are distinct. A sitting-day position requires a chamber calendar, which this implementation does not supply.

The recognizer covers selected English patterns with digits. It can miss negation, cross-references, nested exceptions and alternative drafting. A missing flag cannot prove completeness. The broader certificate guard may also abstain on unrelated mentions of an extension. Neither recognizing a clause nor flagging a dependency counts as verified coverage. See the [regression cases](../tests/test_deadlines.py) and [frozen baseline](../transfer100/README.md).
