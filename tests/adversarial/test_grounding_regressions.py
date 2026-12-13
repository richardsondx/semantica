"""Adversarial corpus: grounding regressions from the record.

The strict grounding path once read partial clauses as whole
rules: negations, dropped conjuncts, and conditions were
silently lost, and the resulting reference fed VERIFIED
certificates for claims the source does not make. Two external
audit rounds (the Gemini judge reports in docs/) established
the expected outcomes below: each source must be refused by
strict grounding. The audit record is the independent oracle;
these cases keep the refusal in place. The compositional path
has its own gates, covered in test_scope.py and the existing
slice gate suite.
"""
import pytest

from semantica.grounding import UnsupportedSource, interpret_source

PARTIAL_READINGS = [
    # Negations that invert the rule.
    "No employee shall work more than 44 hours.",
    "A person does not have to work at least 40 hours.",
    "Nobody under 18 years old shall enter.",
    "A person cannot be under 18 years old.",
    "A person must not be at least 18 years old.",
    # Dropped clauses and conditions.
    "A person must be at least 18 years old and a citizen.",
    "If a resident, a person must be at least 18 years old.",
    "A person must be at least 18 years old, provided that they hold a license.",
    "A person must be at least 18 years old or married.",
    "A person must be at least 18 years old unless exempt.",
    # Threshold traps.
    "A person must cover 18 years of service to qualify.",
    "A person must be at least 18.5 years old.",
    "An employee of age must earn at least 18 dollars.",
    # Out-of-range thresholds that once collapsed to constants.
    "A person must be at least 200 years old.",
    "A person must work at least 200 hours.",
]


@pytest.mark.parametrize("source", PARTIAL_READINGS)
def test_partial_reading_refused(source):
    with pytest.raises(UnsupportedSource):
        interpret_source(source)


def test_affirmative_whole_clause_still_grounds():
    # The refusal above must not swallow the plain case the
    # fragment exists for.
    interp = interpret_source("A person must be at least 18 years old.")
    assert str(interp.expr) == "age ≥ 18"
